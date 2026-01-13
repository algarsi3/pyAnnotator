from os import rename
from pathlib import Path
import logging
import subprocess
import pyarrow as pa
import pyarrow.csv as csv
import pyarrow.parquet as pq
import polars as pl
from collections import OrderedDict

import typer

from .definitions import TSV_SEPARATOR, VCF_DEFAULT_FIELDS, COMPOUND_COLUMN_SEPARATOR, VCF_ARROW_BATCH_SIZE
from .vcf import get_vcf_header_info
from .processors.workflow import apply_processors_polars
from .utils.parquet_utils import convert_schema_to_polars_types, convert_schema_to_simple_types
from .joins import BaseJoin
from .operations import compute_compound_column_name, updated_database_column, rename_database_columns_polars
from .config import get_config

config = get_config()

logger = logging.getLogger(__name__)

def create_csv_reader(
        input_csv : Path,
        column_types : dict[str, pa.DataType],
        delimiter: str = TSV_SEPARATOR,
        batch_size_mb: int = 10
    ) -> csv.CSVStreamingReader:
    '''
    Create a PyArrow CSV Reader for streaming large CSV files.
    This reader is designed for non-seekable / linear streams (pipes) unlike Polars' reader

    Args:
        input_csv (Path): Path to the input CSV file.
        column_names (List[str]): List of column names.
        column_types (Dict[str, pa.DataType]): Dictionary mapping column names to PyArrow data types.
        delimiter (str): Delimiter used in the CSV file. Default is tab.
        batch_size_mb (int): Size of each read batch in megabytes. Default is 10 MB.

    Returns:
        csv.CSVReader: Configured PyArrow CSV Reader.
    '''

    batch_size = batch_size_mb * 1024 * 1024  # to MB

    read_options = csv.ReadOptions(
        column_names=list(column_types.keys()),
        block_size=batch_size
    )
    parse_options = csv.ParseOptions(
        delimiter = delimiter,
        # quote_char=False
    )

    convert_options = csv.ConvertOptions(
        column_types=column_types,
        null_values=["."]
    )

    reader = csv.open_csv(
        input_csv,
        read_options=read_options,
        parse_options=parse_options,
        convert_options=convert_options
    )

    return reader

def get_vcf_header_desc(vcf_path: Path) -> OrderedDict[str, list[str]]:
    '''
    Extract VCF header INFO field descriptions and subfield names.

    Args:
        vcf_path (Path): Path to the VCF file.
    
    Returns:
        OrderedDict[str, List[str]]: Mapping of INFO field names to their subfield names.
    '''
    header_info = get_vcf_header_info(vcf_path)
    #* CAUTION: insertions in dicts are not ordered prior to Python 3
    # header_columns_desc = {col.replace("INFO", "_INFO") : value.split('$') for col, value in header_info.items()}
    header_columns_desc = OrderedDict((col.replace("INFO", "_INFO"), value.split('$')) for col, value in header_info.items())
    return header_columns_desc

def process_vcf_database_streaming(
    file_path: Path, 
    parquet_path: Path, 
    db_name: str, 
    join_columns: list[str], 
    join_type_class: BaseJoin,
    processors: list
) -> bool:
    """
    Process a VCF file using a streaming pipeline with Polars and PyArrow.
    
    Args:
        file_path: Path to input VCF
        parquet_path: Path to output Parquet file
        name: Database name
        join_columns: List of columns to join on
        join_type_class: Join class instance for preprocessing
        processors: List of processors to apply
        
    Returns:
        bool: True if file processed successfully
    """
    # Prepare Header Info & Columns
    header_desc = get_vcf_header_desc(file_path)
    
    # Basic VCF Columns
    basic_columns = config.VCF_DEFAULT_FIELDS
    basic_columns_types = {col: pa.string() for col in basic_columns}
    # Ensure 'POS' is int32
    if "POS" in basic_columns_types:
        basic_columns_types["POS"] = pa.int32()
        
    header_columns_types = {name : pa.string() for name in header_desc.keys()}
    
    all_columns_types = basic_columns_types | header_columns_types
    
    # Build bcftools command
    # Extract INFO keys from the original header info (reverse mapping from header_desc keys)
    # header_desc keys are like "dbNSFP_INFO", original keys are "dbNSFPINFO"
    
    header_info = get_vcf_header_info(file_path)
    format_str = TSV_SEPARATOR.join(["%"+col for col in basic_columns] + ["%INFO/"+col for col in header_info.keys()]) + r"\n"
    bcftools_cmd = ["bcftools", "query", "-f", format_str, str(file_path)]

    ################## Example bcftools command ##################
    # format_str = r"%CHROM\t%POS\t%REF\t%ALT\t%INFO/dbNSFPINFO\n"
    # bcftools_cmd_str = f"bcftools query -f '{format_str}' {vcf_path}"
    # bcftools_cmd = shlex.split(bcftools_cmd_str)
    logger.info(f"Starting VCF streaming pipeline for {file_path}")
    logger.debug(f"Command: {bcftools_cmd}")
    
    writer = None
    total_rows = 0
    
    # Compound Column Configuration
    compound_column_name = compute_compound_column_name(join_columns)

    try:
        with subprocess.Popen(bcftools_cmd, stdout=subprocess.PIPE, text=False) as stream_proc:
            
            # Configure PyArrow CSV Streaming Reader
            # This reader is designed for linear streams (pipes) unlike Polars' reader
            reader = create_csv_reader(
                input_csv=stream_proc.stdout,
                column_types=all_columns_types,
                delimiter=TSV_SEPARATOR,
                batch_size_mb=VCF_ARROW_BATCH_SIZE
            )
            
            for i, batch in enumerate(reader):
                # Convert PyArrow Batch -> Polars DataFrame (Zero-Copy)
                df = pl.from_arrow(batch, rechunk=True)
                # df = pl.from_arrow(batch, rechunk=False)
                
                # Create Compound Column (e.g. chrom-pos-ref-alt)
                if len(join_columns) > 1:
                    df = df.with_columns(
                        pl.concat_str([pl.col(c) for c in join_columns], separator=COMPOUND_COLUMN_SEPARATOR)
                        .alias(compound_column_name)
                    )
                
                # Unpack INFO Fields
                # Split the '$' delimited string into a struct, rename fields, and unnest
                for col, subfields in header_desc.items():

                    n_fields = len(subfields)
                    df = df.with_columns(
                        pl.col(col).str.splitn("$", n_fields)
                        .struct.rename_fields(subfields)
                        .alias(col)
                    ).unnest(col)


                # Apply Processors (Polars)
                if processors:
                    df = apply_processors_polars(df, processors)
                
                # Preprocess Join Column (Custom Logic needs to be adapted or applied here)
                # The BaseJoin.preprocess_column is likely Pandas based.
                # For now, we might need to skip complex join preprocessing or implement a Polars version.
                # Assuming simple string operations for now or that processors handled it.
                
                ###? join_type_class.preprocess_column(df, compound_column_name)

                # Rename Columns
                rename_map = {col: f"{col}@{db_name}" for col in df.columns}
                df = df.rename(rename_map)
                # df = rename_database_columns_polars(df, db_name)

                # Drop INFO Columns
                df = df.select(pl.exclude(*(header_desc.keys())))  # drop original INFO columns after unpacking
                
                table = df.to_arrow()

                # Write Parquet
                if writer is None:
                    # Cast large_string to string
                    write_schema = convert_schema_to_simple_types(table.schema)
                    
                    writer = pq.ParquetWriter(
                        parquet_path,
                        write_schema,
                        compression='zstd',
                    )
                
                table = table.cast(write_schema)
                
                writer.write(table)
                
                total_rows += batch.num_rows
                if i % 10 == 0:
                    logger.info(f"Processed {total_rows} rows...")

            if writer:
                writer.close()

            stream_proc.wait()
            if stream_proc.returncode != 0:
                raise RuntimeError(f"bcftools failed with return code {stream_proc.returncode}")
    
    except Exception as e:
        logger.error(f"Streaming pipeline failed: {e}")
        raise e
    
    compound_column_name = updated_database_column(compound_column_name, db_name)
    
    return True

from pathlib import Path
import logging
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from prisma.partials import SourceDataclass

from .utils.prisma.source import SourceCRUD
from .definitions import LOCAL_DIRS
from .file import load_file_to_dataframe, get_complete_file_format
from .operations import (
    compute_compound_column,
    compute_compound_column_name,
    rename_database_columns,
    reassign_df_datatypes,
    updated_database_column
)
from .joins import get_join_class, BaseJoin
from .utils.parquet_utils import convert_pandas_dtypes_to_pyarrow_schema
from .vcf_streaming import process_vcf_database_streaming

logger = logging.getLogger(__name__)

async def register_database_source(name: str, parquet_path: Path, assembly: str, join_type: str, join_column: str) -> str:
    '''
    Register a database source in the Prisma database.

    Args:
        name (str): Name of the database source
        parquet_path (Path): Path to the parquet file
        assembly (str): Assembly version
        join_type (str): Type of join operation
        join_column (str): Column to join on

    Returns:
        str: The ID of the created database source

    Raises:
        Exception: If database operation fails
    '''

    source_crud = SourceCRUD()
    try:
        result = await source_crud.create(
            name=name,
            path=str(parquet_path),
            assembly=assembly,
            join_type=join_type,
            join_column=join_column
        )
        return result.id
    finally:
        await source_crud.disconnect()


async def get_all_sources():
    '''
    Get all database sources from the Prisma database.

    Returns:
        list: List of all database sources

    Raises:
        Exception: If database operation fails
    '''
    source_crud = SourceCRUD()
    try:
        sources = await source_crud.get_all()
        return sources
    finally:
        await source_crud.disconnect()


async def get_source_by_assembly(assembly: str):
    '''
    Get all database sources for a specific assembly.

    Args:
        assembly (str): The assembly version

    Returns:
        list: List of database sources for the specified assembly

    Raises:
        Exception: If database operation fails
    '''
    source_crud = SourceCRUD()
    try:
        sources = await source_crud.get_by_assembly(assembly)
        return sources
    finally:
        await source_crud.disconnect()

    

async def delete_all_sources() -> int:
    '''
    Delete all existing database sources from the Prisma database.

    Returns:
        int: The number of sources that were deleted

    Raises:
        Exception: If database operation fails
    '''
    source_crud = SourceCRUD()
    try:
        # Get all sources first to count them
        sources = await source_crud.get_all()
        count = len(sources)
        
        # Delete all sources
        for source in sources:
            await source_crud.delete(source.id)
            source_path = Path(source.path)
            if source_path.exists():
                source_path.unlink()
        
        return count
    finally:
        await source_crud.disconnect()


def process_and_store_database(file_path: Path, db_name: str, assembly: str, join_columns: list[str], join_type: str, separator: str = None) -> SourceDataclass:
    '''
    Process a file and store it as parquet in the databases directory.

    Args:
        file_path (Path): Path to the input file
        name (str): Name identifier for the database
        assembly (str): Assembly version
        join_columns (list[str]): Columns to join on
        join_type (str): Type of join operation
        separator (str, optional): Separator for CSV/TSV files

    Returns:
        SourceDataclass: Object containing database source information

    Raises:
        ValueError: If file format is not supported or no join columns specified
        FileNotFoundError: If input file doesn't exist
    '''
    if not file_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {file_path}")

    # Setup directories and create output path
    database_dir = LOCAL_DIRS["databases"]
    parquet_filename = f"{db_name}_{assembly}.parquet"
    parquet_path = database_dir / parquet_filename

    final_join_column_name = updated_database_column(compute_compound_column_name(join_columns), db_name)
    
    join_type_class : BaseJoin = get_join_class(join_type)
    
    # Apply configured processors
    from .processors import apply_processors, get_database_processors
    processors = get_database_processors()

    # Determine if VCF
    is_vcf = get_complete_file_format(file_path) in ['.vcf', '.vcf.gz']
    if is_vcf:
        # === STREAMING PATH ===
        logger.info(f"Detected VCF file, using streaming pipeline: {file_path}")
        process_success = process_vcf_database_streaming(
            file_path=file_path,
            parquet_path=parquet_path,
            db_name=db_name,
            join_columns=join_columns,
            join_type_class=join_type_class,
            processors=processors
        )
        if not process_success:
            raise ValueError(f"VCF streaming processing failed for file: {file_path}")
        
    else:
        # === EXISTING PANDAS PATH ===
        # Load the file into DataFrame using the generic function
        df = load_file_to_dataframe(file_path, separator=separator)
        
        if processors:
            logger.info(f"Applying {len(processors)} processor(s) to database")
            df = apply_processors(df, processors)

        if len(join_columns) > 1:
            # create new columns concatenating the join columns
            join_column = compute_compound_column(df, join_columns)
            df = pd.concat([join_column, df], axis=1)
            join_column_name = join_column.name
            # print df cols
            logger.info(f"DF columns after join: {df.columns.tolist()}")
            logger.info(f"Created compound join column: {join_column.name} from columns: {join_columns}")
        elif len(join_columns) == 1:
            join_column_name = join_columns[0]
            logger.info(f"Using join column: {join_column_name}")
        else:
            join_column_name = None
            logger.warning("No join columns specified, stopping.")
            raise ValueError("No join columns specified, stopping.")

        
        # Preprocess the join column
        df[join_column_name] = join_type_class.preprocess_column(df[join_column_name])

        # Reassign data types
        reassign_df_datatypes(df)

        # Rename columns to include database name
        rename_database_columns(df, db_name)
        
        # Save as parquet
        pyarrow_schema = convert_pandas_dtypes_to_pyarrow_schema(df.dtypes.to_dict())
        df.to_parquet(parquet_path, index=False, schema=pyarrow_schema)

    source_object = SourceDataclass(
        path=str(parquet_path),
        name=db_name,
        join_column=final_join_column_name,
        join_type=join_type,
        assembly=assembly
    )

    return source_object


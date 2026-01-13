

import pandas as pd
import logging
import subprocess

from pathlib import Path
from prisma.models import Source
from typing import List, Optional

logger = logging.getLogger(__name__)

from .config import config
from .primary_annotation_classes.SnpEffAnnotationRequest import SnpEffAnnotationRequest
from .vcf import load_vcf
from .file import create_temp_folder, get_complete_file_format, load_file_to_dataframe
from .joins import get_join_class


def annotate_variant_file(
        variant_file_path: Path,
        sources_list: Optional[List[Source]] = None,
) -> pd.DataFrame:
    '''
    Annotate a preprocessed variant file using annotation sources.
    
    Workflow:
    1. Load the preprocessed variant file from disk (Parquet format)
    2. Apply custom joins with annotation sources
    3. Return the annotated dataframe
    
    This function assumes the variant file has already been:
    - Loaded and processed
    - SnpEff annotated (if it was VCF)
    - Composed columns computed
    - Stored as Parquet
    
    Args:
        variant_file_path: Path to the preprocessed variant file (Parquet)
        sources_list: List of annotation sources to join with (default: empty list)
        
    Returns:
        pd.DataFrame: The annotated dataframe
        
    Raises:
        FileNotFoundError: If the variant file does not exist
    '''
    if sources_list is None:
        sources_list = []
    
    # Step 1: Load the preprocessed variant file from Parquet
    if not variant_file_path.exists():
        raise FileNotFoundError(f"Variant file does not exist: {variant_file_path}")
    
    logger.info(f"Loading preprocessed variant file: {variant_file_path}")
    variant_df = pd.read_parquet(variant_file_path)
    logger.info(f"Loaded {len(variant_df)} rows with {len(variant_df.columns)} columns")
    
    # Step 2: Perform custom joins with the provided sources
    logger.info(f"Annotating with {len(sources_list)} source(s)")
    annotated_df = custom_joins(variant_df, sources_list)
    
    return annotated_df


def annotate_snpeff(raw_file: Path, assembly: str, streaming: bool = False) -> Path:
    '''
    Annotate the raw VCF file using SnpEff and return the annotated vcf file.
    
    Args:
        raw_file: Path to the input VCF file
        assembly: Assembly database to use for annotation
        streaming: If True, use streaming mode for better performance
        
    Returns:
        Path: Path to the annotated VCF file
    '''

    logger.info(f"Annotating {raw_file} with SnpEff for assembly {assembly} (streaming={streaming})")

    snpeff_jar_path = config.SNPEFF_PATH
    if not Path(snpeff_jar_path).exists():
        error_msg = f"SnpEff jar file not found at {snpeff_jar_path}. Please set the correct path."
        logger.error(error_msg)
        raise RuntimeError(error_msg)
    
    max_mem = config.SNPEFF_MAX_MEM

    snpeff_annotated_output_path = create_temp_folder() / f"{raw_file.stem}_snpeff_annotated.vcf"
    logger.debug(f"SnpEff output will be written to: {snpeff_annotated_output_path}")

    snp_eff_request = SnpEffAnnotationRequest(
        max_mem_allocation=max_mem,
        snpeff_jar_path=snpeff_jar_path,
        assembly_database=assembly,
        input_file_path=str(raw_file),
        output_file_path=str(snpeff_annotated_output_path)
    )

    try:
        # For streaming, we still write to file but use the more efficient method
        command = snp_eff_request.generate_base_command()
        logger.info(f"Executing SnpEff streaming command: {command}")    
        snp_eff_request.execute(streaming=streaming)

    except Exception as e:
        print(f"Error occurred while executing SnpEff: {e}")
        raise e

    return snpeff_annotated_output_path


def annotate_snpeff_process(raw_file: Path, assembly: str) -> subprocess.Popen:
    '''
    Get a streaming process for SnpEff annotation without writing to disk.
    Most efficient for large files when you need to pipe directly to another process.
    
    Returns:
        subprocess.Popen: Process with stdout containing annotated VCF data
    '''
    logger.info(f"Creating streaming SnpEff process for {raw_file} with assembly {assembly}")

    snpeff_jar_path = config.SNPEFF_PATH
    if not Path(snpeff_jar_path).exists():
        error_msg = f"SnpEff jar file not found at {snpeff_jar_path}. Please set the correct path."
        logger.error(error_msg)
        raise RuntimeError(error_msg)
    
    max_mem = config.SNPEFF_MAX_MEM

    snp_eff_request = SnpEffAnnotationRequest(
        max_mem_allocation=max_mem,
        snpeff_jar_path=snpeff_jar_path,
        assembly_database=assembly,
        input_file_path=str(raw_file),
        output_file_path=""  # Not used for streaming
    )

    # Return streaming process
    return snp_eff_request.execute(streaming=True)


def custom_joins(df : pd.DataFrame, sources_list : List[Source]) -> pd.DataFrame:
    '''
    Perform custom joins between the main dataframe and multiple annotation sources.
    
    Args:
        df: The main dataframe (VCF data) to be annotated
        sources_list: List of Source objects containing database information
        
    Returns:
        pd.DataFrame: The annotated dataframe with data from all sources
    '''
    annotated_df = df.copy().astype(str)

    for source in sources_list:
        try:
            # Determine which dataframe column to use for joining
            vcf_join_column = match_join_column(source.join_column, annotated_df.columns.tolist())

            if vcf_join_column is None:
                print(f"Warning: No matching column found for source '{source.name}' with join column '{source.join_column}'. Skipping source.")
                continue
            elif vcf_join_column not in annotated_df.columns:
                print(f"Warning: Column '{vcf_join_column}' not found in dataframe. Skipping source '{source.name}'")
                continue
            
            # Create the appropriate join strategy based on join_type
            try:
                join_class = get_join_class(source.join_type)
                joiner = join_class()
            except KeyError as e:
                print(f"Warning: {e}. Skipping source '{source.name}'")
                continue
            
            # Perform the join
            source_path = Path(source.path)
            if not source_path.exists():
                print(f"Warning: Source file '{source.path}' not found. Skipping source '{source.name}'")
                continue
                
            annotated_df = joiner.join(
                left=annotated_df,
                left_column=vcf_join_column,
                right=source_path,
                right_column=source.join_column
            )
            
            print(f"🪢 Successfully joined data from source '{source.name}'")
            
        except Exception as e:
            print(f"Error joining data from source '{source.name}': {e}")
            raise e
            continue
    
    return annotated_df


def match_join_column(source_join_column: str, df_columns: List[str]) -> Optional[str]:
    '''
    Find the matching column in the dataframe for the source join column.
    
    Args:
        source_join_column: The column name from the source database
        df_columns: List of available columns in the dataframe
        
    Returns:
        str: The matching column name from the dataframe, or the source column if found exactly
    '''
    if '@' in source_join_column:
        source_join_column = source_join_column.split('@')[0].strip()

    # First, try exact match (case-sensitive)
    if source_join_column in df_columns:
        return source_join_column
    else:
        for column in df_columns:
            # Normalize both column names for comparison
            normalized_source = normalize_column_name(source_join_column)
            normalized_column = normalize_column_name(column)
            
            if normalized_source == normalized_column:
                return column
    
    # If no match found
    return None


def normalize_column_name(column_name: str, separator: str = '@') -> str:
    '''
    Normalize the column name by:
        - Removing suffixes after a separator
        - Stripping whitespace
        - Converting to lowercase.

    Args:
        column_name: The original column name
        separator: The separator to split the column name
        
    Returns:
        str: The normalized column name
    '''
    return column_name.rsplit(separator, 1)[0].strip().lower()

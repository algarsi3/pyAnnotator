import atexit
import csv
import logging
import pandas as pd

from pathlib import Path
from typing import Dict, Tuple
from pyarrow.parquet import ParquetDataset, ParquetFile
from tempfile import TemporaryDirectory

from .definitions import CSV_SEPARATOR, TSV_SEPARATOR, VCF_DEFAULT_FIELDS
from .vcf import get_vcf_header_info, load_vcf

logger = logging.getLogger(__name__)

# Temp Folder
def create_temp_folder() -> Path:
    '''
    Create a temporary folder.
    
    Returns:
        Path: The path to the temporary folder.
    '''
    temp_folder = TemporaryDirectory()
    temp_folder_path = Path(temp_folder.name)
    atexit.register(temp_folder.cleanup)

    if not temp_folder_path.exists():
        temp_folder_path.mkdir(parents=True, exist_ok=True)
    
    return temp_folder_path

def load_file_to_dataframe(file_path: Path, separator: str = None, do_process_vcf: bool = True) -> pd.DataFrame:
    '''
    Load a file into a pandas DataFrame based on its format.
    
    Args:
        file_path: Path to the file to load
        separator: Separator for CSV/TSV files (auto-detected if None)
        do_process_vcf: Whether to process VCF annotations (for VCF files)
        
    Returns:
        pd.DataFrame: The loaded data
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        ValueError: If the file format is not supported
    '''
    if not file_path.exists():
        raise FileNotFoundError(f"Input file does not exist: {file_path}")
    
    file_format = get_complete_file_format(file_path)
    supported_formats = ['.csv', '.tsv', '.parquet']
    # supported_formats = ['.csv', '.tsv', '.parquet', '.vcf', '.vcf.gz']
    
    if file_format not in supported_formats:
        raise ValueError(f"Unsupported file format '{file_format}'. Supported formats: {supported_formats}")
    
    # Load the file into DataFrame
    if file_format == '.parquet':
        df = pd.read_parquet(file_path)
    elif file_format in ['.vcf', '.vcf.gz']:
        df = load_vcf(file_path, do_process_all=do_process_vcf)
    elif file_format in ['.csv', '.tsv']:
        if separator is None:
            separator = CSV_SEPARATOR if file_format == '.csv' else TSV_SEPARATOR
        df = pd.read_csv(file_path, sep=separator)
    else:
        raise ValueError(f"Unsupported file format '{file_format}'. Supported formats: {supported_formats}")
    
    logger.info("Loaded %d rows from %s (%s format)", len(df), file_path, file_format)
    return df


def get_columns_from_file(file_path: Path, separator: str = None) -> list:
    '''
    Collects the columns of a given tabular file, where it is a CSV, TSV, or Parquet file.
    All operations are done in an efficient manner, so that the file is not loaded into memory.

    Args:
        file_path (Path): The path to the tabular file.

    Returns:
        list: The columns of the tabular file.

    Note: Applied for any type, but specially for Parquet files, where the schema is already stored in the metadata.
    '''
    file_extension = get_complete_file_format(file_path)

    if file_extension == '.parquet':

        if file_path.is_file():
            parquet_file = ParquetFile(file_path)
            columns = parquet_file.schema.names
        elif file_path.is_dir():
            logger.debug(f'Error reading parquet with ParquetFile, trying ParquetDataset instead')
            parquet_dataset = ParquetDataset(file_path)
            columns = parquet_dataset.schema.names
        else:
            raise ValueError(f'Invalid file path for Parquet: {file_path}')

    elif file_extension in ['.vcf', '.vcf.gz']:
        vcf_columns_dict = get_vcf_header_info(file_path)
        if vcf_columns_dict is None:
            raise ValueError(f'Could not extract VCF header information from file: {file_path}')
        columns = VCF_DEFAULT_FIELDS.copy()
        columns += list(vcf_columns_dict.keys())

    elif file_extension in ['.csv', '.tsv']:
        if separator is None:
            if file_extension == '.csv':
                separator = CSV_SEPARATOR
            elif file_extension == '.tsv':
                separator = TSV_SEPARATOR
            else:
                raise ValueError(f'Separator not provided for file extension: {file_extension}')
        with open(file_path, 'r') as f:
            csv_reader = csv.reader(f, delimiter=separator, quotechar='"')
            columns = next(csv_reader)
    else:
        raise ValueError(f"Unsupported file extension: {file_extension}")

    return columns

def get_complete_file_format(path: Path) -> str:
    '''
    Get the complete file format from the file path.

    Args:
        path (Path): The path to the file.

    Returns:
        str: The complete file format, e.g., '.csv', '.tsv', '.parquet', '.vcf', '.vcf.gz'.
    '''
    file_extensions = [s for s in path.suffixes if not s[1:].isdigit()]
    if not file_extensions:
        return None
    
    # Join all suffixes to get the complete format
    return ''.join(file_extensions)
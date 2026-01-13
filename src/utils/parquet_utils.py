

import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as arrow_dataset
import pyarrow.parquet as pq
import polars as pl

from collections.abc import Callable
from pathlib import Path

from ..config import config


def convert_pandas_dtypes_to_pyarrow_schema(dtypes: dict) -> pa.Schema:
    """
    Convert pandas DataFrame dtypes to PyArrow schema.

    Args:
        df (pd.DataFrame): Input DataFrame.

    Returns:
        pa.Schema: Corresponding PyArrow schema.
    """
    arrow_fields = []
    for column, dtype in dtypes.items():
        if pd.api.types.is_integer_dtype(dtype):
            arrow_type = pa.int64()
        elif pd.api.types.is_float_dtype(dtype):
            arrow_type = pa.float64()
        elif pd.api.types.is_string_dtype(dtype):
            arrow_type = pa.string()
        else:
            arrow_type = pa.binary()

        arrow_fields.append((column, arrow_type))

    return pa.schema(arrow_fields)

def load_parquet_schema(parquet_path: Path):
        """Load the full schema information from a parquet file.

        Args:
            parquet_path: Path to the parquet file.

        Returns:
            The Arrow schema of the parquet file.
        """
        return pq.ParquetFile(parquet_path).metadata.schema.to_arrow_schema()

def get_parquet_column_type(parquet_path: Path, column_name: str):
        """Get the pandas dtype for a specific column from a parquet file.

        Args:
            parquet_path: Path to the parquet file.
            column_name: The column name to get type information for.

        Returns:
            The pandas dtype corresponding to the column type.
        """
        schema = load_parquet_schema(parquet_path)
        column_type = schema.field(column_name).type
        return column_type.to_pandas_dtype()


def load_parquet(parquet_path: Path, filter_column: str, filter_keys: list = None) -> pd.DataFrame:
    """Load filtered data from a parquet file based on filter keys.

    Args:
        parquet_path: Path to the parquet file.
        filter_column: The column name to filter on.
        filter_keys: List of keys to filter the data by.

    Returns:
        A filtered pandas DataFrame.
    """
    ######? Disable jemalloc decay to improve performance
    pa.jemalloc_set_decay_ms(0)
    
    if filter_keys:
        pandas_type = get_parquet_column_type(parquet_path, filter_column)
        # map filter keys to the correct pandas type
        filter_keys = [pandas_type(key) for key in filter_keys] if filter_keys is not None else None
        relevant_filter = pc.field(filter_column).isin(filter_keys) if (filter_keys is not None) else None
    else:
        relevant_filter = None

    # Create arrow dataset from the parquet file
    dataset = arrow_dataset.dataset(
        parquet_path,
        format='parquet',
        partitioning=None,
    )

    # Create dataset scanner using the filter keys
    scanner = dataset.scanner(filter=relevant_filter)

    # Filter dataset and convert to a pandas DataFrame
    scanned_df = scanner.to_table().to_pandas()

    return scanned_df

def load_parquet_polars(parquet_path: Path, filter_column: str, filter_keys: list = None) -> pd.DataFrame:
    """Load filtered data from a parquet file based on filter keys using Polars.

    Args:
        parquet_path: Path to the parquet file.
        filter_column: The column name to filter on.
        filter_keys: List of keys to filter the data by.
    Returns:
        A filtered Polars DataFrame.
    """
    # Use scan_parquet for lazy evaluation
    lazy_df = pl.scan_parquet(
        parquet_path,
        # low_memory=True,
        # cache=True,
    )

    if filter_column and filter_keys:
        lazy_df = lazy_df.filter(pl.col(filter_column).str.contains_any(filter_keys))
    
    df = lazy_df.collect()

    return df.to_pandas()


def load_parquet_in_batches_with_filter(parquet_path : Path, key_column : str | None = None, filter_func : Callable | None = None, batch_size : int | None = None) -> pd.DataFrame:
    # Initialize Parquet file and empty DataFrame for results

    if batch_size is None:
        batch_size = config.ARROW_BATCH_SIZE
    
    parquet_file = pq.ParquetFile(parquet_path)
    filtered_df = pd.DataFrame()
    
    for i, batch in enumerate(parquet_file.iter_batches(batch_size=batch_size)):
        # Convert batch to pandas DataFrame
        chunk = batch.to_pandas()

        # Apply filter
        if (key_column is None) or (filter_func is None):
            filtered_chunk = chunk
        else:
            filtered_chunk = chunk[chunk[key_column].apply(filter_func)]
        
        # Concatenate results into final DataFrame
        filtered_df = pd.concat([filtered_df, filtered_chunk], ignore_index=True)

    # Return the final filtered DataFrame
    return filtered_df

def create_parquet_filter_function_from_values(filter_values: list) -> Callable:
    """
    Create a filter function for use with load_parquet_in_batches_with_filter.

    Args:
        filter_values (list): List of values to filter on.
    Returns:
        Callable: A function that takes a value and returns True if it is in filter_values.

    """
    # Create a set for faster lookup
    filter_set = set(filter_values)

    # Define the filter function
    def filter_fn(value):
        return value in filter_set

    return filter_fn

def convert_schema_to_simple_types(schema: pa.Schema) -> dict[str, pa.DataType]:
    """
    Convert a PyArrow schema to a dictionary of simple column types.

    Args:
        schema (pa.Schema): Input PyArrow schema.

    Returns:
        dict[str, pa.DataType]: Dictionary mapping column names to simple PyArrow data types.
    """
    simple_types = {}
    for field in schema:
        if pa.types.is_integer(field.type):
            simple_types[field.name] = pa.int64()
        elif pa.types.is_floating(field.type):
            simple_types[field.name] = pa.float64()
        elif pa.types.is_string(field.type) or (field.type == pa.large_string()):
            simple_types[field.name] = pa.string()
        else:
            simple_types[field.name] = pa.binary()
    return pa.schema(simple_types)

def convert_schema_to_polars_types(schema: pa.Schema) -> dict[str, str]:
    """
    Convert a PyArrow schema to a dictionary of Polars column types.

    Args:
        schema (pa.Schema): Input PyArrow schema.

    Returns:
        dict[str, str]: Dictionary mapping column names to Polars data types.
    """
    polars_types = {}
    for field in schema:
        if pa.types.is_integer(field.type):
            polars_types[field.name] = pl.Int64
        elif pa.types.is_floating(field.type):
            polars_types[field.name] = pl.Float64
        elif pa.types.is_string(field.type):
            polars_types[field.name] = pl.Utf8
        else:
            polars_types[field.name] = pl.Binary
    return polars_types

"""
This submodule should provide common operations for managing pandas DataFrames and Parquet files.
It should include functions for reading and writing Parquet files, filtering DataFrames, and selecting columns.
These utilities are intended to simplify and standardize DataFrame and Parquet file management across the project.
"""

import pandas as pd
import polars as pl
from typing import List


from .definitions import VCF_DEFAULT_FIELDS, ATTRIBUTE_DTYPES, COMPOUND_COLUMN_SEPARATOR


def compute_compound_column(df: pd.DataFrame, columns: list, compound_separator: str = COMPOUND_COLUMN_SEPARATOR) -> pd.Series:
    '''
    Computes a composite key from multiple string arguments.
    
    Args:
        df (pd.DataFrame): The DataFrame containing the columns.
        columns (list): The list of columns to concatenate.
        separator (str): The separator to use for concatenation.

    Returns:
        pd.Series: A Series containing the composite keys.
    '''
    compound_column_name = compute_compound_column_name(columns, compound_separator=compound_separator)
    compound_column = df[columns].astype(str).agg(compound_separator.join, axis=1)
    compound_column.name = compound_column_name

    return compound_column


def compute_compound_column_name(columns: List[str], compound_separator: str = COMPOUND_COLUMN_SEPARATOR) -> str:
    '''
    Computes a composite key name from multiple string arguments.
    
    Args:
        columns (list): The list of columns to concatenate.
        separator (str): The separator to use for concatenation.

    Returns:
        str: The composite key name.
    '''
    lower_columns = [col.lower() for col in columns]
    compound_column_name = compound_separator.join(lower_columns)

    return compound_column_name


def rename_database_columns(df: pd.DataFrame, database_name: str, separator: str = '@') -> None:
    '''
    Renames the columns of a DataFrame to include the database name.

    Args:
        df (pd.DataFrame): The DataFrame whose columns will be renamed.
        database_name (str): The name of the database to include in the column names.
        separator (str): The separator to use between the column name and the database name.
    '''
    new_columns = {col: updated_database_column(col, database_name, separator=separator) for col in df.columns}
    df.rename(columns=new_columns, inplace=True)

def rename_database_columns_polars(df: pl.DataFrame, database_name: str, separator: str = '@') -> pl.DataFrame:
    new_columns = {col: updated_database_column(col, database_name, separator=separator) for col in df.columns}
    return df.rename(new_columns)

def updated_database_column(column: str, database_name: str, separator: str = '@') -> str:
    '''
    Updates a column name to include the database name.

    Args:
        column (str): The original column name.
        database_name (str): The name of the database to include in the column name.
        separator (str): The separator to use between the column name and the database name.

    Returns:
        str: The updated column name.
    '''
    column_attribute = column.split(separator, 1)[0] if separator in column else column
    return f"{column_attribute}{separator}{database_name}" if column else ''


def reassign_df_datatypes(df : pd.DataFrame) -> None:
    '''
    Reassigns the data types of the DataFrame columns to their appropriate types.
    '''
    # for column, dtype in ATTRIBUTE_DTYPES.items():
    #     if column in df.columns:
    #         df[column] = df[column].astype(dtype)

    new_types = {col: ATTRIBUTE_DTYPES.get(col.lower(), df[col].dtype) for col in df.columns}
    
    # apply the new types to the DataFrame
    df.astype(new_types, copy=False) # df.astype(new_types, copy=False, errors='ignore')




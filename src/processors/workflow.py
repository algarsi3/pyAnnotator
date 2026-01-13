import pandas as pd
import logging
import polars as pl
from typing import List, Dict, Any, Optional
from .BaseProcessor import BaseProcessor

logger = logging.getLogger(__name__)


def apply_processors(
    df: pd.DataFrame,
    processors: List[BaseProcessor],
    metadata: Optional[Dict[str, Any]] = None
) -> pd.DataFrame:
    """
    Apply a list of processors to a DataFrame.
    
    Each processor is checked against each column, and if it matches,
    the processor is applied to transform that column.
    
    Args:
        df: The DataFrame to process
        processors: List of processor instances to apply
        metadata: Optional metadata to pass to the match conditions
        
    Returns:
        pd.DataFrame: The processed DataFrame
    """
    if metadata is None:
        metadata = {}

    df_processed = df.copy()

    for column_name in df.columns:
        column_data = df[column_name]

        for processor in processors:
            # Check if processor matches this column
            if processor.matches(column_name, column_data, **metadata):
                # Apply the processor
                logger.info(f"Applying {processor.get_name()} to column '{column_name}'")
                df_processed[column_name] = processor.process(column_data)
                
    
    return df_processed


def apply_processors_polars(
    df: pl.DataFrame,
    processors: List[BaseProcessor],
    metadata: Optional[Dict[str, Any]] = None
) -> pl.DataFrame:
    """
    Apply a list of processors to a Polars DataFrame.
    
    Each processor is checked against each column, and if it matches,
    the processor is applied to transform that column.
    
    Args:
        df: The Polars DataFrame to process
        processors: List of processor instances to apply
        metadata: Optional metadata to pass to the match conditions
        
    Returns:
        pl.DataFrame: The processed DataFrame
    """
    if metadata is None:
        metadata = {}

    expressions = []
    
    # Iterate over columns to build expressions
    for column_name in df.columns:
        column_expr = pl.col(column_name)
        dtype = df.schema[column_name]
        is_modified = False

        for processor in processors:
            # Check if processor matches this column
            if processor.matches_polars(column_name, dtype, **metadata):
                # Apply the processor
                logger.info(f"Applying {processor.get_name()} to column '{column_name}' (Polars)")
                column_expr = processor.process_polars(column_expr)
                is_modified = True
        
        if is_modified:
            expressions.append(column_expr.alias(column_name))
            
    if expressions:
        return df.with_columns(expressions)
    
    return df

"""
ChromosomePrefixRemover - Remove 'chr' prefix from chromosome fields.
"""

import pandas as pd
import polars as pl
from .BaseProcessor import BaseProcessor

from ..definitions import COLUMN_NAME_SEPARATOR


class ChromosomePrefixRemover(BaseProcessor):
    """
    Remove 'chr' prefix from chromosome fields.
    
    Transforms: chrX -> X, chr1 -> 1, chr22 -> 22
    Matches columns with 'chrom' or 'chr' in the name.
    """
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        # Match chromosome-related column names
        column_name_lower = column_name.lower()
        column_attribute = column_name_lower.split(COLUMN_NAME_SEPARATOR)[0]

        candidates = ['chromosome', 'chrom', 'chr']

        return column_attribute in candidates

    def matches_polars(self, column_name: str, dtype: pl.DataType, **metadata) -> bool:
        # Match chromosome-related column names
        column_name_lower = column_name.lower()
        column_attribute = column_name_lower.split(COLUMN_NAME_SEPARATOR)[0]

        candidates = ['chromosome', 'chrom', 'chr']

        return column_attribute in candidates

    def process(self, column_data: pd.Series) -> pd.Series:
        # Remove 'chr' prefix (case-insensitive)
        def remove_chr(value):
            if pd.isna(value):
                return value
            str_value = str(value)
            # Case-insensitive removal of 'chr' prefix
            if str_value.lower().startswith('chr'):
                return str_value[3:]
            return str_value
        
        return column_data.apply(remove_chr)

    def process_polars(self, column_expr: pl.Expr) -> pl.Expr:
        # Remove 'chr' prefix (case-insensitive) using regex
        # ^(?i)chr matches 'chr' at the start of the string, case-insensitive
        return column_expr.cast(pl.Utf8).str.replace(r"(?i)^chr", "")

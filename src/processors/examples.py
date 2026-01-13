"""
Example concrete processors showing different matching strategies and transformations.

These serve as templates for creating custom processors.
"""

import pandas as pd
import re
from .BaseProcessor import BaseProcessor


class StringUppercaseProcessor(BaseProcessor):
    """
    Example: Convert string columns to uppercase.
    Matches columns with 'gene' in the name.
    """
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        # Match if 'gene' is in column name (case-insensitive)
        return 'gene' in column_name.lower()
    
    def process(self, column_data: pd.Series) -> pd.Series:
        # Convert to uppercase for string types
        return column_data.astype(str).str.upper()


class NumericNormalizeProcessor(BaseProcessor):
    """
    Example: Normalize numeric columns to 0-1 range.
    Matches numeric columns with 'score' in the name.
    """
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        # Match numeric columns with 'score' in name
        return 'score' in column_name.lower() and pd.api.types.is_numeric_dtype(column_data)
    
    def process(self, column_data: pd.Series) -> pd.Series:
        # Normalize to 0-1 range
        min_val = column_data.min()
        max_val = column_data.max()
        
        if max_val == min_val:
            return pd.Series([0.5] * len(column_data), index=column_data.index)
        
        return (column_data - min_val) / (max_val - min_val)


class MissingValueProcessor(BaseProcessor):
    """
    Example: Fill missing values based on data type.
    Matches any column with null values.
    """
    
    def __init__(self, numeric_fill=0, string_fill='NA'):
        self.numeric_fill = numeric_fill
        self.string_fill = string_fill
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        # Match if column has any null values
        return column_data.isnull().any()
    
    def process(self, column_data: pd.Series) -> pd.Series:
        # Fill based on data type
        if pd.api.types.is_numeric_dtype(column_data):
            return column_data.fillna(self.numeric_fill)
        else:
            return column_data.fillna(self.string_fill)


class TypeBasedProcessor(BaseProcessor):
    """
    Example: Match based on data type from metadata.
    Useful when you have type information from external sources.
    """
    
    def __init__(self, target_type: str):
        """
        Args:
            target_type: The data type to match (e.g., 'Integer', 'String', 'Float')
        """
        self.target_type = target_type
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        # Match based on metadata type
        return metadata.get('data_type') == self.target_type
    
    def process(self, column_data: pd.Series) -> pd.Series:
        # Example: just return as-is (override in subclass for actual processing)
        return column_data


class RegexColumnProcessor(BaseProcessor):
    """
    Example: Match column names using regex pattern.
    Very flexible for pattern-based matching.
    """
    
    def __init__(self, pattern: str, case_sensitive: bool = False):
        """
        Args:
            pattern: Regex pattern to match column names
            case_sensitive: Whether the match should be case-sensitive
        """
        flags = 0 if case_sensitive else re.IGNORECASE
        self.regex = re.compile(pattern, flags)
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        return bool(self.regex.search(column_name))
    
    def process(self, column_data: pd.Series) -> pd.Series:
        # Override in subclass
        return column_data

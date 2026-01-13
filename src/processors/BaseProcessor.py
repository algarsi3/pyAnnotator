from abc import ABC, abstractmethod
from typing import Any, Optional
import pandas as pd
import polars as pl


class BaseProcessor(ABC):
    """
    Abstract base class for column processors.
    
    Processors apply transformations to DataFrame columns based on conditions.
    They can be used for preprocessing or postprocessing workflows.
    """
    
    @abstractmethod
    def matches(
        self, 
        column_name: str, 
        column_data: pd.Series,
        **metadata
    ) -> bool:
        """
        Check if this processor should be applied to the given column.
        
        Args:
            column_name: Name of the column
            column_data: The actual column data (pandas Series)
            **metadata: Additional metadata (e.g., data_type, source_name, etc.)
            
        Returns:
            bool: True if this processor should be applied
        """
        pass
    
    @abstractmethod
    def process(self, column_data: pd.Series) -> pd.Series:
        """
        Apply the processing transformation to the column.
        
        Args:
            column_data: The column to process
            
        Returns:
            pd.Series: The processed column
        """
        pass
    
    @abstractmethod
    def matches_polars(
        self,
        column_name: str,
        dtype: pl.DataType,
        **metadata
    ) -> bool:
        """
        Check if this processor should be applied to the given Polars column.
        
        Args:
            column_name: Name of the column
            dtype: The Polars data type of the column
            **metadata: Additional metadata
            
        Returns:
            bool: True if this processor should be applied
        """
        pass

    @abstractmethod
    def process_polars(self, column_expr: pl.Expr) -> pl.Expr:
        """
        Apply the processing transformation to the column using Polars expressions.
        
        Args:
            column_expr: The Polars expression for the column
            
        Returns:
            pl.Expr: The processed column expression
        """
        pass
    
    def get_name(self) -> str:
        """
        Get a human-readable name for this processor.
        
        Returns:
            str: The processor name
        """
        return self.__class__.__name__

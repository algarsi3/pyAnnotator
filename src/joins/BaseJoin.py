
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from ..utils import parquet_utils

class BaseJoin(ABC):
    """Abstract base class for joins."""

    @staticmethod
    @abstractmethod
    def join(left: pd.DataFrame, left_column: str, right: Path, right_column: str) -> pd.DataFrame:
        """Perform the join operation between two datasets.

        Args:
            left: The left dataset.
            right: Path to the right dataset (parquet file).
            left_column: The column from the left dataset to join on.
            right_column: The column from the right dataset to join on.

        Returns:
            The result of the join operation.
        """

    @staticmethod
    @abstractmethod
    def preprocess_column(series: pd.Series) -> pd.Series:
        """Preprocess a column (pandas Series) before storing file or performing the join operation.

        This method validates data, checks types, and casts data to different
        types as needed for the specific join type. It ensures that the column
        to be joined is compatible and in the correct format.

        Args:
            series: The pandas Series to preprocess.

        Returns:
            The preprocessed pandas Series.
        """

    @staticmethod
    @abstractmethod
    def get_join_type() -> str:
        """Get the type of join.

        Returns:
            A string representing the type of join.
        """

    @staticmethod
    def load_parquet(parquet_path: Path, filter_column: str, filter_keys: list = None) -> pd.DataFrame:
        """Load filtered data from a parquet file based on filter keys.

        Args:
            parquet_path: Path to the parquet file.
            filter_column: The column name to filter on.
            filter_keys: List of keys to filter the data by.

        Returns:
            A filtered pandas DataFrame.
        """
        return parquet_utils.load_parquet_polars(parquet_path, filter_column=filter_column, filter_keys=filter_keys)

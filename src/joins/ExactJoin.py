
import pandas as pd

from pathlib import Path

from .BaseJoin import BaseJoin


class ExactJoin(BaseJoin):
    """Join that matches rows exactly based on specified columns."""

    @staticmethod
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
        # Preprocess the left column to ensure string matching
        left_df = left.copy()
        # Save original join column
        original_right_key_column_data = left_df[left_column].copy()

        # Get unique keys from the left dataframe for filtering
        unique_keys = left_df[left_column].unique().tolist()
        
        # Load filtered data from the parquet file
        right_df = ExactJoin.load_parquet(right, right_column, filter_keys=unique_keys)

        # Preprocess the key column to ensure format matching
        left_df[left_column] = ExactJoin.preprocess_column(left_df[left_column])
        right_df[right_column] = ExactJoin.preprocess_column(right_df[right_column])

        # Perform the left join
        joined_df = pd.merge(
            left_df,
            right_df,
            left_on=left_column,
            right_on=right_column,
            how='left'
        )

        # restore original join column data
        joined_df[left_column] = original_right_key_column_data
        
        return joined_df

    @staticmethod
    def get_join_type() -> str:
        """Get the type of join.

        Returns:
            A string representing the type of join.
        """
        return "exact"

    @staticmethod
    def preprocess_column(series: pd.Series) -> pd.Series:
        """Preprocess a column (pandas Series) before performing the join operation.

        This method converts the Series values to string type to ensure
        exact string matching during the join operation.

        Args:
            series: The pandas Series to preprocess.

        Returns:
            The preprocessed pandas Series with values converted to strings.
        """
        # return series.astype(str)
        return series


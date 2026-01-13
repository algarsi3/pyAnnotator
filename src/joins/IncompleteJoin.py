"""
Incomplete join class for testing purposes.
This class intentionally doesn't implement all abstract methods from BaseJoin.
"""

from pathlib import Path
import pandas as pd
from .BaseJoin import BaseJoin


class IncompleteJoin(BaseJoin):
    """An incomplete join class that doesn't implement all required methods.
    
    This class is used for testing that the registry system correctly
    filters out incomplete/abstract classes.
    """
    
    @staticmethod
    def get_join_type() -> str:
        """Return the join type identifier.
        
        Returns:
            The join type as a string
        """
        return "incomplete"
    
    # NOTE: Intentionally NOT implementing the join() and preprocess_column() methods
    # This should make the class abstract and prevent it from being registered
    
    # Missing implementation:
    # def join(df: pd.DataFrame, db_path: Path, join_column: str) -> pd.DataFrame:
    # def preprocess_column(column: pd.Series) -> pd.Series:

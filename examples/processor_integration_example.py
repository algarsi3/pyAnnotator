"""
Integration example showing how processors can be used in the annotation pipeline.

This is a conceptual example - adapt as needed for your actual pipeline.
"""

import pandas as pd
from pathlib import Path
from typing import List, Optional
from prisma.models import Source

# Existing imports (example)
# from src.annotation import custom_joins
# from src.vcf import load_vcf

from src.processors import BaseProcessor, apply_processors


# ============================================================================
# Example Processors for Annotation Pipeline
# ============================================================================

class ChromosomeStandardizer(BaseProcessor):
    """Ensure chromosome format is consistent (add 'chr' prefix if missing)."""
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        return column_name.lower() in ['chromosome', 'chrom', 'chr']
    
    def process(self, column_data: pd.Series) -> pd.Series:
        def add_chr_prefix(val):
            val_str = str(val)
            if val_str.startswith('chr'):
                return val_str
            return f'chr{val_str}'
        
        return column_data.apply(add_chr_prefix)


class PositionTypeConverter(BaseProcessor):
    """Convert position columns to proper integer type."""
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        return column_name.lower() in ['position', 'pos', 'start', 'end']
    
    def process(self, column_data: pd.Series) -> pd.Series:
        return pd.to_numeric(column_data, errors='coerce').astype('Int64')


class CategoricalOptimizer(BaseProcessor):
    """Convert low-cardinality string columns to categorical for memory efficiency."""
    
    def __init__(self, max_unique_ratio: float = 0.5):
        self.max_unique_ratio = max_unique_ratio
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        if not pd.api.types.is_string_dtype(column_data):
            return False
        
        unique_ratio = column_data.nunique() / len(column_data)
        return unique_ratio < self.max_unique_ratio
    
    def process(self, column_data: pd.Series) -> pd.Series:
        return column_data.astype('category')


class MissingValueHandler(BaseProcessor):
    """Handle missing values appropriately based on column type."""
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        return column_data.isnull().any()
    
    def process(self, column_data: pd.Series) -> pd.Series:
        if pd.api.types.is_numeric_dtype(column_data):
            # Keep NaN for numeric (allows proper downstream handling)
            return column_data
        else:
            # Fill string columns with standard missing indicator
            return column_data.fillna('.')


# ============================================================================
# Integration Functions
# ============================================================================

def get_preprocessing_processors() -> List[BaseProcessor]:
    """
    Get standard processors to apply BEFORE joins.
    
    These prepare the data for optimal joining and analysis.
    """
    return [
        ChromosomeStandardizer(),
        PositionTypeConverter(),
        MissingValueHandler(),
    ]


def get_postprocessing_processors() -> List[BaseProcessor]:
    """
    Get standard processors to apply AFTER joins.
    
    These optimize the final output.
    """
    return [
        CategoricalOptimizer(max_unique_ratio=0.3),
    ]


def annotation_with_processors(
    raw_file: Path,
    assembly: str,
    sources_list: Optional[List[Source]] = None,
    enable_preprocessing: bool = True,
    enable_postprocessing: bool = True,
) -> pd.DataFrame:
    """
    Enhanced annotation function with processor support.
    
    This is a conceptual example showing where processors would fit.
    Adapt to your actual annotation() function.
    
    Args:
        raw_file: Path to the input file
        assembly: Assembly database to use
        sources_list: List of annotation sources
        enable_preprocessing: Apply preprocessing processors
        enable_postprocessing: Apply postprocessing processors
    
    Returns:
        pd.DataFrame: The annotated and processed dataframe
    """
    # Step 1: Load data (existing logic)
    # df = load_vcf(raw_file) or load_file_to_dataframe(raw_file)
    df = pd.DataFrame()  # Placeholder
    
    # Step 2: PREPROCESSING (before joins)
    if enable_preprocessing:
        preprocessing = get_preprocessing_processors()
        df = apply_processors(df, preprocessing)
    
    # Step 3: Perform joins (existing logic)
    # df = custom_joins(df, sources_list)
    
    # Step 4: POSTPROCESSING (after joins)
    if enable_postprocessing:
        postprocessing = get_postprocessing_processors()
        df = apply_processors(df, postprocessing)
    
    return df


def annotation_with_custom_processors(
    raw_file: Path,
    assembly: str,
    sources_list: Optional[List[Source]] = None,
    custom_processors: Optional[List[BaseProcessor]] = None,
) -> pd.DataFrame:
    """
    Annotation with user-provided custom processors.
    
    This allows users to inject their own processing logic.
    
    Args:
        raw_file: Path to the input file
        assembly: Assembly database to use
        sources_list: List of annotation sources
        custom_processors: Custom processors to apply (applied last)
    
    Returns:
        pd.DataFrame: The annotated and processed dataframe
    """
    # Load and join
    # df = ...
    df = pd.DataFrame()  # Placeholder
    
    # Apply standard processors
    df = apply_processors(df, get_preprocessing_processors())
    # df = custom_joins(df, sources_list)
    df = apply_processors(df, get_postprocessing_processors())
    
    # Apply custom processors if provided
    if custom_processors:
        df = apply_processors(df, custom_processors)
    
    return df


# ============================================================================
# Source-Specific Processing Example
# ============================================================================

def annotation_with_source_specific_processors(
    raw_file: Path,
    assembly: str,
    sources_list: Optional[List[Source]] = None,
) -> pd.DataFrame:
    """
    Example: Apply different processors based on source metadata.
    
    This shows how to use metadata to guide processing.
    """
    # df = load_data(raw_file)
    df = pd.DataFrame()  # Placeholder
    
    # Define source-specific processors
    class SourceSpecificProcessor(BaseProcessor):
        def __init__(self, source_name: str):
            self.source_name = source_name
        
        def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
            return metadata.get('source_name') == self.source_name
        
        def process(self, column_data: pd.Series) -> pd.Series:
            # Apply source-specific transformation
            return column_data
    
    # Process each source with its metadata
    if sources_list:
        for source in sources_list:
            # Join with source
            # df = join_with_source(df, source)
            
            # Apply processors with source metadata
            processors = [SourceSpecificProcessor(source.name)]
            metadata = {
                'source_name': source.name,
                'source_type': source.type,
                'source_version': getattr(source, 'version', None)
            }
            df = apply_processors(df, processors, metadata=metadata)
    
    return df


# ============================================================================
# Usage Examples
# ============================================================================

if __name__ == '__main__':
    print("Integration example - showing how to use processors in annotation pipeline")
    print("\nSee functions above for integration patterns:")
    print("  - get_preprocessing_processors()")
    print("  - get_postprocessing_processors()")
    print("  - annotation_with_processors()")
    print("  - annotation_with_custom_processors()")
    print("  - annotation_with_source_specific_processors()")

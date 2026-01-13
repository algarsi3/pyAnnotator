"""
Example usage of the processor workflow system.

This demonstrates how to create and apply processors for preprocessing/postprocessing.
"""

import pandas as pd
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors import BaseProcessor, apply_processors
from src.processors.examples import (
    StringUppercaseProcessor,
    NumericNormalizeProcessor,
    MissingValueProcessor,
    RegexColumnProcessor
)


def example_basic_usage():
    """Basic example: Apply processors to a simple DataFrame."""
    
    # Create sample data
    df = pd.DataFrame({
        'gene_name': ['brca1', 'tp53', None, 'egfr'],
        'gene_id': ['ENSG001', 'ENSG002', 'ENSG003', 'ENSG004'],
        'cadd_score': [10, 20, 30, 40],
        'impact_score': [0.5, None, 0.8, 0.9],
        'chromosome': ['1', '17', '7', '7']
    })
    
    print("Original DataFrame:")
    print(df)
    print("\n" + "="*60 + "\n")
    
    # Define processors to apply
    processors = [
        MissingValueProcessor(numeric_fill=0, string_fill='UNKNOWN'),
        StringUppercaseProcessor(),
        NumericNormalizeProcessor(),
    ]
    
    # Apply processors
    df_processed = apply_processors(df, processors)
    
    print("Processed DataFrame:")
    print(df_processed)
    print("\n" + "="*60 + "\n")


def example_custom_processor():
    """Example: Create a custom processor on the fly."""
    
    class ChromosomeFormatter(BaseProcessor):
        """Add 'chr' prefix to chromosome column."""
        
        def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
            return column_name.lower() == 'chromosome'
        
        def process(self, column_data: pd.Series) -> pd.Series:
            return 'chr' + column_data.astype(str)
    
    # Create sample data
    df = pd.DataFrame({
        'chromosome': ['1', '2', 'X', 'Y'],
        'position': [1000, 2000, 3000, 4000],
    })
    
    print("Original DataFrame:")
    print(df)
    print("\n" + "="*60 + "\n")
    
    # Apply custom processor
    processors = [ChromosomeFormatter()]
    df_processed = apply_processors(df, processors)
    
    print("Processed DataFrame:")
    print(df_processed)
    print("\n" + "="*60 + "\n")


def example_with_metadata():
    """Example: Use metadata to guide processor matching."""
    
    class MetadataProcessor(BaseProcessor):
        """Process columns based on source metadata."""
        
        def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
            # Match columns from specific source
            return metadata.get('source') == 'dbSNP'
        
        def process(self, column_data: pd.Series) -> pd.Series:
            # Add source prefix
            return 'dbSNP_' + column_data.astype(str)
    
    # Create sample data
    df = pd.DataFrame({
        'rsid': ['rs123', 'rs456', 'rs789'],
        'position': [1000, 2000, 3000],
    })
    
    print("Original DataFrame:")
    print(df)
    print("\n" + "="*60 + "\n")
    
    # Apply with metadata
    processors = [MetadataProcessor()]
    metadata = {'source': 'dbSNP'}
    df_processed = apply_processors(df, processors, metadata=metadata)
    
    print("Processed DataFrame (with source=dbSNP metadata):")
    print(df_processed)
    print("\n" + "="*60 + "\n")


def example_regex_matching():
    """Example: Use regex patterns for flexible column matching."""
    
    class ClinVarProcessor(RegexColumnProcessor):
        """Process ClinVar-related columns."""
        
        def process(self, column_data: pd.Series) -> pd.Series:
            # Convert to categorical for efficiency
            return column_data.astype('category')
    
    # Create sample data
    df = pd.DataFrame({
        'ClinVar_CLNSIG': ['Pathogenic', 'Benign', 'VUS', 'Pathogenic'],
        'ClinVar_CLNDN': ['Cancer', 'None', 'Unknown', 'Cancer'],
        'position': [1000, 2000, 3000, 4000],
        'ref': ['A', 'C', 'G', 'T'],
    })
    
    print("Original DataFrame:")
    print(df)
    print("\n" + "="*60 + "\n")
    
    # Apply regex-based processor (matches columns starting with 'ClinVar')
    processors = [ClinVarProcessor(pattern=r'^ClinVar')]
    df_processed = apply_processors(df, processors)
    
    print("Processed DataFrame:")
    print(df_processed)
    print(f"\nColumn types:")
    print(df_processed.dtypes)
    print("\n" + "="*60 + "\n")


if __name__ == '__main__':
    print("="*60)
    print("PROCESSOR WORKFLOW EXAMPLES")
    print("="*60 + "\n")
    
    example_basic_usage()
    example_custom_processor()
    example_with_metadata()
    example_regex_matching()
    
    print("All examples completed!")

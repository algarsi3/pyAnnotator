"""
Simple tests for the processor system.

Run with: pytest test_processors.py -v
Or: python test_processors.py
"""

import pandas as pd
import pytest
from pathlib import Path
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors import BaseProcessor, apply_processors
from src.processors.examples import (
    StringUppercaseProcessor,
    NumericNormalizeProcessor,
    MissingValueProcessor,
    RegexColumnProcessor
)


def test_base_processor_is_abstract():
    """BaseProcessor cannot be instantiated directly."""
    with pytest.raises(TypeError):
        BaseProcessor()


def test_string_uppercase_processor():
    """Test StringUppercaseProcessor matches and processes correctly."""
    df = pd.DataFrame({
        'gene_name': ['brca1', 'tp53'],
        'position': [1000, 2000]
    })
    
    processors = [StringUppercaseProcessor()]
    result = apply_processors(df, processors)
    
    assert result['gene_name'].tolist() == ['BRCA1', 'TP53']
    assert result['position'].tolist() == [1000, 2000]  # Unchanged


def test_missing_value_processor():
    """Test MissingValueProcessor fills missing values."""
    df = pd.DataFrame({
        'gene': ['A', None, 'C'],
        'score': [1.0, None, 3.0]
    })
    
    processors = [MissingValueProcessor(numeric_fill=-1, string_fill='UNKNOWN')]
    result = apply_processors(df, processors)
    
    assert result['gene'].tolist() == ['A', 'UNKNOWN', 'C']
    assert result['score'].tolist() == [1.0, -1, 3.0]


def test_numeric_normalize_processor():
    """Test NumericNormalizeProcessor normalizes scores."""
    df = pd.DataFrame({
        'cadd_score': [10, 20, 30, 40],
        'other': [1, 2, 3, 4]
    })
    
    processors = [NumericNormalizeProcessor()]
    result = apply_processors(df, processors)
    
    # cadd_score should be normalized
    assert result['cadd_score'].min() == 0.0
    assert result['cadd_score'].max() == 1.0
    
    # other should be unchanged (no 'score' in name)
    assert result['other'].tolist() == [1, 2, 3, 4]


def test_multiple_processors_chain():
    """Test applying multiple processors in sequence."""
    df = pd.DataFrame({
        'gene_name': ['brca1', None, 'tp53'],
        'impact_score': [10, 20, 30]
    })
    
    processors = [
        MissingValueProcessor(string_fill='UNKNOWN'),
        StringUppercaseProcessor(),
        NumericNormalizeProcessor()
    ]
    
    result = apply_processors(df, processors)
    
    # gene_name: filled then uppercased
    assert result['gene_name'].tolist() == ['BRCA1', 'UNKNOWN', 'TP53']
    
    # impact_score: normalized
    assert result['impact_score'].min() == 0.0
    assert result['impact_score'].max() == 1.0


def test_regex_column_processor():
    """Test RegexColumnProcessor with pattern matching."""
    
    class TestRegexProcessor(RegexColumnProcessor):
        def __init__(self):
            super().__init__(pattern=r'^ClinVar_', case_sensitive=False)
        
        def process(self, column_data):
            return column_data.str.upper()
    
    df = pd.DataFrame({
        'ClinVar_CLNSIG': ['pathogenic', 'benign'],
        'ClinVar_CLNDN': ['cancer', 'none'],
        'position': ['100', '200']
    })
    
    processors = [TestRegexProcessor()]
    result = apply_processors(df, processors)
    
    # ClinVar columns should be uppercased
    assert result['ClinVar_CLNSIG'].tolist() == ['PATHOGENIC', 'BENIGN']
    assert result['ClinVar_CLNDN'].tolist() == ['CANCER', 'NONE']
    
    # position should be unchanged
    assert result['position'].tolist() == ['100', '200']


def test_processor_with_metadata():
    """Test processor matching based on metadata."""
    
    class MetadataProcessor(BaseProcessor):
        def matches(self, column_name, column_data, **metadata):
            return metadata.get('source') == 'test_source'
        
        def process(self, column_data):
            return column_data + '_processed'
    
    df = pd.DataFrame({
        'col1': ['a', 'b'],
        'col2': ['c', 'd']
    })
    
    processors = [MetadataProcessor()]
    
    # With matching metadata
    result = apply_processors(df, processors, metadata={'source': 'test_source'})
    assert all('_processed' in val for val in result['col1'])
    
    # Without matching metadata
    result = apply_processors(df, processors, metadata={'source': 'other_source'})
    assert all('_processed' not in val for val in result['col1'])


def test_custom_processor():
    """Test creating a custom processor."""
    
    class ChromosomeFormatter(BaseProcessor):
        def matches(self, column_name, column_data, **metadata):
            return column_name.lower() == 'chromosome'
        
        def process(self, column_data):
            return 'chr' + column_data.astype(str)
    
    df = pd.DataFrame({
        'chromosome': ['1', '2', 'X'],
        'position': [100, 200, 300]
    })
    
    processors = [ChromosomeFormatter()]
    result = apply_processors(df, processors)
    
    assert result['chromosome'].tolist() == ['chr1', 'chr2', 'chrX']
    assert result['position'].tolist() == [100, 200, 300]


def test_empty_processor_list():
    """Test that empty processor list returns unchanged DataFrame."""
    df = pd.DataFrame({'a': [1, 2], 'b': [3, 4]})
    result = apply_processors(df, [])
    
    pd.testing.assert_frame_equal(result, df)


def test_processor_does_not_modify_original():
    """Test that processors don't modify the original DataFrame."""
    df = pd.DataFrame({'gene': ['brca1', 'tp53']})
    df_copy = df.copy()
    
    processors = [StringUppercaseProcessor()]
    result = apply_processors(df, processors)
    
    # Original should be unchanged
    pd.testing.assert_frame_equal(df, df_copy)
    
    # Result should be different
    assert not df.equals(result)


# Run tests if executed directly
if __name__ == '__main__':
    print("Running processor tests...\n")
    
    # Simple test runner if pytest not available
    test_functions = [
        test_string_uppercase_processor,
        test_missing_value_processor,
        test_numeric_normalize_processor,
        test_multiple_processors_chain,
        test_regex_column_processor,
        test_processor_with_metadata,
        test_custom_processor,
        test_empty_processor_list,
        test_processor_does_not_modify_original,
    ]
    
    passed = 0
    failed = 0
    
    for test_func in test_functions:
        try:
            test_func()
            print(f"✓ {test_func.__name__}")
            passed += 1
        except Exception as e:
            print(f"✗ {test_func.__name__}: {e}")
            failed += 1
    
    print(f"\n{passed} passed, {failed} failed")
    
    if failed > 0:
        sys.exit(1)

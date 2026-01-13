"""
Quick test for ChromosomePrefixRemover processor.
"""

import pandas as pd
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors import apply_processors, ChromosomePrefixRemover


def test_chromosome_prefix_remover():
    """Test removing chr prefix from chromosome fields."""
    
    # Test data with various chromosome formats
    df = pd.DataFrame({
        'chromosome': ['chr1', 'chr2', 'chrX', 'chrY', 'chrMT'],
        'position': [1000, 2000, 3000, 4000, 5000],
        'ref': ['A', 'C', 'G', 'T', 'A']
    })
    
    print("Original DataFrame:")
    print(df)
    print("\n" + "="*60 + "\n")
    
    # Apply processor
    processors = [ChromosomePrefixRemover()]
    df_processed = apply_processors(df, processors)
    
    print("Processed DataFrame:")
    print(df_processed)
    print("\n" + "="*60 + "\n")
    
    # Verify results
    expected = ['1', '2', 'X', 'Y', 'MT']
    actual = df_processed['chromosome'].tolist()
    
    print(f"Expected: {expected}")
    print(f"Actual:   {actual}")
    print(f"Match: {expected == actual}")
    
    assert expected == actual, f"Expected {expected}, got {actual}"
    print("\n✓ Test passed!")


def test_with_mixed_formats():
    """Test with mixed formats (some with chr, some without)."""
    
    df = pd.DataFrame({
        'chrom': ['chr1', '2', 'chrX', 'Y', None],
        'start': [100, 200, 300, 400, 500]
    })
    
    print("\nTest with mixed formats:")
    print("Original DataFrame:")
    print(df)
    print("\n" + "="*60 + "\n")
    
    processors = [ChromosomePrefixRemover()]
    df_processed = apply_processors(df, processors)
    
    print("Processed DataFrame:")
    print(df_processed)
    print("\n" + "="*60 + "\n")
    
    # All should have chr prefix removed
    expected = ['1', '2', 'X', 'Y', None]
    actual = df_processed['chrom'].tolist()
    
    print(f"Expected: {expected}")
    print(f"Actual:   {actual}")
    print(f"Match: {expected == actual}")
    
    assert expected == actual, f"Expected {expected}, got {actual}"
    print("✓ Test passed!")


def test_case_insensitive():
    """Test case-insensitive removal."""
    
    df = pd.DataFrame({
        'chromosome': ['CHR1', 'Chr2', 'chrX', 'CHRY']
    })
    
    print("\nTest case-insensitive:")
    print("Original DataFrame:")
    print(df)
    print("\n" + "="*60 + "\n")
    
    processors = [ChromosomePrefixRemover()]
    df_processed = apply_processors(df, processors)
    
    print("Processed DataFrame:")
    print(df_processed)
    print("\n" + "="*60 + "\n")
    
    expected = ['1', '2', 'X', 'Y']
    actual = df_processed['chromosome'].tolist()
    
    print(f"Expected: {expected}")
    print(f"Actual:   {actual}")
    print(f"Match: {expected == actual}")
    
    assert expected == actual, f"Expected {expected}, got {actual}"
    print("✓ Test passed!")


if __name__ == '__main__':
    print("="*60)
    print("Testing ChromosomePrefixRemover")
    print("="*60 + "\n")
    
    try:
        test_chromosome_prefix_remover()
        test_with_mixed_formats()
        test_case_insensitive()
        
        print("\n" + "="*60)
        print("All tests passed! ✓")
        print("="*60)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

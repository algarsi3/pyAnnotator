"""
Simple example showing how to use ChromosomePrefixRemover in your pipeline.
"""

import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.processors import apply_processors, ChromosomePrefixRemover


# Simulate loading some variant data
def load_variant_data():
    """Simulate loading variant data with chr prefix."""
    return pd.DataFrame({
        'chromosome': ['chr1', 'chr2', 'chrX', 'chrY', 'chr22'],
        'position': [12345, 67890, 11111, 22222, 33333],
        'ref': ['A', 'C', 'G', 'T', 'A'],
        'alt': ['G', 'T', 'A', 'C', 'G'],
        'gene': ['BRCA1', 'TP53', 'DMD', 'SRY', 'APOE']
    })


def main():
    print("Loading variant data...")
    df = load_variant_data()
    
    print("\nOriginal data:")
    print(df)
    print(f"\nChromosome column: {df['chromosome'].tolist()}")
    
    # Apply processor to remove chr prefix
    print("\nApplying ChromosomePrefixRemover...")
    processors = [ChromosomePrefixRemover()]
    df_clean = apply_processors(df, processors)
    
    print("\nCleaned data:")
    print(df_clean)
    print(f"\nChromosome column: {df_clean['chromosome'].tolist()}")
    
    print("\n✓ Done! Chromosome prefixes removed.")


if __name__ == '__main__':
    main()

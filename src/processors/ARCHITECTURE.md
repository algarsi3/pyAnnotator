# Processor System Architecture

## Overview
```
┌─────────────────────────────────────────────────────────────┐
│                    Processor Workflow                        │
└─────────────────────────────────────────────────────────────┘

Input DataFrame
      │
      ▼
┌─────────────────────────────────────────────────────────────┐
│  apply_processors(df, [Processor1, Processor2, ...])        │
└─────────────────────────────────────────────────────────────┘
      │
      ▼
For each column:
      │
      ├─► Processor1.matches(col_name, col_data, **metadata)?
      │        ├─ Yes ──► Processor1.process(col_data) ──► Update column
      │        └─ No ───► Skip
      │
      ├─► Processor2.matches(col_name, col_data, **metadata)?
      │        ├─ Yes ──► Processor2.process(col_data) ──► Update column
      │        └─ No ───► Skip
      │
      └─► ... (continue for all processors)
      │
      ▼
Output DataFrame (processed)
```

## Class Hierarchy
```
BaseProcessor (ABC)
    │
    ├─► matches(column_name, column_data, **metadata) -> bool
    └─► process(column_data) -> Series

Concrete Implementations:
    ├─► StringUppercaseProcessor
    ├─► NumericNormalizeProcessor
    ├─► MissingValueProcessor
    ├─► TypeBasedProcessor
    ├─► RegexColumnProcessor
    └─► ... (your custom processors)
```

## Matching Strategies
```
┌────────────────────────────────────────────┐
│         How to Match Columns?              │
├────────────────────────────────────────────┤
│                                            │
│  1. By Name                                │
│     'gene' in column_name                  │
│                                            │
│  2. By Data Type                           │
│     pd.api.types.is_numeric_dtype(...)     │
│                                            │
│  3. By Content                             │
│     column_data.isnull().any()             │
│                                            │
│  4. By Metadata                            │
│     metadata.get('source') == 'dbSNP'      │
│                                            │
│  5. By Regex Pattern                       │
│     regex.search(column_name)              │
│                                            │
│  6. Combined Logic                         │
│     (name check) AND (type check)          │
│                                            │
└────────────────────────────────────────────┘
```

## Integration Points in Annotation Pipeline
```
Load VCF/File
      │
      ▼
┌─────────────────────┐
│  Preprocessing      │ ◄─── apply_processors(df, preprocessing_processors)
│  - Standardize      │      • ChromosomeStandardizer
│  - Type conversions │      • PositionTypeConverter
│  - Clean data       │      • MissingValueHandler
└─────────────────────┘
      │
      ▼
┌─────────────────────┐
│  Custom Joins       │      (existing pipeline)
│  - ExactJoin        │
│  - RangeJoin        │
│  - etc.             │
└─────────────────────┘
      │
      ▼
┌─────────────────────┐
│  Postprocessing     │ ◄─── apply_processors(df, postprocessing_processors)
│  - Optimize memory  │      • CategoricalOptimizer
│  - Format output    │      • OutputFormatter
│  - Final cleanup    │      • FinalCleaner
└─────────────────────┘
      │
      ▼
Final Annotated DataFrame
```

## Example Flow
```
DataFrame: { 'gene_name': ['brca1', None], 'cadd_score': [10, 20] }
      │
      ▼
Processor 1: MissingValueProcessor
  - matches('gene_name', ...) ──► TRUE (has nulls)
  - process() ──► ['brca1', 'UNKNOWN']
  
  - matches('cadd_score', ...) ──► FALSE (no nulls)
      │
      ▼
Processor 2: StringUppercaseProcessor
  - matches('gene_name', ...) ──► TRUE ('gene' in name)
  - process() ──► ['BRCA1', 'UNKNOWN']
  
  - matches('cadd_score', ...) ──► FALSE (not gene-related)
      │
      ▼
Processor 3: NumericNormalizeProcessor
  - matches('gene_name', ...) ──► FALSE (not numeric)
  
  - matches('cadd_score', ...) ──► TRUE ('score' in name + numeric)
  - process() ──► [0.0, 1.0] (normalized)
      │
      ▼
Result: { 'gene_name': ['BRCA1', 'UNKNOWN'], 'cadd_score': [0.0, 1.0] }
```

## Comparison with Joins System
```
┌─────────────────────┬─────────────────────┐
│       Joins         │     Processors      │
├─────────────────────┼─────────────────────┤
│ Merge DataFrames    │ Transform columns   │
│ Multiple strategies │ Multiple conditions │
│ Has registry        │ No registry needed  │
│ Complex joins       │ Simple transforms   │
│ Between datasets    │ Within dataset      │
└─────────────────────┴─────────────────────┘
```

## Key Design Decisions

✓ Simple: No complex abstractions or registries
✓ Flexible: Match by name, type, content, or metadata
✓ Composable: Chain multiple processors easily
✓ Transparent: Logging shows what's happening
✓ Isolated: Each processor is independent
✓ Reusable: Write once, use everywhere

## File Organization
```
src/processors/
    ├── BaseProcessor.py       # Abstract base class (ABC)
    ├── workflow.py            # apply_processors() function
    ├── examples.py            # Example implementations
    ├── README.md              # Full documentation
    ├── QUICKSTART.md          # Quick reference
    └── ARCHITECTURE.md        # This file

examples/
    ├── processor_example.py              # Basic usage examples
    └── processor_integration_example.py  # Pipeline integration
```

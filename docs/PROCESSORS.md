# Processors

A simple and flexible system for applying preprocessing and postprocessing transformations to DataFrame columns based on conditions.

## Overview

The processor system allows you to:
- Define reusable transformations for DataFrame columns
- Apply transformations based on column name, content, data type, or metadata
- Chain multiple processors together in a workflow
- Keep transformation logic organized and maintainable

## Basic Concepts

### BaseProcessor

All processors inherit from `BaseProcessor` and implement two methods:

1. **`matches()`** - Determines if the processor should be applied to a column
2. **`process()`** - Applies the transformation to the column

### Workflow

Use `apply_processors()` to apply a list of processors to a DataFrame:

```python
from src.processors import apply_processors

processors = [Processor1(), Processor2(), Processor3()]
df_processed = apply_processors(df, processors)
```

## Creating a Custom Processor

```python
from src.processors import BaseProcessor
import pandas as pd

class MyProcessor(BaseProcessor):
    """Description of what this processor does."""
    
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        # Define matching condition
        # Examples:
        # - return 'score' in column_name
        # - return pd.api.types.is_numeric_dtype(column_data)
        # - return metadata.get('source') == 'ClinVar'
        return some_condition
    
    def process(self, column_data: pd.Series) -> pd.Series:
        # Apply transformation
        return transformed_data
```

## Matching Strategies

### By Column Name
```python
def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
    return 'gene' in column_name.lower()
```

### By Data Type
```python
def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
    return pd.api.types.is_numeric_dtype(column_data)
```

### By Content
```python
def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
    return column_data.isnull().any()  # Has missing values
```

### By Metadata
```python
def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
    return metadata.get('source') == 'dbSNP'
```

### By Regex Pattern
```python
from src.processors.examples import RegexColumnProcessor

class MyProcessor(RegexColumnProcessor):
    def __init__(self):
        super().__init__(pattern=r'^ClinVar_.*', case_sensitive=False)
    
    def process(self, column_data: pd.Series) -> pd.Series:
        # Your transformation
        return column_data
```

## Common Use Cases

### 1. Filling Missing Values
```python
class FillNAProcessor(BaseProcessor):
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        return column_data.isnull().any()
    
    def process(self, column_data: pd.Series) -> pd.Series:
        return column_data.fillna('NA')
```

### 2. Type Conversion
```python
class StringToIntProcessor(BaseProcessor):
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        return column_name in ['position', 'start', 'end']
    
    def process(self, column_data: pd.Series) -> pd.Series:
        return pd.to_numeric(column_data, errors='coerce').astype('Int64')
```

### 3. String Formatting
```python
class ChromosomeFormatter(BaseProcessor):
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        return column_name.lower() == 'chromosome'
    
    def process(self, column_data: pd.Series) -> pd.Series:
        return 'chr' + column_data.astype(str)
```

### 4. Categorical Conversion (Memory Optimization)
```python
class CategoricalProcessor(BaseProcessor):
    def matches(self, column_name: str, column_data: pd.Series, **metadata) -> bool:
        # Convert string columns with few unique values
        return (pd.api.types.is_string_dtype(column_data) and 
                column_data.nunique() < 100)
    
    def process(self, column_data: pd.Series) -> pd.Series:
        return column_data.astype('category')
```

## Examples

See `examples/processor_example.py` for complete working examples.

## Design Philosophy

This system is intentionally simple:
- **No registry**: Just instantiate processors and pass them in a list
- **No complex matching**: Simple boolean logic in `matches()`
- **No chaining within processors**: Chain by applying multiple processors
- **Clear separation**: Matching logic separate from processing logic

## Integration with Annotation Pipeline

Processors can be integrated at different stages:

### Preprocessing (before joins)
```python
from src.processors import apply_processors

# After loading VCF but before joins
df = load_vcf(file_path)
df = apply_processors(df, preprocessing_processors)
df = custom_joins(df, sources_list)
```

### Postprocessing (after joins)
```python
# After all joins
df = custom_joins(df, sources_list)
df = apply_processors(df, postprocessing_processors)
```

### Source-Specific Processing
```python
# Apply processors with source metadata
for source in sources_list:
    metadata = {'source': source.name, 'source_type': source.type}
    df = apply_processors(df, source_processors, metadata=metadata)
```

## Notes

- Processors are applied in the order they appear in the list
- Multiple processors can match and process the same column
- Processors operate on copies; the original DataFrame is not modified
- Use logging to see which processors are being applied

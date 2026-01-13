# VCF Progress Bar Implementation

This implementation adds a progress bar system to track the progress of VCF file processing operations using the `tqdm` library.

## Features

### VCFProgressManager
A simple and lightweight progress bar manager that:
- Tracks weighted progress across multiple processing steps
- Provides context manager support for automatic cleanup
- Can be disabled for batch processing scenarios
- Updates description dynamically to show current operation

### Progress Tracking in load_vcf()
The main `load_vcf()` function now includes:
- **Weighted step tracking**: Different operations have different weights based on their typical execution time
- **Real-time VCF conversion monitoring**: Tracks progress during the most time-consuming `vcf_to_tsv` operation
- **Minimal performance overhead**: Updates progress at controlled intervals to avoid impacting performance
- **Simple percentage-based tracking**: Uses straightforward percentage calculation and incremental updates

## Step Weights

The progress is divided into weighted steps:
- **Validation**: 2% - Input validation and path handling
- **Header Info**: 3% - Reading VCF header information
- **VCF to TSV**: 70% - Converting VCF to TSV (most time-consuming)
- **Read TSV**: 10% - Loading the TSV file into DataFrame
- **Process ANN**: 5% - Processing annotation fields
- **Process LOF/NMD**: 3% - Processing loss-of-function fields
- **Process SIFT**: 5% - Processing SIFT annotation fields
- **Finalize**: 2% - Final cleanup and column renaming

## Usage

### Basic Usage
```python
from src.vcf import load_vcf
from pathlib import Path

# Load VCF with progress bar (default behavior)
df = load_vcf(vcf_path=Path("data.vcf"), do_process_all=True)

# Disable progress bar for batch processing
df = load_vcf(vcf_path=Path("data.vcf"), show_progress=False)
```

### Standalone Progress Manager
```python
from src.vcf import VCFProgressManager

with VCFProgressManager(total_steps=100, description="Custom Processing") as progress:
    # Step 1
    progress.set_description("Loading data")
    # ... do work ...
    progress.update(30)
    
    # Step 2 with incremental updates
    progress.set_description("Processing")
    step_weight = 50  # This step is worth 50 points
    last_progress = 0
    
    for i in range(total_items):
        # ... do work for item i ...
        
        # Update progress periodically
        if i % update_interval == 0:
            percentage = i / total_items
            current_progress = int(percentage * step_weight)
            steps_to_update = current_progress - last_progress
            if steps_to_update > 0:
                progress.update(steps_to_update)
                last_progress = current_progress
    
    # Step 3
    progress.set_description("Finalizing")
    # ... do work ...
    progress.update(20)
```

## Implementation Details

The progress tracking uses a simple and efficient approach:

1. **Track file progress percentage**: Calculate how much of the file has been processed (0.0 to 1.0)
2. **Convert to step weight**: Multiply percentage by the step's total weight
3. **Update incrementally**: Only update the difference since the last update
4. **Complete the step**: Ensure the full weight is applied when the step finishes

```python
# Simple progress tracking pattern
lines_processed = 0
last_progress_update = 0
step_weight = 70  # Total weight for this step

for line in file:
    lines_processed += 1
    
    if lines_processed % update_interval == 0:
        # Calculate percentage (0.0 to 1.0)
        progress_percentage = lines_processed / total_lines
        # Convert to steps for this operation
        current_progress_steps = int(progress_percentage * step_weight)
        # Only update the difference
        steps_to_update = current_progress_steps - last_progress_update
        if steps_to_update > 0:
            progress_manager.update(steps_to_update)
            last_progress_update = current_progress_steps

# Ensure completion
remaining_steps = step_weight - last_progress_update
if remaining_steps > 0:
    progress_manager.update(remaining_steps)
```

## Performance Considerations

The implementation is designed to minimize performance overhead:

1. **Controlled Update Frequency**: Progress is only updated at intervals (max 100 times per operation)
2. **Efficient Variant Counting**: Uses `bcftools` for fast variant counting when possible
3. **Simple Arithmetic**: Uses basic percentage calculations and integer arithmetic
4. **No Complex State Tracking**: No dynamic attributes or complex state management
5. **Fallback Mechanisms**: Falls back to faster processing methods if progress tracking fails

## Example

Run the example script to see the progress bar in action:

```bash
# Demo standalone progress manager
python examples/progress_example.py

# Demo VCF loading with actual file
python examples/progress_example.py path/to/your/file.vcf
```

## Configuration

The progress bar can be customized by modifying the step weights in the `load_vcf()` function:

```python
STEP_WEIGHTS = {
    'validation': 2,
    'header_info': 3,
    'vcf_to_tsv': 70,  # Adjust based on your typical workload
    'read_tsv': 10,
    'process_ann': 5,
    'process_lof_nmd': 3,
    'process_sift': 5,
    'finalize': 2
}
```

The weights should always sum to 100 for accurate percentage display.

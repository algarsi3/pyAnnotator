#!/usr/bin/env python3
"""
Example script demonstrating the VCF progress bar functionality.
"""

import sys
from pathlib import Path

# Add the src directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.vcf import load_vcf, VCFProgressManager

def demo_progress_manager():
    """Demonstrate the VCFProgressManager independently."""
    print("Demo: VCFProgressManager standalone usage")
    
    with VCFProgressManager(total_steps=100, description="Demo Processing") as progress:
        import time
        
        # Simulate different processing steps
        progress.set_description("Step 1: Initialization")
        time.sleep(0.5)
        progress.update(10)
        
        progress.set_description("Step 2: Data loading")
        time.sleep(1)
        progress.update(30)
        
        progress.set_description("Step 3: Processing with incremental updates")
        # Simulate incremental processing with simple tracking
        step_weight = 40  # This step is worth 40 points
        last_progress = 0
        
        for i in range(21):  # 0 to 20, so 21 iterations
            time.sleep(0.1)
            # Calculate current progress percentage (0.0 to 1.0)
            percentage = i / 20.0
            # Convert to progress steps for this operation
            current_progress = int(percentage * step_weight)
            # Only update the difference since last update
            steps_to_update = current_progress - last_progress
            if steps_to_update > 0:
                progress.update(steps_to_update)
                last_progress = current_progress
        
        progress.set_description("Step 4: Finalization")
        time.sleep(0.5)
        progress.update(20)
    
    print("Demo completed!")

def demo_vcf_loading(vcf_path: str):
    """Demonstrate VCF loading with progress tracking."""
    print(f"Demo: Loading VCF file {vcf_path} with progress tracking")
    
    try:
        # Load VCF with progress bar enabled
        df = load_vcf(
            vcf_path=Path(vcf_path),
            show_progress=True,
            do_process_all=True
        )
        
        print(f"Successfully loaded VCF with {len(df)} variants and {len(df.columns)} columns")
        print("First few columns:", df.columns[:10].tolist())
        
    except FileNotFoundError:
        print(f"VCF file not found: {vcf_path}")
        print("Please provide a valid VCF file path to test the functionality")
    except Exception as e:
        print(f"Error loading VCF: {e}")

def main():
    """Main function to run demos."""
    print("VCF Progress Bar Demo\n")
    
    # Demo 1: Standalone progress manager
    demo_progress_manager()
    print()
    
    # Demo 2: VCF loading (requires actual VCF file)
    if len(sys.argv) > 1:
        vcf_path = sys.argv[1]
        demo_vcf_loading(vcf_path)
    else:
        print("To test VCF loading with progress, provide a VCF file path:")
        print(f"python {sys.argv[0]} path/to/your/file.vcf")

if __name__ == "__main__":
    main()

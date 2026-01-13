"""
Example usage of TranscriptCRUD for common transcript operations.
"""

import sys
from pathlib import Path
# Add the src directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent))

import asyncio
from src.utils.prisma.transcript import TranscriptCRUD

async def example_bulk_operations():
    """Example of how to use the bulk transcript operations."""
    
    transcript_crud = TranscriptCRUD()
    
    # Example 1: Bulk insert transcripts (first use case)
    print("=== Example 1: Bulk Store ===")
    transcript_names = [
        "ENST00000373020",
        "ENST00000496761",
        "ENST00000612152",
        "ENST00000373020",  # duplicate - will be handled
        "ENST00000614008"
    ]
    
    await transcript_crud.bulk_store(transcript_names)
    print(f"Stored transcripts (duplicates and existing ones skipped)")
    
    # Example 2: Get or create mapping (second use case - most common)
    print("\n=== Example 2: Get Mapping with Creation ===")
    new_transcripts = [
        "ENST00000373020",  # already exists
        "ENST00000999999",  # new
        "ENST00000888888",  # new
        "ENST00000496761"   # already exists
    ]
    
    mapping = await transcript_crud.get_mapping_for(new_transcripts)
    print("Transcript name -> ID mapping:")
    for name, transcript_id in mapping.items():
        print(f"  {name} -> {transcript_id}")
    
    # Example 3: Get all transcripts mapping
    print("\n=== Example 3: Get All Transcripts ===")
    all_mapping = await transcript_crud.get_name_to_id_mapping()
    print(f"Total transcripts in database: {len(all_mapping)}")
    
    await transcript_crud.disconnect()

if __name__ == "__main__":
    asyncio.run(example_bulk_operations())
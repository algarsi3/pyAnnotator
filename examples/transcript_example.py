#!/usr/bin/env python3
"""
Example demonstrating transcript management functionality.

This script shows how to:
1. Fetch transcripts from Ensembl
2. Store them in the database
3. Retrieve and use transcript mappings
"""

import asyncio
from pathlib import Path
import sys

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from src.transcripts import get_ensembl_transcripts
from src.utils.prisma.transcript import TranscriptCRUD


async def main():
    """Main example function demonstrating transcript operations."""
    
    transcript_crud = TranscriptCRUD()
    
    try:
        print("🔍 Example: Transcript Management")
        print("=" * 50)
        
        # 1. Check existing transcripts
        print("\n1. Checking existing transcripts in database...")
        existing_transcripts = await transcript_crud.get_all()
        print(f"   Found {len(existing_transcripts)} existing transcripts")
        
        # 2. If no transcripts exist, demonstrate fetching from Ensembl
        if len(existing_transcripts) == 0:
            print("\n2. No transcripts found. Fetching from Ensembl...")
            print("   Note: This may take a few minutes...")
            
            # Fetch transcripts (this is what the CLI command does)
            transcript_names = get_ensembl_transcripts()
            print(f"   Fetched {len(transcript_names)} transcripts from Ensembl")
            
            # Store in database
            print("   Storing in database...")
            await transcript_crud.bulk_store(transcript_names)
            
            final_count = len(await transcript_crud.get_all())
            print(f"   ✅ Stored {final_count} transcripts in database")
        
        # 3. Demonstrate getting specific transcript mappings
        print("\n3. Demonstrating transcript mapping retrieval...")
        
        # Get some example transcript names
        all_transcripts = await transcript_crud.get_all()
        if len(all_transcripts) >= 5:
            example_names = [t.transcript_name for t in all_transcripts[:5]]
            
            # Get mappings for these transcripts
            mappings = await transcript_crud.get_mapping_for(example_names)
            
            print(f"   Example mappings for first 5 transcripts:")
            for name, transcript_id in mappings.items():
                print(f"     {name} -> ID {transcript_id}")
        
        # 4. Demonstrate get_or_create functionality
        print("\n4. Demonstrating get_or_create functionality...")
        test_transcript_name = "ENST00000000000"  # This likely doesn't exist
        
        transcript = await transcript_crud.get_or_create(test_transcript_name)
        print(f"   Created/retrieved transcript: {transcript.transcript_name} (ID: {transcript.id})")
        
        print("\n✅ Example completed successfully!")
        
    except Exception as e:
        print(f"❌ Error in example: {e}")
        raise
    finally:
        await transcript_crud.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
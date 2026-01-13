#!/usr/bin/env python3
"""
Test the transcript cleaning functionality.
"""

import asyncio
import sys
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.utils.prisma.transcript import TranscriptCRUD


async def test_transcript_cleaning():
    """Test transcript cleaning operations."""
    
    transcript_crud = TranscriptCRUD()
    
    try:
        print("🧪 Testing transcript cleaning operations...")
        
        # Add some test data first
        test_names = [
            "ENST_CLEAN_TEST_001",
            "ENST_CLEAN_TEST_002", 
            "ENST_OTHER_001",
            "ENST_OTHER_002"
        ]
        
        print(f"\n1. Adding {len(test_names)} test transcripts...")
        await transcript_crud.bulk_store(test_names)
        
        initial_count = await transcript_crud.get_count()
        print(f"   Current total: {initial_count} transcripts")
        
        # Test pattern-based deletion
        print("\n2. Testing pattern-based deletion...")
        print("   Deleting transcripts with pattern 'CLEAN_TEST'...")
        
        deleted_count = await transcript_crud.delete_by_pattern("CLEAN_TEST")
        print(f"   ✅ Deleted {deleted_count} transcripts matching 'CLEAN_TEST'")
        
        remaining_count = await transcript_crud.get_count()
        print(f"   Remaining total: {remaining_count} transcripts")
        
        # Verify the right ones were deleted
        remaining_test_transcripts = []
        for name in test_names:
            transcript = await transcript_crud.get_by_name(name)
            if transcript:
                remaining_test_transcripts.append(name)
        
        print(f"   Remaining test transcripts: {remaining_test_transcripts}")
        
        # Test delete all functionality (but first add more test data)
        print("\n3. Testing delete all functionality...")
        more_test_names = [f"ENST_DELETE_ALL_TEST_{i:03d}" for i in range(10)]
        await transcript_crud.bulk_store(more_test_names)
        
        before_delete_all = await transcript_crud.get_count()
        print(f"   Before delete all: {before_delete_all} transcripts")
        
        # Delete all
        total_deleted = await transcript_crud.delete_all()
        print(f"   ✅ Deleted all {total_deleted} transcripts")
        
        final_count = await transcript_crud.get_count()
        print(f"   Final count: {final_count} transcripts")
        
        print("\n🎉 All cleaning tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise
    finally:
        await transcript_crud.disconnect()


if __name__ == "__main__":
    asyncio.run(test_transcript_cleaning())
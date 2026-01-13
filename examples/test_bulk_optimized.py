#!/usr/bin/env python3
"""
Test the optimized bulk operations with a larger dataset.
"""

import asyncio
import sys
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.utils.prisma.transcript import TranscriptCRUD


async def test_large_bulk_operations():
    """Test bulk operations with a larger dataset to verify chunked processing."""
    
    transcript_crud = TranscriptCRUD()
    
    try:
        print("🧪 Testing optimized bulk operations...")
        
        # Create a larger test dataset (2500 items to trigger chunked processing)
        large_dataset = [f"ENST_BULK_TEST_{i:05d}" for i in range(2500)]
        
        print(f"📊 Testing with {len(large_dataset)} transcript names...")
        print("⚡ This should trigger chunked processing...")
        
        # Test the optimized bulk_store
        await transcript_crud.bulk_store(large_dataset)
        
        print("✅ Chunked bulk storage completed!")
        
        # Verify they were stored
        final_count = len(await transcript_crud.get_all())
        print(f"📈 Total transcripts in database: {final_count}")
        
        # Test get_mapping_for with a subset
        test_subset = large_dataset[:100] + [f"ENST_NEW_{i}" for i in range(10)]
        print(f"\n🔍 Testing get_mapping_for with {len(test_subset)} names...")
        
        mapping = await transcript_crud.get_mapping_for(test_subset)
        print(f"✅ Got mapping for {len(mapping)} transcripts")
        
        print("\n🎉 All optimized bulk tests passed!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise
    finally:
        await transcript_crud.disconnect()


if __name__ == "__main__":
    asyncio.run(test_large_bulk_operations())
#!/usr/bin/env python3
"""
Simple test script to verify transcript functionality works without transaction errors.
"""

import asyncio
import sys
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.utils.prisma.transcript import TranscriptCRUD


async def test_transcript_operations():
    """Test basic transcript operations to ensure they work without transaction errors."""
    
    transcript_crud = TranscriptCRUD()
    
    try:
        print("🧪 Testing transcript operations...")
        
        # Test 1: Connect and get current count
        print("\n1. Testing database connection...")
        await transcript_crud.connect()
        existing = await transcript_crud.get_all()
        print(f"   Current transcript count: {len(existing)}")
        
        # Test 2: Test individual create
        print("\n2. Testing individual transcript create...")
        test_name = "ENST_TEST_001"
        try:
            created = await transcript_crud.create(test_name)
            print(f"   ✅ Created transcript: {created.transcript_name} (ID: {created.id})")
        except Exception as e:
            if "UNIQUE constraint failed" in str(e):
                print(f"   ℹ️  Transcript {test_name} already exists (expected)")
            else:
                raise e
        
        # Test 3: Test bulk_store with small batch
        print("\n3. Testing bulk_store with small batch...")
        test_names = ["ENST_TEST_002", "ENST_TEST_003", "ENST_TEST_004"]
        await transcript_crud.bulk_store(test_names)
        print("   ✅ Bulk store completed successfully")
        
        # Test 4: Test get_mapping_for
        print("\n4. Testing get_mapping_for...")
        mapping = await transcript_crud.get_mapping_for(test_names + ["ENST_TEST_NEW"])
        print(f"   ✅ Got mapping for {len(mapping)} transcripts")
        for name, tid in mapping.items():
            print(f"     {name} -> {tid}")
        
        # Test 5: Final count
        final_count = len(await transcript_crud.get_all())
        print(f"\n✅ All tests passed! Final transcript count: {final_count}")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise
    finally:
        await transcript_crud.disconnect()


if __name__ == "__main__":
    asyncio.run(test_transcript_operations())
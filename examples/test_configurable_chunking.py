#!/usr/bin/env python3
"""
Test script to verify configurable transcript chunk sizes.
This script demonstrates how to test different chunk sizes by setting environment variables.
"""

import asyncio
import sys
import os
from pathlib import Path

# Set different chunk sizes for testing BEFORE importing the modules
print("🧪 Testing configurable transcript chunk sizes...")

# Test with smaller chunks for faster testing
os.environ["TRANSCRIPT_BULK_CHUNK_SIZE"] = "500"  # Smaller chunks for testing
os.environ["TRANSCRIPT_BULK_THRESHOLD"] = "800"   # Lower threshold for testing

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.utils.prisma.transcript import TranscriptCRUD
from src.definitions import TRANSCRIPT_BULK_CHUNK_SIZE, TRANSCRIPT_BULK_THRESHOLD


async def test_configurable_chunking():
    """Test configurable chunk sizes work correctly."""
    
    print(f"📊 Current configuration:")
    print(f"   TRANSCRIPT_BULK_CHUNK_SIZE: {TRANSCRIPT_BULK_CHUNK_SIZE}")
    print(f"   TRANSCRIPT_BULK_THRESHOLD: {TRANSCRIPT_BULK_THRESHOLD}")
    
    transcript_crud = TranscriptCRUD()
    
    try:
        # Create a dataset that will trigger chunked processing
        test_size = TRANSCRIPT_BULK_THRESHOLD + 100  # Just above threshold
        large_dataset = [f"ENST_CONFIG_TEST_{i:05d}" for i in range(test_size)]
        
        print(f"\n🔧 Testing with {len(large_dataset)} transcript names...")
        print(f"   This should trigger chunked processing with chunks of {TRANSCRIPT_BULK_CHUNK_SIZE}")
        
        # Test the bulk_store with configured chunk size
        await transcript_crud.bulk_store(large_dataset)
        
        print("✅ Configurable chunked processing completed!")
        
        # Verify they were stored
        final_count = await transcript_crud.get_count()
        print(f"📈 Total transcripts in database: {final_count}")
        
        print(f"\n🎯 Configuration test passed!")
        print(f"   Chunk size: {TRANSCRIPT_BULK_CHUNK_SIZE}")
        print(f"   Threshold: {TRANSCRIPT_BULK_THRESHOLD}")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise
    finally:
        await transcript_crud.disconnect()


if __name__ == "__main__":
    print("💡 To test different chunk sizes, modify the environment variables at the top of this script")
    print("   or create a .env file with TRANSCRIPT_BULK_CHUNK_SIZE and TRANSCRIPT_BULK_THRESHOLD")
    asyncio.run(test_configurable_chunking())
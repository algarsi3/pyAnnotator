from typing import List, Dict, Optional, Any
from prisma.models import Transcript
from prisma import Prisma
from .client import PrismaClient
import asyncio
from tqdm import tqdm
from ...definitions import TRANSCRIPT_BULK_CHUNK_SIZE, TRANSCRIPT_BULK_THRESHOLD

class TranscriptCRUD(PrismaClient):
    async def create(self, transcript_name: str) -> Transcript:
        await self.connect()
        return await self.client.transcript.create(
            data={
                "transcript_name": transcript_name
            }
        )
    
    async def get_all(self) -> List[Transcript]:
        await self.connect()
        return await self.client.transcript.find_many()
    
    async def get_by_id(self, transcript_id: int) -> Optional[Transcript]:
        await self.connect()
        return await self.client.transcript.find_unique(
            where={"id": transcript_id}
        )
    
    async def get_by_name(self, transcript_name: str) -> Optional[Transcript]:
        await self.connect()
        return await self.client.transcript.find_unique(
            where={"transcript_name": transcript_name}
        )
    
    async def update(self, transcript_id: int, data: Dict[str, Any]) -> Transcript:
        await self.connect()
        return await self.client.transcript.update(
            where={"id": transcript_id},
            data=data
        )
    
    async def delete(self, transcript_id: int) -> Transcript:
        await self.connect()
        return await self.client.transcript.delete(
            where={"id": transcript_id}
        )
    
    async def get_or_create(self, transcript_name: str) -> Transcript:
        """Get transcript by name, create if it doesn't exist"""
        await self.connect()
        transcript = await self.client.transcript.find_unique(
            where={"transcript_name": transcript_name}
        )
        if transcript is None:
            transcript = await self.client.transcript.create(
                data={"transcript_name": transcript_name}
            )
        return transcript
    
    async def get_name_to_id_mapping(self) -> Dict[str, int]:
        """Get a mapping of transcript_name -> id for all transcripts"""
        await self.connect()
        transcripts = await self.client.transcript.find_many()
        return {transcript.transcript_name: transcript.id for transcript in transcripts}
    
    async def bulk_store(self, transcript_names: List[str]) -> None:
        """Store multiple transcripts efficiently using chunked processing and fresh clients"""
        # await self.connect()
        unique_names = list(dict.fromkeys(transcript_names))  # Remove duplicates
        
        print(f"Processing {len(unique_names)} unique transcript names...")
        
        # For large datasets, use chunked processing with fresh clients
        if len(unique_names) > TRANSCRIPT_BULK_THRESHOLD:
            await self._bulk_store_chunked(unique_names)
        else:
            # Use existing method for small datasets
            await self._bulk_store_small(unique_names)
    
    async def _bulk_store_small(self, unique_names: List[str]) -> None:
        """Handle small datasets with existing client"""
        await self.connect()
        existing = await self.client.transcript.find_many(
            where={"transcript_name": {"in": unique_names}}
        )
        existing_names = {t.transcript_name for t in existing}
        
        new_names = [name for name in unique_names if name not in existing_names]
        if new_names:
            for name in new_names:
                try:
                    await self.client.transcript.create(
                        data={"transcript_name": name}
                    )
                except Exception as e:
                    if "UNIQUE constraint failed" not in str(e):
                        raise e
    
    async def _bulk_store_chunked(self, unique_names: List[str]) -> None:
        """Handle large datasets with chunked processing and fresh clients"""
        chunk_size = TRANSCRIPT_BULK_CHUNK_SIZE
        total_chunks = (len(unique_names) + chunk_size - 1) // chunk_size
        
        print(f"Using chunked processing: {total_chunks} chunks of {chunk_size} transcripts")
        
        with tqdm(total=len(unique_names), desc="Storing transcripts", unit="transcript") as pbar:
            for i in range(0, len(unique_names), chunk_size):
                chunk = unique_names[i:i + chunk_size]
                await self._process_chunk_with_fresh_client(chunk)
                pbar.update(len(chunk))
    
    async def _process_chunk_with_fresh_client(self, chunk: List[str]) -> None:
        """Process a chunk of transcripts using a fresh Prisma client"""
        # Create fresh client to avoid transaction issues
        fresh_client = Prisma()
        try:
            await fresh_client.connect()
            
            # Check existing in this chunk
            existing = await fresh_client.transcript.find_many(
                where={"transcript_name": {"in": chunk}}
            )
            existing_names = {t.transcript_name for t in existing}
            
            # Filter out existing ones
            new_names = [name for name in chunk if name not in existing_names]
            
            if new_names:
                # Use transaction with fresh client for this chunk
                try:
                    async with fresh_client.tx() as tx:
                        for name in new_names:
                            await tx.transcript.create(
                                data={"transcript_name": name}
                            )
                except Exception as e:
                    # Fallback to individual creates if transaction fails
                    if "UNIQUE constraint failed" in str(e) or "Transaction" in str(e):
                        for name in new_names:
                            try:
                                await fresh_client.transcript.create(
                                    data={"transcript_name": name}
                                )
                            except Exception as inner_e:
                                if "UNIQUE constraint failed" not in str(inner_e):
                                    raise inner_e
                    else:
                        raise e
                        
        finally:
            if fresh_client.is_connected():
                await fresh_client.disconnect()
    
    async def get_mapping_for(self, transcript_names: List[str]) -> Dict[str, int]:
        """Get name -> id mapping for specific transcripts, creating missing ones"""
        await self.connect()
        unique_names = list(dict.fromkeys(transcript_names))
        
        # Get existing
        existing = await self.client.transcript.find_many(
            where={"transcript_name": {"in": unique_names}}
        )
        mapping = {t.transcript_name: t.id for t in existing}
        
        # Create missing in bulk (SQLite compatible)
        missing_names = [name for name in unique_names if name not in mapping]
        if missing_names:
            # For large datasets, use bulk_store and then re-query
            if len(missing_names) > TRANSCRIPT_BULK_THRESHOLD:
                await self.bulk_store(missing_names)
                # Re-query to get the new mappings
                new_transcripts = await self.client.transcript.find_many(
                    where={"transcript_name": {"in": missing_names}}
                )
                for t in new_transcripts:
                    mapping[t.transcript_name] = t.id
            else:
                # Use individual creates for small datasets
                created_transcripts = []
                for name in missing_names:
                    try:
                        created_transcript = await self.client.transcript.create(
                            data={"transcript_name": name}
                        )
                        created_transcripts.append(created_transcript)
                    except Exception as e:
                        # Skip if transcript already exists (race condition) but try to get it
                        if "UNIQUE constraint failed" in str(e):
                            existing_transcript = await self.client.transcript.find_unique(
                                where={"transcript_name": name}
                            )
                            if existing_transcript:
                                created_transcripts.append(existing_transcript)
                        else:
                            raise e
                
                # Add newly created transcripts to mapping
                for t in created_transcripts:
                    mapping[t.transcript_name] = t.id
                
        return mapping
    
    async def delete_all(self) -> int:
        """Delete all transcripts from the database. Returns count of deleted transcripts."""
        await self.connect()
        
        # Get current count first
        current_count = len(await self.client.transcript.find_many())
        
        if current_count == 0:
            return 0
        
        # Use fresh client for bulk delete to avoid transaction issues
        fresh_client = Prisma()
        try:
            await fresh_client.connect()
            
            # Delete all transcripts
            await fresh_client.transcript.delete_many()
            
            return current_count
            
        finally:
            if fresh_client.is_connected():
                await fresh_client.disconnect()
    
    async def delete_by_pattern(self, pattern: str) -> int:
        """Delete transcripts that match a name pattern. Returns count of deleted transcripts."""
        await self.connect()
        
        # Find matching transcripts
        matching_transcripts = await self.client.transcript.find_many(
            where={"transcript_name": {"contains": pattern}}
        )
        
        if not matching_transcripts:
            return 0
        
        # Delete matching transcripts
        deleted_count = 0
        for transcript in matching_transcripts:
            await self.client.transcript.delete(
                where={"id": transcript.id}
            )
            deleted_count += 1
        
        return deleted_count
    
    async def get_count(self) -> int:
        """Get the total count of transcripts in the database."""
        await self.connect()
        transcripts = await self.client.transcript.find_many()
        return len(transcripts)
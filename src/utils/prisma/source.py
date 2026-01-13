from typing import List, Dict, Optional, Any
from prisma.models import Source
from src.utils.prisma.client import PrismaClient

class SourceCRUD(PrismaClient):
    async def create(self, name: str, path: str, assembly: str, join_type: str, join_column: str) -> Source:
        await self.connect()
        return await self.client.source.create(
            data={
                "name": name,
                "path": path,
                "assembly": assembly,
                "join_type": join_type,
                "join_column": join_column
            }
        )
    
    async def get_all(self) -> List[Source]:
        await self.connect()
        return await self.client.source.find_many()
    
    async def get_by_id(self, source_id: str) -> Optional[Source]:
        await self.connect()
        return await self.client.source.find_unique(
            where={"id": source_id}
        )
    
    async def get_by_name(self, name: str) -> List[Source]:
        await self.connect()
        return await self.client.source.find_many(
            where={"name": name}
        )
    
    async def get_by_assembly(self, assembly: str) -> List[Source]:
        await self.connect()
        return await self.client.source.find_many(
            where={"assembly": assembly}
        )
    
    async def update(self, source_id: str, data: Dict[str, Any]) -> Source:
        await self.connect()
        return await self.client.source.update(
            where={"id": source_id},
            data=data
        )
    
    async def delete(self, source_id: str) -> Source:
        await self.connect()
        return await self.client.source.delete(
            where={"id": source_id}
        )
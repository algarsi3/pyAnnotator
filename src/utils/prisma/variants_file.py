from typing import List, Dict, Optional, Any
from prisma.models import VariantsFile
from .client import PrismaClient

class VariantsFileCRUD(PrismaClient):
    async def create(self, name: str, path: str, assembly: str) -> VariantsFile:
        await self.connect()
        return await self.client.variantsfile.create(
            data={
                "name": name,
                "path": path,
                "assembly": assembly
            }
        )
    
    async def get_all(self) -> List[VariantsFile]:
        await self.connect()
        return await self.client.variantsfile.find_many()
    
    async def get_by_id(self, variants_file_id: str) -> Optional[VariantsFile]:
        await self.connect()
        return await self.client.variantsfile.find_unique(
            where={"id": variants_file_id}
        )
    
    async def get_by_name(self, name: str) -> List[VariantsFile]:

        await self.connect()
        return await self.client.variantsfile.find_many(
            where={"name": name}
        )
    
    async def get_by_assembly(self, assembly: str) -> List[VariantsFile]:
        await self.connect()
        return await self.client.variantsfile.find_many(
            where={"assembly": assembly}
        )
    
    async def update(self, variants_file_id: str, data: Dict[str, Any]) -> VariantsFile:
        await self.connect()
        return await self.client.variantsfile.update(
            where={"id": variants_file_id},
            data=data
        )
    
    async def delete(self, variants_file_id: str) -> VariantsFile:
        await self.connect()
        return await self.client.variantsfile.delete(
            where={"id": variants_file_id}
        )
from prisma import Prisma
from ...config import config

class PrismaClient:
    _instance = None
    _client = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(PrismaClient, cls).__new__(cls)
            cls._client = Prisma()
        return cls._instance
    
    async def connect(self):
        if not self._client.is_connected():
            await self._client.connect()
    
    async def disconnect(self):
        if self._client.is_connected():
            await self._client.disconnect()
    
    @property
    def client(self):
        return self._client
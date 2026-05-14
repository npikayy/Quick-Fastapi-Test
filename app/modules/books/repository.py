from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection
from typing import Optional, List
from bson import ObjectId

class BookRepository:
    def __init__(self, collection: AsyncIOMotorCollection):
        self.collection = collection

    async def insert_one(self, data: dict) -> dict:
        new_book = await self.collection.insert_one(data)
        return new_book

    async def find_one(self, query: dict) -> Optional[dict]:
        return await self.collection.find_one(query)

    async def find(self, query: dict) -> List[dict]:
        books = []
        async for book in self.collection.find(query):
            books.append(book)
        return books
    
    async def insert_many(self, data: List[dict]):
        result = await self.collection.insert_many(data)
        return result.inserted_ids

    async def update_one(self, query: dict, update_data: dict) -> int:
        result = await self.collection.update_one(query, {"$set": update_data})
        return result.modified_count

    async def delete_one(self, query: dict) -> int:
        result = await self.collection.delete_one(query)
        return result.deleted_count

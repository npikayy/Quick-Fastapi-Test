from motor.motor_asyncio import AsyncIOMotorCollection

class UserRepository:
    def __init__(self, collection: AsyncIOMotorCollection):
        self.collection = collection

    async def insert_one(self, user_data: dict) -> dict:
        result = await self.collection.insert_one(user_data)
        user_data["id"] = str(result.inserted_id)
        return user_data

    async def find_one(self, query: dict) -> dict | None:
        return await self.collection.find_one(query)

    async def update_one(self, query: dict, update_data: dict) -> int:
        result = await self.collection.update_one(query, {"$set": update_data})
        return result.modified_count
    
    async def delete_one(self, query: dict) -> int:
        result = await self.collection.delete_one(query)
        return result.deleted_count

from motor.motor_asyncio import AsyncIOMotorClient
from config.settings import settings

client = AsyncIOMotorClient(settings.MONGO_DETAILS)
database = client.test_db
user_collection = database.get_collection("users_collection")

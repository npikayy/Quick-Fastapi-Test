from motor.motor_asyncio import AsyncIOMotorClient
import certifi
from config.settings import settings

client = AsyncIOMotorClient(settings.MONGO_DETAILS, tlsCAFile=certifi.where())
database = client.test_db
user_collection = database.get_collection("users_collection")
book_collection = database.get_collection("books_collection")


from fastapi import FastAPI
from db.database import user_collection
from routers.auth.auth import router as AuthRouter

app = FastAPI(title="FastAPI MongoDB Auth API")

# Include các routers
app.include_router(AuthRouter, prefix="/user")

@app.on_event("startup")
async def startup_db_client():
    try:
        await user_collection.database.command("ping")
        await user_collection.create_index([("email", 1)], unique=True)
        print("Đã kết nối thành công tới MongoDB và đảm bảo Unique Index!")
    except Exception as e:
        print(f"Lỗi kết nối MongoDB: {e}")

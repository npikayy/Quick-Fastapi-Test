from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from db.database import user_collection
from routers.auth.auth import router as AuthRouter
from routers.books.books_route import router as BookRouter

app = FastAPI(title="FastAPI MongoDB Auth API")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Mount static files
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

# Include các routers
app.include_router(AuthRouter, prefix="/user")
app.include_router(BookRouter, prefix="/api/books", tags=["books"])

@app.get("/")
async def read_index():
    return FileResponse(os.path.join("static", "index.html"))

@app.get("/books")
async def read_books_page():
    return FileResponse(os.path.join("static", "books.html"))

@app.on_event("startup")
async def startup_db_client():
    try:
        await user_collection.database.command("ping")
        await user_collection.create_index([("email", 1)], unique=True)
        print("Đã kết nối thành công tới MongoDB và đảm bảo Unique Index!")
    except Exception as e:
        print(f"Lỗi kết nối MongoDB: {e}")

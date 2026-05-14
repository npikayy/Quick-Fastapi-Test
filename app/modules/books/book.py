from fastapi import APIRouter, HTTPException, Body, status, UploadFile, File, Depends
from fastapi.encoders import jsonable_encoder
from typing import List
from .models import BookSchema, UpdateBookModel
from modules.user.models import ResponseModel
from bson import ObjectId
import os
import cloudinary.uploader
from dotenv import load_dotenv

load_dotenv()

import core.database as db
from .repository import BookRepository
from .service import (
    add_book_to_db,
    add_books_to_db, 
    get_all_books_from_db, 
    get_book_by_id_from_db, 
    update_book_in_db,
    delete_book_from_db,
    import_from_google_books,
    search_google_books,
    delete_multiple_books
)

router = APIRouter()

# Cloudinary Config
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True
)

def get_book_repository():
    return BookRepository(db.book_collection)

# --- Static Routes First ---

@router.get("/google-search")
async def google_search(q: str):
    results = await search_google_books(q)
    return {"data": results}

@router.post("/google-import")
async def google_import(q: str, book_repo: BookRepository = Depends(get_book_repository)):
    new_book = await import_from_google_books(q, book_repo)
    if new_book:
        return ResponseModel(new_book, "Book imported from Google successfully")
    raise HTTPException(status_code=404, detail="No books found on Google")

@router.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    try:
        if os.getenv("CLOUDINARY_CLOUD_NAME"):
            result = cloudinary.uploader.upload(file.file)
            return {"image_url": result.get("secure_url")}
        else:
            upload_dir = "app/static/uploads"
            if not os.path.exists(upload_dir):
                os.makedirs(upload_dir)
            file_path = os.path.join(upload_dir, file.filename)
            with open(file_path, "wb") as buffer:
                buffer.write(await file.read())
            return {"image_url": f"/static/uploads/{file.filename}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# --- Dynamic Routes Later ---

@router.post("/", response_description="Add a new book")
async def create_book(book: BookSchema = Body(...), book_repo: BookRepository = Depends(get_book_repository)):
    book_data = jsonable_encoder(book)
    new_book = await add_book_to_db(book_data, book_repo)
    return ResponseModel(new_book, "Book added successfully.")

@router.post("/bulk", response_description="Add multiple books")
async def create_bulk_books(books: List[BookSchema] = Body(...), book_repo: BookRepository = Depends(get_book_repository)):
    books_data = jsonable_encoder(books)
    new_books = await add_books_to_db(books_data, book_repo)
    return ResponseModel(new_books, f"{len(new_books)} books added successfully.")

@router.get("/", response_description="List all books")
async def get_books(q: str = None, book_type: str = None, book_repo: BookRepository = Depends(get_book_repository)):
    books = await get_all_books_from_db(book_repo, q, book_type)
    return {"data": books}

@router.get("/{id}", response_description="Get a single book")
async def get_book_data(id: str, book_repo: BookRepository = Depends(get_book_repository)):
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    book = await get_book_by_id_from_db(id, book_repo)
    if book:
        return {"data": book}
    raise HTTPException(status_code=404, detail=f"Book {id} not found")

@router.put("/{id}")
async def update_book_data(id: str, req: UpdateBookModel = Body(...), book_repo: BookRepository = Depends(get_book_repository)):
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    update_data = {k: v for k, v in req.dict().items() if v is not None}
    updated_book = await update_book_in_db(id, update_data, book_repo)
    if updated_book:
        return ResponseModel(updated_book, "Book updated successfully")
    raise HTTPException(status_code=404, detail=f"Book {id} not found")

@router.delete("/{id}")
async def delete_book_data(id: str, book_repo: BookRepository = Depends(get_book_repository)):
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    deleted = await delete_book_from_db(id, book_repo)
    if deleted:
        return ResponseModel(f"Book with ID: {id} removed", "Book deleted successfully")
    raise HTTPException(status_code=404, detail=f"Book {id} not found")

@router.post("/bulk-delete")
async def bulk_delete_books(ids: List[str] = Body(...), book_repo: BookRepository = Depends(get_book_repository)):
    deleted_count = await delete_multiple_books(ids, book_repo)
    return ResponseModel(f"{deleted_count} books removed", "Bulk deletion successful")

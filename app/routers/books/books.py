from fastapi import APIRouter, HTTPException, Body, status
from fastapi.encoders import jsonable_encoder
from typing import List
from bson import ObjectId

from .models import BookSchema, UpdateBookModel
from db.database import book_collection

router = APIRouter()

def book_helper(book) -> dict:
    return {
        "id": str(book["_id"]),
        "title": book["title"],
        "author": book["author"],
        "description": book.get("description"),
        "published_year": book["published_year"],
        "book_type": book["book_type"]
    }

@router.post("/", response_description="Add new book", response_model=BookSchema)
async def add_book(book: BookSchema = Body(...)):
    book = jsonable_encoder(book)
    new_book = await book_collection.insert_one(book)
    created_book = await book_collection.find_one({"_id": new_book.inserted_id})
    return book_helper(created_book)

@router.get("/", response_description="List all books")
async def get_books():
    books = []
    async for book in book_collection.find():
        books.append(book_helper(book))
    return {"data": books}

@router.get("/{id}", response_description="Get a single book")
async def get_book(id: str):
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    book = await book_collection.find_one({"_id": ObjectId(id)})
    if book:
        return {"data": book_helper(book)}
    raise HTTPException(status_code=404, detail=f"Book {id} not found")

@router.put("/{id}", response_description="Update a book")
async def update_book(id: str, req: UpdateBookModel = Body(...)):
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    req = {k: v for k, v in req.dict().items() if v is not None}
    if len(req) >= 1:
        update_result = await book_collection.update_one(
            {"_id": ObjectId(id)}, {"$set": req}
        )
        if update_result.modified_count == 1:
            updated_book = await book_collection.find_one({"_id": ObjectId(id)})
            if updated_book:
                return {"message": "Book updated successfully", "data": book_helper(updated_book)}
    
    if (book := await book_collection.find_one({"_id": ObjectId(id)})) is not None:
        return {"message": "Book is unchanged", "data": book_helper(book)}

    raise HTTPException(status_code=404, detail=f"Book {id} not found")

@router.delete("/{id}", response_description="Delete a book")
async def delete_book(id: str):
    if not ObjectId.is_valid(id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    delete_result = await book_collection.delete_one({"_id": ObjectId(id)})
    if delete_result.deleted_count == 1:
        return {"message": "Book deleted successfully"}
    raise HTTPException(status_code=404, detail=f"Book {id} not found")

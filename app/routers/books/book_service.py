from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder
from typing import List
from bson import ObjectId

from db.database import book_collection

def book_helper(book) -> dict:
    return {
        "id": str(book["_id"]),
        "title": book["title"],
        "author": book["author"],
        "description": book.get("description"),
        "published_year": book["published_year"],
        "book_type": book["book_type"],
        "image_url": book.get("image_url")
    }

async def add_book_to_db(book_data: dict) -> dict:
    """Adds a book to the database."""
    new_book = await book_collection.insert_one(book_data)
    created_book = await book_collection.find_one({"_id": new_book.inserted_id})
    return book_helper(created_book)

async def get_all_books_from_db(q: str = None, book_type: str = None) -> List[dict]:
    """Retrieves books from the database with optional filtering."""
    query = {}
    if q:
        query["$or"] = [
            {"title": {"$regex": q, "$options": "i"}},
            {"author": {"$regex": q, "$options": "i"}}
        ]
    if book_type:
        query["book_type"] = book_type

    books = []
    async for book in book_collection.find(query):
        books.append(book_helper(book))
    return books

async def add_books_to_db(books_data: List[dict]) -> List[dict]:
    """Adds multiple books to the database."""
    if not books_data:
        return []
    result = await book_collection.insert_many(books_data)
    inserted_ids = result.inserted_ids
    
    inserted_books = []
    async for book in book_collection.find({"_id": {"$in": inserted_ids}}):
        inserted_books.append(book_helper(book))
    return inserted_books

async def search_google_books(search_query: str) -> List[dict]:
    """Fetches books from Google Books API without saving them."""
    import httpx
    url = f"https://www.googleapis.com/books/v1/volumes?q={search_query}&maxResults=8"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            data = response.json()
        except Exception as e:
            print(f"Error fetching from Google Books: {e}")
            return []
        
    items = data.get("items", [])
    results = []
    for item in items:
        info = item.get("volumeInfo", {})
        pub_date = info.get("publishedDate", "0")
        year = 0
        try:
            year = int(pub_date[:4]) if pub_date else 0
        except:
            pass

        results.append({
            "title": info.get("title", "No Title"),
            "author": ", ".join(info.get("authors", ["Unknown"])),
            "description": info.get("description", "No description available"),
            "published_year": year,
            "book_type": "physical",
            "image_url": info.get("imageLinks", {}).get("thumbnail")
        })
    return results

async def import_from_google_books(search_query: str) -> List[dict]:
    """Fetches and automatically saves books (original behavior)."""
    books_to_import = await search_google_books(search_query)
    if books_to_import:
        return await add_books_to_db(books_to_import)
    return []

async def get_book_by_id_from_db(id: str) -> dict | None:
    """Retrieves a single book by its ID from the database."""
    if not ObjectId.is_valid(id):
        return None # Indicate invalid ID
    book = await book_collection.find_one({"_id": ObjectId(id)})
    if book:
        return book_helper(book)
    return None

async def update_book_in_db(id: str, update_data: dict) -> dict | None:
    """Updates a book in the database."""
    if not ObjectId.is_valid(id):
        return None # Indicate invalid ID
    
    update_result = await book_collection.update_one(
        {"_id": ObjectId(id)}, {"$set": update_data}
    )
    
    if update_result.modified_count == 1:
        updated_book = await book_collection.find_one({"_id": ObjectId(id)})
        return book_helper(updated_book)
    return None

async def delete_book_from_db(id: str) -> int:
    """Deletes a book and its associated image from Cloudinary or local storage."""
    # 1. Fetch book details to get the image_url
    if not ObjectId.is_valid(id):
        return 0
    book = await book_collection.find_one({"_id": ObjectId(id)})
    if not book:
        return 0
    
    image_url = book.get("image_url")
    
    # 2. Handle image cleanup
    if image_url:
        # Case A: Local Storage
        if image_url.startswith("/static/uploads/"):
            try:
                import os
                # Get the absolute path to the static folder
                base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                # /static/uploads/filename -> static/uploads/filename
                relative_path = image_url.lstrip("/")
                file_path = os.path.join(base_dir, relative_path)
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f"Error deleting local image: {e}")
        
        # Case B: Cloudinary Storage
        elif "res.cloudinary.com" in image_url:
            try:
                import cloudinary.uploader
                # Extract public_id from URL
                # Format: .../upload/v12345/public_id.jpg
                parts = image_url.split("/")
                # The public_id is after the version (which starts with 'v')
                # and before the file extension
                filename_with_ext = parts[-1]
                public_id = filename_with_ext.split(".")[0]
                
                # If there are folders, they are between 'upload/' and the version
                # But our current upload doesn't use folders. 
                # To be safe, Cloudinary usually provides the public_id in the upload response.
                # Since we didn't save it, this simple split works for direct uploads.
                cloudinary.uploader.destroy(public_id)
            except Exception as e:
                print(f"Error deleting Cloudinary image: {e}")

    # 3. Delete from DB
    delete_result = await book_collection.delete_one({"_id": ObjectId(id)})
    return delete_result.deleted_count
async def delete_multiple_books(ids: List[str]) -> int:
    """Deletes multiple books and their images."""
    count = 0
    for id in ids:
        if await delete_book_from_db(id):
            count += 1
    return count

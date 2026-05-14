from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder
from typing import List
from bson import ObjectId

from .repository import BookRepository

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

async def add_book_to_db(book_data: dict, book_repository: BookRepository) -> dict:
    """Adds a book to the database."""
    new_book_result = await book_repository.insert_one(book_data)
    created_book = await book_repository.find_one({"_id": new_book_result.inserted_id})
    return book_helper(created_book)

async def get_all_books_from_db(book_repository: BookRepository, q: str = None, book_type: str = None) -> List[dict]:
    """Retrieves books from the database with optional filtering."""
    query = {}
    if q:
        query["$or"] = [
            {"title": {"$regex": q, "$options": "i"}},
            {"author": {"$regex": q, "$options": "i"}}
        ]
    if book_type:
        query["book_type"] = book_type

    books = await book_repository.find(query)
    return [book_helper(book) for book in books]

async def add_books_to_db(books_data: List[dict], book_repository: BookRepository) -> List[dict]:
    """Adds multiple books to the database."""
    if not books_data:
        return []
    inserted_ids = await book_repository.insert_many(books_data)
    
    inserted_books_data = await book_repository.find({"_id": {"$in": inserted_ids}})
    return [book_helper(book) for book in inserted_books_data]

async def search_google_books(search_query: str) -> List[dict]:
    """Fetches books from Google Books API using an optional API key."""
    import httpx
    import os
    from dotenv import load_dotenv

    # Đảm bảo load biến môi trường từ file .env
    load_dotenv()

    api_key = os.getenv("GOOGLE_BOOKS_API_KEY")
    url = f"https://www.googleapis.com/books/v1/volumes?q={search_query}&maxResults=40"

    if api_key:
        url += f"&key={api_key}"
        
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            data = response.json()
            
            if response.status_code != 200:
                error_msg = data.get("error", {}).get("message", "Unknown error")
                print(f"Google Books API Error: {error_msg}")
                return []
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

async def import_from_google_books(search_query: str, book_repository: BookRepository) -> List[dict]:
    """Fetches and automatically saves books (original behavior)."""
    books_to_import = await search_google_books(search_query)
    if books_to_import:
        return await add_books_to_db(books_to_import, book_repository)
    return []

async def get_book_by_id_from_db(id: str, book_repository: BookRepository) -> dict | None:
    """Retrieves a single book by its ID from the database."""
    if not ObjectId.is_valid(id):
        return None # Indicate invalid ID
    book = await book_repository.find_one({"_id": ObjectId(id)})
    if book:
        return book_helper(book)
    return None

async def update_book_in_db(id: str, update_data: dict, book_repository: BookRepository) -> dict | None:
    """Updates a book in the database."""
    if not ObjectId.is_valid(id):
        return None # Indicate invalid ID
    
    modified_count = await book_repository.update_one(
        {"_id": ObjectId(id)}, update_data
    )
    
    if modified_count == 1:
        updated_book = await book_repository.find_one({"_id": ObjectId(id)})
        return book_helper(updated_book)
    return None

async def delete_book_from_db(id: str, book_repository: BookRepository) -> int:
    """Deletes a book and its associated image from Cloudinary or local storage."""
    # 1. Fetch book details to get the image_url
    if not ObjectId.is_valid(id):
        return 0
    book = await book_repository.find_one({"_id": ObjectId(id)})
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
                parts = image_url.split("/")
                filename_with_ext = parts[-1]
                public_id = filename_with_ext.split(".")[0]
                cloudinary.uploader.destroy(public_id)
            except Exception as e:
                print(f"Error deleting Cloudinary image: {e}")

    # 3. Delete from DB
    delete_result = await book_repository.delete_one({"_id": ObjectId(id)})
    return delete_result

async def delete_multiple_books(ids: List[str], book_repository: BookRepository) -> int:
    """Deletes multiple books and their images."""
    count = 0
    for id in ids:
        if await delete_book_from_db(id, book_repository):
            count += 1
    return count

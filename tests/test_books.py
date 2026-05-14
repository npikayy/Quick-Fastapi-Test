import pytest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId

@pytest.mark.asyncio
async def test_add_book(client, mock_db_collections):
    _, mock_book_col = mock_db_collections
    
    # Mock return values for insertion and subsequent find
    mock_id = ObjectId()
    mock_book_col.insert_one.return_value = MagicMock(inserted_id=mock_id)
    mock_book_col.find_one.return_value = {
        "_id": mock_id,
        "title": "Test Book",
        "author": "Test Author",
        "published_year": 2024,
        "book_type": "ebook",
        "description": "Test description"
    }

    response = await client.post("/api/books/", json={
        "title": "Test Book",
        "author": "Test Author",
        "published_year": 2024,
        "book_type": "ebook",
        "description": "Test description"
    })
    
    assert response.status_code == 200
    assert response.json()["data"][0]["title"] == "Test Book"
    assert "id" in response.json()["data"][0]

@pytest.mark.asyncio
async def test_get_books(client, mock_db_collections):
    _, mock_book_col = mock_db_collections
    
    # Mock return value for find() - it should be an async iterator
    mock_books = [
        {"_id": ObjectId(), "title": "Book 1", "author": "A1", "published_year": 2020, "book_type": "physical"},
        {"_id": ObjectId(), "title": "Book 2", "author": "A2", "published_year": 2021, "book_type": "ebook"}
    ]
    
    # To mock "async for x in collection.find()":
    # 1. collection.find() must return an object
    # 2. that object must have an __aiter__ method
    # 3. __aiter__ must return an async iterator
    mock_cursor = MagicMock()
    mock_cursor.__aiter__ = MagicMock(return_value=AsyncMock())
    mock_cursor.__aiter__.return_value.__anext__.side_effect = mock_books + [StopAsyncIteration]
    mock_book_col.find.return_value = mock_cursor

    response = await client.get("/api/books/")
    
    assert response.status_code == 200
    assert len(response.json()["data"]) == 2
    assert response.json()["data"][0]["title"] == "Book 1"

@pytest.mark.asyncio
async def test_update_book(client, mock_db_collections):
    _, mock_book_col = mock_db_collections
    mock_id = str(ObjectId())
    
    mock_book_col.update_one.return_value = MagicMock(modified_count=1)
    mock_book_col.find_one.return_value = {
        "_id": ObjectId(mock_id),
        "title": "Updated Title",
        "author": "Test Author",
        "published_year": 2024,
        "book_type": "ebook"
    }

    response = await client.put(f"/api/books/{mock_id}", json={
        "title": "Updated Title"
    })
    
    assert response.status_code == 200
    assert response.json()["message"] == "Book updated successfully"
    assert response.json()["data"][0]["title"] == "Updated Title"

@pytest.mark.asyncio
async def test_delete_book(client, mock_db_collections):
    _, mock_book_col = mock_db_collections
    mock_id = str(ObjectId())
    
    # Need to mock find_one because delete_book_from_db calls it first
    mock_book_col.find_one.return_value = {
        "_id": ObjectId(mock_id),
        "image_url": None
    }
    mock_book_col.delete_one.return_value = MagicMock(deleted_count=1)

    response = await client.delete(f"/api/books/{mock_id}")
    
    assert response.status_code == 200
    assert response.json()["message"] == "Book deleted successfully"

@pytest.mark.asyncio
async def test_get_book_not_found(client, mock_db_collections):
    _, mock_book_col = mock_db_collections
    mock_id = str(ObjectId())
    
    mock_book_col.find_one.return_value = None

    response = await client.get(f"/api/books/{mock_id}")
    
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]

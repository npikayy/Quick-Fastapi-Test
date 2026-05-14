import pytest
import asyncio
import sys
import os
from httpx import AsyncClient, ASGITransport
from unittest.mock import MagicMock, AsyncMock

# Add root to sys.path so 'app' and 'core' imports work
sys.path.append(os.getcwd())

from app.main import app

@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

@pytest.fixture(autouse=True)
def mock_db_collections(monkeypatch):
    """
    Mock user_collection and book_collection to avoid connecting to real MongoDB
    """
    mock_user_col = MagicMock()
    mock_user_col.find_one = AsyncMock(return_value=None)
    mock_user_col.insert_one = AsyncMock()
    mock_user_col.update_one = AsyncMock()
    mock_user_col.delete_one = AsyncMock()
    
    mock_book_col = MagicMock()
    mock_book_col.find_one = AsyncMock()
    mock_book_col.insert_one = AsyncMock()
    mock_book_col.insert_many = AsyncMock()
    mock_book_col.update_one = AsyncMock()
    mock_book_col.delete_one = AsyncMock()
    
    # Patch the collections in the database module
    monkeypatch.setattr("core.database.database.user_collection", mock_user_col)
    monkeypatch.setattr("core.database.database.book_collection", mock_book_col)
    
    return mock_user_col, mock_book_col

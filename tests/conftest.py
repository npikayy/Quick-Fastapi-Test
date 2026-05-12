import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import MagicMock, AsyncMock
import sys
import os

# Add app to sys.path
sys.path.append(os.path.join(os.getcwd(), 'app'))

from main import app

@pytest.fixture(scope="session")
def event_loop():
    """
    Provides an event loop for pytest-asyncio.
    This fixture is automatically used by pytest-asyncio if it's available.
    """
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function") # Use function scope for client to ensure isolation
async def client():
    """
    Provides an async test client for FastAPI.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.fixture(autouse=True)
def mock_db_collections(monkeypatch):
    """
    Mock user_collection and book_collection to avoid connecting to real MongoDB
    """
    mock_user_col = AsyncMock()
    mock_book_col = AsyncMock()
    
    # Mock find_one for user registration check
    mock_user_col.find_one.return_value = None
    
    # Patch the collections in the database module
    monkeypatch.setattr("db.database.user_collection", mock_user_col)
    monkeypatch.setattr("db.database.book_collection", mock_book_col)
    
    # Also patch in the routers where they might be imported directly
    monkeypatch.setattr("routers.auth.services.user_collection", mock_user_col)
    monkeypatch.setattr("routers.books.books.book_collection", mock_book_col)
    
    return mock_user_col, mock_book_col

# The pytest.mark.asyncio on test functions is what tells pytest-asyncio to run them.
# The 'client' fixture is already an async context manager, and it's used by the test functions.
# The event_loop fixture ensures that an event loop is available.

import pytest
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_signup_success(client, mock_db_collections):
    mock_user_col, _ = mock_db_collections
    
    # Mock return values
    mock_user_col.find_one.return_value = None  # No existing user
    mock_user_col.insert_one.return_value = AsyncMock(inserted_id="mock_id")
    
    # After insertion, the code finds the user
    mock_user_col.find_one.side_effect = [None, {"email": "test@example.com", "username": "testuser"}]

    response = await client.post("/user/signup", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "password123"
    })
    
    assert response.status_code == 200
    assert response.json()["message"] == "Đăng ký thành công"
    assert response.json()["data"][0] == "test@example.com"

@pytest.mark.asyncio
async def test_signup_duplicate_email(client, mock_db_collections):
    mock_user_col, _ = mock_db_collections
    
    # Mock existing user
    mock_user_col.find_one.return_value = {"email": "test@example.com"}

    response = await client.post("/user/signup", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "password123"
    })
    
    assert response.status_code == 400
    assert "Email đã được đăng ký" in response.json()["detail"]

@pytest.mark.asyncio
async def test_login_success(client, mock_db_collections):
    mock_user_col, _ = mock_db_collections
    
    # We need to provide a hashed password that matches "password123"
    from routers.auth.services import get_password_hash
    hashed_password = get_password_hash("password123")
    
    mock_user_col.find_one.return_value = {
        "email": "test@example.com",
        "password": hashed_password,
        "username": "testuser"
    }

    response = await client.post("/user/login", json={
        "email": "test@example.com",
        "password": "password123"
    })
    
    assert response.status_code == 200
    assert "access_token" in response.json()["data"][0]
    assert response.json()["message"] == "Đăng nhập thành công"

@pytest.mark.asyncio
async def test_login_invalid_credentials(client, mock_db_collections):
    mock_user_col, _ = mock_db_collections
    
    mock_user_col.find_one.return_value = None # User not found

    response = await client.post("/user/login", json={
        "email": "wrong@example.com",
        "password": "wrongpassword"
    })
    
    assert response.status_code == 401
    assert "Email hoặc mật khẩu không chính xác" in response.json()["detail"]

@pytest.mark.asyncio
async def test_get_me_success(client, mock_db_collections):
    mock_user_col, _ = mock_db_collections
    
    # First, get a token
    from routers.auth.services import create_access_token
    token = create_access_token(data={"sub": "test@example.com"})
    
    mock_user_col.find_one.return_value = {
        "email": "test@example.com",
        "username": "testuser"
    }

    response = await client.get("/user/me", headers={"Authorization": f"Bearer {token}"})
    
    assert response.status_code == 200
    assert response.json()["data"][0]["username"] == "testuser"
    assert response.json()["data"][0]["email"] == "test@example.com"

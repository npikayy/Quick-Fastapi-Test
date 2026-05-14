import hashlib
import bcrypt
from jose import jwt
from datetime import datetime, timedelta
from typing import Optional
from core.settings import settings
from fastapi import HTTPException, status
from fastapi.encoders import jsonable_encoder
from .models import UserSchema, UserLoginSchema, ResponseModel
from .repository import UserRepository

def _pre_hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

def verify_password(plain_password: str, hashed_password: str):
    pre_hashed = _pre_hash_password(plain_password)
    return bcrypt.checkpw(pre_hashed.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str):
    pre_hashed = _pre_hash_password(password)
    pwd_bytes = pre_hashed.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode('utf-8')

async def register_user_logic(user: UserSchema, user_repository: UserRepository):
    existing_user = await user_repository.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email đã được đăng ký")
    
    user_dict = jsonable_encoder(user)
    user_dict["password"] = get_password_hash(user_dict["password"])
    
    new_user = await user_repository.insert_one(user_dict)
    return ResponseModel(new_user["email"], "Đăng ký thành công")

async def login_user_logic(user: UserLoginSchema, user_repository: UserRepository):
    user_data = await user_repository.find_one({"email": user.email})
    
    if user_data:
        if verify_password(user.password, user_data["password"]):
            token = create_access_token(data={"sub": user_data["email"]})
            return ResponseModel({"access_token": token, "token_type": "bearer"}, "Đăng nhập thành công")
        
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Email hoặc mật khẩu không chính xác",
    )

from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/user/login")

async def get_current_user(token: str, user_repository: UserRepository):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Không thể xác thực thông tin đăng nhập",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = await user_repository.find_one({"email": email})
    if user is None:
        raise credentials_exception
    return user

async def get_user_profile_logic(current_user: dict):
    profile_data = {
        "username": current_user.get("username"),
        "email": current_user.get("email"),
    }
    return ResponseModel(profile_data, "Lấy thông tin thành công")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

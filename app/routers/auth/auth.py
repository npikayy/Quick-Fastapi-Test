from fastapi import APIRouter, Body, HTTPException, status
from fastapi.encoders import jsonable_encoder

from db.database import user_collection
from routers.auth.models import UserSchema, UserLoginSchema, ResponseModel
from routers.auth.services import get_password_hash, verify_password, create_access_token

router = APIRouter()

@router.post("/signup", tags=["User"])
async def create_user(user: UserSchema = Body(...)):
    existing_user = await user_collection.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email đã được đăng ký")
    
    user_dict = jsonable_encoder(user)
    user_dict["password"] = get_password_hash(user_dict["password"])
    
    new_user = await user_collection.insert_one(user_dict)
    created_user = await user_collection.find_one({"_id": new_user.inserted_id})
    
    return ResponseModel(created_user["email"], "Đăng ký thành công")

@router.post("/login", tags=["User"])
async def user_login(user: UserLoginSchema = Body(...)):
    user_data = await user_collection.find_one({"email": user.email})
    
    if user_data:
        if verify_password(user.password, user_data["password"]):
            token = create_access_token(data={"sub": user_data["email"]})
            return ResponseModel({"access_token": token, "token_type": "bearer"}, "Đăng nhập thành công")
        
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Email hoặc mật khẩu không chính xác",
    )

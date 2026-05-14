from fastapi import APIRouter, Body, Depends
from .models import UserSchema, UserLoginSchema
from .service import register_user_logic, login_user_logic, get_current_user, get_user_profile_logic, oauth2_scheme
from .repository import UserRepository
from core.database import user_collection

router = APIRouter()

def get_user_repository():
    return UserRepository(user_collection)

@router.post("/signup", tags=["User"])
async def create_user(user: UserSchema = Body(...), user_repo: UserRepository = Depends(get_user_repository)):
    return await register_user_logic(user, user_repo)

@router.post("/login", tags=["User"])
async def user_login(user: UserLoginSchema = Body(...), user_repo: UserRepository = Depends(get_user_repository)):
    return await login_user_logic(user, user_repo)

@router.get("/me", tags=["User"])
async def read_users_me(token: str = Depends(oauth2_scheme), user_repo: UserRepository = Depends(get_user_repository)):
    current_user = await get_current_user(token, user_repo)
    return await get_user_profile_logic(current_user)

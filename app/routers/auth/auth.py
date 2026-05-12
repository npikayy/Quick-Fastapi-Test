from fastapi import APIRouter, Body, Depends
from routers.auth.models import UserSchema, UserLoginSchema
from routers.auth.services import register_user_logic, login_user_logic, get_current_user, get_user_profile_logic, oauth2_scheme

router = APIRouter()

@router.post("/signup", tags=["User"])
async def create_user(user: UserSchema = Body(...)):
    return await register_user_logic(user)

@router.post("/login", tags=["User"])
async def user_login(user: UserLoginSchema = Body(...)):
    return await login_user_logic(user)

@router.get("/me", tags=["User"])
async def read_users_me(token: str = Depends(oauth2_scheme)):
    current_user = await get_current_user(token)
    return await get_user_profile_logic(current_user)
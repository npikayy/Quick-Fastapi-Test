from pydantic import BaseModel, EmailStr, Field

class UserSchema(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserLoginSchema(BaseModel):
    email: EmailStr 
    password: str 


def ResponseModel(data, message):
    return {
        "data": [data],
        "code": 200,
        "message": message,
    }

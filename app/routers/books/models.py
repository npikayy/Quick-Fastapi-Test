from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum

class BookType(str, Enum):
    PHYSICAL = "physical"
    EBOOK = "ebook"
    AUDIOBOOK = "audiobook"

class BookSchema(BaseModel):
    title: str = Field(...)
    author: str = Field(...)
    description: Optional[str] = None
    published_year: int = Field(...)
    book_type: BookType = Field(...)
    image_url: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "description": "A Handbook of Agile Software Craftsmanship",
                "published_year": 2008,
                "book_type": "physical"
            }
        }

class UpdateBookModel(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    description: Optional[str] = None
    published_year: Optional[int] = None
    book_type: Optional[BookType] = None
    image_url: Optional[str] = None

    class Config:
        schema_extra = {
            "example": {
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "description": "A Handbook of Agile Software Craftsmanship",
                "published_year": 2008,
                "book_type": "ebook"
            }
        }

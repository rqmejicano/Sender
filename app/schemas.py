from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    name: str
    password: str


class PostOut(BaseModel):
    id: int
    title: str
    slug: str
    summary: Optional[str]
    distance_km: Optional[float]
    elevation_gain_m: Optional[float]
    difficulty: Optional[str]
    cover_image_url: Optional[str]
    published_at: datetime

    class Config:
        from_attributes = True
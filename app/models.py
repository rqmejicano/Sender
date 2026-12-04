from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime,
    ForeignKey, Float, UniqueConstraint,
)
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    posts = relationship("Post", back_populates="author")


class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    slug = Column(String, unique=True, index=True)
    summary = Column(String)
    content = Column(Text)
    distance_km = Column(Float)
    elevation_gain_m = Column(Float)
    difficulty = Column(String)
    geojson = Column(Text)
    elevation_profile = Column(Text)
    gpx_raw = Column(Text)
    offline_html = Column(Text)
    cover_image_url = Column(String)
    author_id = Column(Integer, ForeignKey("users.id"))
    published_at = Column(DateTime, default=datetime.utcnow)
    author = relationship("User", back_populates="posts")


class Subscriber(Base):
    __tablename__ = "subscribers"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Purchase(Base):
    __tablename__ = "purchases"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True, nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    stripe_session_id = Column(String, unique=True, index=True)
    amount_cents = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    post = relationship("Post")

    __table_args__ = (
        UniqueConstraint("email", "post_id", name="uq_purchase_email_post"),
    )
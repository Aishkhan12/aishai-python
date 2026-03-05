"""API route modules."""

from fastapi import APIRouter

from app.api.routes import ask, feedback, train, users

api_router = APIRouter()

api_router.include_router(ask.router, prefix="", tags=["ask"])
api_router.include_router(feedback.router, prefix="", tags=["feedback"])
api_router.include_router(train.router, prefix="", tags=["train"])
api_router.include_router(users.router, prefix="", tags=["users"])

from fastapi import APIRouter

from app.api import accounts, categories, conversations, favorites, listings, locations

api_router = APIRouter()
api_router.include_router(accounts.router)
api_router.include_router(categories.router)
api_router.include_router(locations.router)
api_router.include_router(listings.router)
api_router.include_router(conversations.router)
api_router.include_router(favorites.router)

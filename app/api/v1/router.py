"""Aggregate API v1 routes."""

from fastapi import APIRouter

from app.api.v1 import alert_rules, auth, locations, notifications, users, weather

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(locations.router)
api_router.include_router(weather.router)
api_router.include_router(alert_rules.router)
api_router.include_router(notifications.router)

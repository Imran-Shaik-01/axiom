from fastapi import APIRouter, Depends

from app.api.deps import get_claims
from app.api.routes import alerts, auth, echo, health, models, overview, providers, usage, users

api_router = APIRouter()

# Public
api_router.include_router(health.router)
api_router.include_router(echo.router)

# Handle their own authentication
api_router.include_router(auth.router)
api_router.include_router(users.router)

# Require a valid Firebase token
protected = [Depends(get_claims)]
api_router.include_router(overview.router, dependencies=protected)
api_router.include_router(providers.router, dependencies=protected)
api_router.include_router(models.router, dependencies=protected)
api_router.include_router(usage.router, dependencies=protected)
api_router.include_router(alerts.router, dependencies=protected)

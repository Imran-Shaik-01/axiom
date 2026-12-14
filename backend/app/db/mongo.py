import logging

import certifi
from fastapi import FastAPI, Request
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.db import api_keys as api_keys_repo
from app.db import model_settings as settings_repo
from app.db import models as models_repo
from app.db import providers as providers_repo
from app.db import users as users_repo

# Uses uvicorn's logger so messages show up in the server terminal.
logger = logging.getLogger("uvicorn.error")


async def connect(app: FastAPI) -> None:
    """Create the MongoDB client at startup. Never crashes the app."""
    settings = get_settings()
    app.state.mongo = None
    app.state.db = None

    uri = settings.mongodb_uri.get_secret_value()
    if not uri:
        logger.warning("MONGODB_URI is not set. Starting without a database.")
        return

    try:
        # tlsCAFile=certifi fixes CERTIFICATE_VERIFY_FAILED with python.org Python on macOS.
        # tz_aware=True returns timezone-aware (UTC) datetimes instead of naive ones.
        client = AsyncMongoClient(
            uri,
            serverSelectionTimeoutMS=4000,
            tlsCAFile=certifi.where(),
            tz_aware=True,
        )
    except Exception as exc:
        # e.g. a malformed MONGODB_URI. Log only the error type, never the value.
        logger.error("MONGODB_URI is invalid (%s). Starting without a database.", type(exc).__name__)
        return

    db = client[settings.mongodb_db]
    app.state.mongo = client
    app.state.db = db

    try:
        await client.admin.command("ping")
        logger.info("Connected to MongoDB (database: %s)", settings.mongodb_db)
    except Exception as exc:
        # Log only the error type. Messages can contain host details.
        logger.warning("MongoDB is not reachable at startup (%s).", type(exc).__name__)
        return

    try:
        await users_repo.ensure_indexes(db)
        await providers_repo.ensure_indexes(db)
        await api_keys_repo.ensure_indexes(db)
        await models_repo.ensure_indexes(db)
        await settings_repo.ensure_indexes(db)
        await providers_repo.seed(db)
        logger.info("Database collections ready")
    except Exception as exc:
        logger.warning("Could not prepare database collections (%s).", type(exc).__name__)


async def disconnect(app: FastAPI) -> None:
    client = getattr(app.state, "mongo", None)
    if client is not None:
        await client.close()
        logger.info("MongoDB connection closed")


async def check_connection(app: FastAPI) -> str:
    """Returns 'connected', 'unreachable' or 'not_configured'."""
    client = getattr(app.state, "mongo", None)
    if client is None:
        return "not_configured"
    try:
        await client.admin.command("ping")
        return "connected"
    except Exception:
        return "unreachable"


def get_db(request: Request) -> AsyncDatabase:
    """FastAPI dependency: `db: AsyncDatabase = Depends(get_db)`."""
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise AppError(
            "The database is not available right now.",
            status_code=503,
            code="database_unavailable",
        )
    return db

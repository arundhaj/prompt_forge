import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

from api.db import MissingDatabaseUrlError, dispose_engine
from api.controllers import (
    hello_controller,
    options_controller,
    prompts_controller,
    refine_prompt_controller,
)

logger = logging.getLogger(__name__)

# Puts api/.env into the environment; variables already set take precedence.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await dispose_engine()


def _unavailable(detail: str) -> JSONResponse:
    return JSONResponse({"detail": detail}, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)


async def missing_database_url_handler(_: Request, __: MissingDatabaseUrlError) -> JSONResponse:
    return _unavailable("Database is not configured")


async def database_error_handler(_: Request, exc: DBAPIError) -> JSONResponse:
    # Log only the exception type: its text can contain connection details.
    logger.error("Database error: %s", type(exc).__name__)
    return _unavailable("Database is unavailable")


def create_app() -> FastAPI:
    app = FastAPI(title="api", lifespan=lifespan)
    app.add_exception_handler(MissingDatabaseUrlError, missing_database_url_handler)
    app.add_exception_handler(DBAPIError, database_error_handler)
    app.include_router(hello_controller.router)
    app.include_router(options_controller.router)
    app.include_router(prompts_controller.router)
    app.include_router(refine_prompt_controller.router)
    return app


app = create_app()

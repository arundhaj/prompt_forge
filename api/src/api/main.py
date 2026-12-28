from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

from api.controllers import hello_controller, refine_prompt_controller

# Puts api/.env into the environment; variables already set take precedence.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def create_app() -> FastAPI:
    app = FastAPI(title="api")
    app.include_router(hello_controller.router)
    app.include_router(refine_prompt_controller.router)
    return app


app = create_app()

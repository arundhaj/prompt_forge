from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from api.services.hello_service import HelloService

router = APIRouter(tags=["hello"])


class HelloResponse(BaseModel):
    message: str


def get_hello_service() -> HelloService:
    return HelloService()


@router.get("/hello", summary="Get a static greeting")
async def get_hello(
    service: Annotated[HelloService, Depends(get_hello_service)],
) -> HelloResponse:
    return HelloResponse(message=service.get_greeting())

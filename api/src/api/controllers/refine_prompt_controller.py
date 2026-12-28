import os
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, StringConstraints

from api.llm.prompt_refiner import (
    DEFAULT_MODEL,
    MissingApiKeyError,
    PromptRefinementError,
    PromptRefiner,
)
from api.services.refine_prompt_service import RefinePromptService

MAX_TEXT_LENGTH = 10_000

router = APIRouter(tags=["prompts"])


class RefinePromptRequest(BaseModel):
    text: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=MAX_TEXT_LENGTH
        ),
    ]


class RefinePromptResponse(BaseModel):
    refined_prompt: str


class ErrorResponse(BaseModel):
    detail: str


@lru_cache
def get_prompt_refiner() -> PromptRefiner:
    return PromptRefiner(os.getenv("GEMINI_MODEL") or DEFAULT_MODEL)


def get_refine_prompt_service(
    refiner: Annotated[PromptRefiner, Depends(get_prompt_refiner)],
) -> RefinePromptService:
    return RefinePromptService(refiner)


@router.post(
    "/refine_prompt",
    summary="Refine a prompt with Gemini",
    responses={
        502: {"model": ErrorResponse, "description": "The model call failed"},
        503: {"model": ErrorResponse, "description": "API key not configured"},
    },
)
async def refine_prompt(
    request: RefinePromptRequest,
    service: Annotated[RefinePromptService, Depends(get_refine_prompt_service)],
) -> RefinePromptResponse:
    try:
        refined = await service.refine(request.text)
    except MissingApiKeyError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Prompt refinement is unavailable: GOOGLE_API_KEY is not set.",
        ) from None
    except PromptRefinementError:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "Prompt refinement failed while calling the model.",
        ) from None
    return RefinePromptResponse(refined_prompt=refined)

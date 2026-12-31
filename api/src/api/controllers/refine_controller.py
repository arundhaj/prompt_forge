import os
import uuid
from functools import lru_cache
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from api import limits
from api.controllers.prompts_controller import ErrorResponse, VersionOut, _unprocessable
from api.db import get_session
from api.llm.prompt_refiner import (
    DEFAULT_MODEL,
    MissingApiKeyError,
    PromptRefinementError,
    PromptRefiner,
)
from api.services.prompts_service import InvalidPromptInputError, PromptNotFoundError, RefineInProgressError
from api.services.refine_service import (
    RefineService,
    SqlRefineStore,
    VersionConflictError,
)

router = APIRouter(tags=["prompts"])


class RefineRequest(BaseModel):
    instruction: str = Field(
        max_length=limits.MAX_INSTRUCTION_CHARS,
        description="First refine: what the prompt should do. Later refines: how to change the current prompt.",
    )
    task_type: str | None = Field(
        default=None,
        description="Task type code for this refine; omitted or null uses the latest version's, else the default.",
    )
    target_model: str | None = Field(
        default=None,
        description="Target model code for this refine; omitted or null uses the latest version's, else the default.",
    )
    current_prompt: str | None = Field(
        default=None,
        max_length=limits.MAX_CONTENT_CHARS,
        description="The prompt text to revise instead of the latest stored version. Ignored on the first refine.",
    )
    base_version: int | None = Field(
        default=None, ge=0, description="Latest version the client has seen; 409 if it is no longer the latest"
    )

    @field_validator("instruction", "current_prompt")
    @classmethod
    def _strip(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("instruction")
    @classmethod
    def _not_empty(cls, value: str) -> str:
        if not value:
            raise ValueError("instruction must not be empty")
        return value


@lru_cache
def get_prompt_refiner() -> PromptRefiner:
    return PromptRefiner(os.getenv("GEMINI_MODEL") or DEFAULT_MODEL)


def get_refine_service(
    session: Annotated[AsyncSession, Depends(get_session)],
    refiner: Annotated[PromptRefiner, Depends(get_prompt_refiner)],
) -> RefineService:
    return RefineService(SqlRefineStore(session), refiner)


@router.post(
    "/prompts/{prompt_id}/refine",
    response_model=VersionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Refine a prompt with Gemini and append a version",
    responses={
        404: {"model": ErrorResponse, "description": "Prompt not found or deleted"},
        409: {"model": ErrorResponse, "description": "A refinement is running, or base_version is not the latest"},
        422: {"description": "Empty instruction, or an unknown/inactive task_type or target_model, or no default"},
        502: {"model": ErrorResponse, "description": "The model call failed"},
        503: {"model": ErrorResponse, "description": "API key not configured, or database unavailable"},
    },
)
async def refine_prompt(
    prompt_id: uuid.UUID,
    body: RefineRequest,
    response: Response,
    service: Annotated[RefineService, Depends(get_refine_service)],
) -> Any:
    try:
        version = await service.refine(
            prompt_id,
            body.instruction,
            body.base_version,
            body.current_prompt,
            task_type=body.task_type,
            target_model=body.target_model,
        )
    except PromptNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Prompt not found") from None
    except InvalidPromptInputError as exc:
        raise _unprocessable(exc.errors) from None
    except RefineInProgressError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A refinement is in progress for this prompt"
        ) from None
    except VersionConflictError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "base_version is not the latest version of this prompt"
        ) from None
    except MissingApiKeyError:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Prompt refinement is unavailable: GOOGLE_API_KEY is not set.",
        ) from None
    except PromptRefinementError:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, "Prompt refinement failed while calling the model."
        ) from None
    response.headers["Location"] = f"/prompts/{prompt_id}/versions/{version.n}"
    return version

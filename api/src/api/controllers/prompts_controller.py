import uuid
from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.ext.asyncio import AsyncSession

from api import limits
from api.db import get_session
from api.services.prompts_service import (
    DraftFixedError,
    InvalidCursorError,
    InvalidPromptInputError,
    PromptNotFoundError,
    PromptsService,
    RefineInProgressError,
    decode_cursor,
)

router = APIRouter(tags=["prompts"])


class ErrorResponse(BaseModel):
    detail: str


class OptionRef(BaseModel):
    code: str
    label: str


class ContextFileOut(BaseModel):
    id: uuid.UUID
    name: str
    size: int
    type: str
    created_at: datetime


class VersionOut(BaseModel):
    n: int
    source: str
    summary: str
    task_type: OptionRef
    target_model: OptionRef
    strategies: list[OptionRef]
    restored_from: int | None
    char_count: int
    created_at: datetime
    content: str


class PromptOut(BaseModel):
    id: uuid.UUID
    title: str
    task_type: OptionRef
    target_model: OptionRef
    strategies: list[OptionRef]
    draft: str
    files: list[ContextFileOut]
    latest_version: VersionOut | None
    version_count: int
    created_at: datetime
    updated_at: datetime


class PromptSummaryOut(BaseModel):
    id: uuid.UUID
    title: str
    task_type: OptionRef
    target_model: OptionRef
    version_count: int
    snippet: str
    updated_at: datetime


class PromptListOut(BaseModel):
    items: list[PromptSummaryOut]
    total: int
    next_cursor: str | None


def _clean_title(value: str | None) -> str | None:
    if value is None:
        return None
    title = value.strip() or limits.DEFAULT_TITLE
    if len(title) > limits.MAX_TITLE_CHARS:
        raise ValueError(f"Title must be at most {limits.MAX_TITLE_CHARS} characters")
    return title


def _unique(value: list[str] | None) -> list[str] | None:
    if value is not None and len(set(value)) != len(value):
        raise ValueError("Strategies must not contain duplicates")
    return value


class PromptCreate(BaseModel):
    """Every field is optional; null or missing means "use the default"."""

    title: str | None = None
    task_type: str | None = None
    target_model: str | None = None
    strategies: list[str] | None = None
    draft: str | None = Field(default=None, max_length=limits.MAX_DRAFT_CHARS)

    _title = field_validator("title")(_clean_title)
    _strategies = field_validator("strategies")(_unique)


class PromptUpdate(PromptCreate):
    """Partial update: omitted fields stay unchanged; an explicit null is rejected."""

    @model_validator(mode="after")
    def _no_nulls(self) -> "PromptUpdate":
        for name in self.model_fields_set:
            if getattr(self, name) is None:
                raise ValueError(f"{name} must not be null")
        return self


def get_prompts_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> PromptsService:
    return PromptsService(session)


Service = Annotated[PromptsService, Depends(get_prompts_service)]


def _unprocessable(errors: list[tuple[str, str]], location: str = "body") -> HTTPException:
    """422 in FastAPI's own validation-error shape."""
    return HTTPException(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        [{"loc": [location, name], "msg": msg, "type": "value_error"} for name, msg in errors],
    )


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Prompt not found")


_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorResponse, "description": "Prompt not found or deleted"},
    503: {"model": ErrorResponse, "description": "Database unavailable"},
}


@router.get("/prompts", response_model=PromptListOut, summary="List prompts (Library)")
async def list_prompts(
    service: Service,
    q: Annotated[str | None, Query(max_length=200, description="Case-insensitive substring search")] = None,
    task_type: Annotated[str | None, Query(description="Task type code; omit for all")] = None,
    sort: Literal["-updated_at"] = "-updated_at",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[str | None, Query(description="Opaque; the previous page's next_cursor")] = None,
) -> Any:
    decoded = None
    if cursor:
        try:
            decoded = decode_cursor(cursor)
        except InvalidCursorError:
            raise _unprocessable([("cursor", "Invalid cursor")], "query") from None
    return await service.list_prompts(q=q, task_type=task_type, limit=limit, cursor=decoded)


@router.post(
    "/prompts",
    response_model=PromptOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a prompt",
    responses={503: _ERRORS[503]},
)
async def create_prompt(body: PromptCreate, response: Response, service: Service) -> Any:
    try:
        prompt = await service.create_prompt(**body.model_dump())
    except InvalidPromptInputError as exc:
        raise _unprocessable(exc.errors) from None
    response.headers["Location"] = f"/prompts/{prompt.id}"
    return prompt


@router.get(
    "/prompts/{prompt_id}", response_model=PromptOut, summary="Get a prompt", responses=_ERRORS
)
async def get_prompt(prompt_id: uuid.UUID, service: Service) -> Any:
    try:
        return await service.get_prompt(prompt_id)
    except PromptNotFoundError:
        raise _not_found() from None


@router.patch(
    "/prompts/{prompt_id}",
    response_model=PromptOut,
    summary="Partially update a prompt",
    responses={**_ERRORS, 409: {"model": ErrorResponse, "description": "Draft is fixed, or a refine is running"}},
)
async def update_prompt(prompt_id: uuid.UUID, body: PromptUpdate, service: Service) -> Any:
    try:
        return await service.update_prompt(prompt_id, body.model_dump(exclude_unset=True))
    except PromptNotFoundError:
        raise _not_found() from None
    except DraftFixedError:
        raise HTTPException(status.HTTP_409_CONFLICT, "The draft is fixed after the first version") from None
    except RefineInProgressError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A refinement is in progress for this prompt"
        ) from None
    except InvalidPromptInputError as exc:
        raise _unprocessable(exc.errors) from None


@router.delete(
    "/prompts/{prompt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Soft-delete a prompt",
    responses={
        404: {"model": ErrorResponse, "description": "Prompt not found or already deleted"},
        409: {"model": ErrorResponse, "description": "A refinement is in progress"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
    },
)
async def delete_prompt(prompt_id: uuid.UUID, service: Service) -> Response:
    try:
        await service.delete_prompt(prompt_id)
    except PromptNotFoundError:
        raise _not_found() from None
    except RefineInProgressError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "A refinement is in progress for this prompt"
        ) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)

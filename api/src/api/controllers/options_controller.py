from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from api import limits
from api.db import get_session
from api.services.options_service import Options, OptionsService

router = APIRouter(tags=["options"])


class OptionItem(BaseModel):
    code: str
    label: str


class TargetModelItem(OptionItem):
    provider: str


class Defaults(BaseModel):
    task_type: str | None
    target_model: str | None
    strategies: list[str]


class Limits(BaseModel):
    max_draft_chars: int = limits.MAX_DRAFT_CHARS
    max_instruction_chars: int = limits.MAX_INSTRUCTION_CHARS
    max_title_chars: int = limits.MAX_TITLE_CHARS
    max_note_chars: int = limits.MAX_NOTE_CHARS
    max_content_chars: int = limits.MAX_CONTENT_CHARS
    max_files: int = limits.MAX_FILES
    max_file_bytes: int = limits.MAX_FILE_BYTES
    file_extensions: list[str] = list(limits.FILE_EXTENSIONS)


class OptionsResponse(BaseModel):
    task_types: list[OptionItem]
    target_models: list[TargetModelItem]
    strategies: list[OptionItem]
    defaults: Defaults
    limits: Limits


class ErrorResponse(BaseModel):
    detail: str


def get_options_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> OptionsService:
    return OptionsService(session)


def _build_response(options: Options) -> OptionsResponse:
    def first_default(items):
        return next((o.code for o in items if o.is_default), None)

    return OptionsResponse(
        task_types=[OptionItem(code=o.code, label=o.label) for o in options.task_types],
        target_models=[
            TargetModelItem(code=o.code, label=o.label, provider=o.provider or "")
            for o in options.target_models
        ],
        strategies=[OptionItem(code=o.code, label=o.label) for o in options.strategies],
        defaults=Defaults(
            task_type=first_default(options.task_types),
            target_model=first_default(options.target_models),
            strategies=[o.code for o in options.strategies if o.is_default],
        ),
        limits=Limits(),
    )


@router.get(
    "/options",
    summary="Option lists, defaults and input limits",
    responses={503: {"model": ErrorResponse, "description": "Database unavailable"}},
)
async def get_options(
    service: Annotated[OptionsService, Depends(get_options_service)],
) -> OptionsResponse:
    options = await service.get_options()
    return _build_response(options)

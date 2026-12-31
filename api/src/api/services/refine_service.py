"""Refine a stored prompt: take a lease, call the model, append a version.

No database transaction or row lock is held across the model call. The lease
(`prompts.refine_started_at` + `refine_token`) is taken in one short transaction and
the version is written, and the lease cleared, in another. A failed call releases it.
"""

import uuid
from dataclasses import dataclass, replace
from typing import Literal, Protocol

from sqlalchemy import func, insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from api import limits
from api.llm.prompt_refiner import PromptRefinementError, PromptRefiner
from api.models import ContextFile, Prompt, PromptStrategy, PromptVersion
from api.models.prompt import not_deleted
from api.services.prompts_service import (
    PromptNotFoundError,
    RefineInProgressError,
    VersionData,
    PromptsService,
    build_search_text,
)

Mode = Literal["draft", "instruction"]
INSTRUCTION_SUMMARY_CHARS = 110


class VersionConflictError(Exception):
    """base_version is not the prompt's latest version."""


class EmptyDraftError(Exception):
    """mode=draft but the stored draft is blank."""


class NothingToRefineError(Exception):
    """mode=instruction but the prompt has no version yet."""


@dataclass(frozen=True)
class RefineJob:
    """Everything the model call and the final write need, snapshotted when the lease is taken."""

    prompt_id: uuid.UUID
    token: uuid.UUID
    source: str
    summary: str
    instruction: str | None
    draft: str
    current_content: str | None
    task_type: str
    target_model: str
    strategies: list[str]
    task_label: str
    model_label: str
    strategy_labels: list[str]
    context_files: list[tuple[str, str]]


class RefineStore(Protocol):
    async def begin(
        self, prompt_id: uuid.UUID, mode: Mode, instruction: str | None, base_version: int | None
    ) -> RefineJob: ...

    async def complete(self, job: RefineJob, content: str, refined_with: str) -> VersionData: ...

    async def release(self, job: RefineJob) -> None: ...


class RefineService:
    def __init__(self, store: RefineStore, refiner: PromptRefiner) -> None:
        self._store = store
        self._refiner = refiner

    async def refine(
        self,
        prompt_id: uuid.UUID,
        mode: Mode,
        instruction: str | None,
        base_version: int | None,
        current_prompt: str | None = None,
    ) -> VersionData:
        job = await self._store.begin(prompt_id, mode, instruction, base_version)
        if mode == "instruction" and current_prompt:
            # The client's text replaces the latest stored version as the thing to revise.
            job = replace(job, current_content=current_prompt)
        try:
            content = await self._refiner.refine(
                draft=job.draft,
                task_type=job.task_label,
                target_model=job.model_label,
                strategies=job.strategy_labels,
                context_files=job.context_files,
                current_content=job.current_content,
                instruction=job.instruction,
            )
            if len(content) > limits.MAX_CONTENT_CHARS:
                raise PromptRefinementError("Refined prompt is too long")
            return await self._store.complete(job, content, self._refiner.model_name)
        except BaseException:
            # Also on cancellation (client disconnect): never leave the lease behind.
            await self._store.release(job)
            raise


class SqlRefineStore:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def begin(
        self, prompt_id: uuid.UUID, mode: Mode, instruction: str | None, base_version: int | None
    ) -> RefineJob:
        try:
            job = await self._begin(prompt_id, mode, instruction, base_version)
        except BaseException:
            await self._session.rollback()
            raise
        await self._session.commit()
        return job

    async def _begin(
        self, prompt_id: uuid.UUID, mode: Mode, instruction: str | None, base_version: int | None
    ) -> RefineJob:
        row = (
            await self._session.execute(
                select(
                    Prompt.task_type,
                    Prompt.target_model,
                    Prompt.draft,
                    Prompt.version_count,
                    Prompt.refine_started_at,
                    func.now().label("now"),
                )
                .where(Prompt.id == prompt_id, not_deleted())
                .with_for_update()
            )
        ).one_or_none()
        if row is None:
            raise PromptNotFoundError(str(prompt_id))
        if row.refine_started_at is not None and row.refine_started_at > row.now - limits.REFINE_LEASE_TIMEOUT:
            raise RefineInProgressError(str(prompt_id))
        if base_version is not None and base_version != row.version_count:
            raise VersionConflictError(str(prompt_id))

        current_content: str | None = None
        if mode == "draft":
            if not row.draft.strip():
                raise EmptyDraftError(str(prompt_id))
            source = "refined" if row.version_count == 0 else "rerefined"
            instruction = None
        else:
            if row.version_count == 0:
                raise NothingToRefineError(str(prompt_id))
            current_content = await self._session.scalar(
                select(PromptVersion.content).where(
                    PromptVersion.prompt_id == prompt_id, PromptVersion.n == row.version_count
                )
            )
            source = "rerefined"

        maps = await PromptsService(self._session).option_maps()
        strategy_codes = list(
            await self._session.scalars(select(PromptStrategy.strategy).where(PromptStrategy.prompt_id == prompt_id))
        )
        strategies = [r.code for r in maps.strategy_refs(strategy_codes)]
        task_label = maps.task_types[row.task_type].label
        model_label = maps.target_models[row.target_model].label
        if mode == "draft":
            summary = (
                f"Refined for {model_label} ({task_label})"
                if source == "refined"
                else "Re-refined from original draft"
            )
        else:
            summary = f"Instruction: {(instruction or '')[:INSTRUCTION_SUMMARY_CHARS]}"

        files = await self._session.execute(
            select(ContextFile.name, ContextFile.extracted_text)
            .where(ContextFile.prompt_id == prompt_id, ContextFile.extraction_status == "ready")
            .order_by(ContextFile.created_at, ContextFile.name, ContextFile.id)
        )
        context_files = [(f.name, f.extracted_text) for f in files if f.extracted_text]

        token = uuid.uuid4()
        await self._session.execute(
            update(Prompt).where(Prompt.id == prompt_id).values(refine_started_at=func.now(), refine_token=token)
        )
        return RefineJob(
            prompt_id=prompt_id,
            token=token,
            source=source,
            summary=summary,
            instruction=instruction,
            draft=row.draft,
            current_content=current_content,
            task_type=row.task_type,
            target_model=row.target_model,
            strategies=strategies,
            task_label=task_label,
            model_label=model_label,
            strategy_labels=[maps.strategies[c].label for c in strategies],
            context_files=context_files,
        )

    async def complete(self, job: RefineJob, content: str, refined_with: str) -> VersionData:
        try:
            version = await self._complete(job, content, refined_with)
        except BaseException:
            await self._session.rollback()
            raise
        await self._session.commit()
        return version

    async def _complete(self, job: RefineJob, content: str, refined_with: str) -> VersionData:
        # Only the lease holder may write; a deleted prompt or a taken-over lease means it is not us.
        row = (
            await self._session.execute(
                select(Prompt.title, Prompt.task_type, Prompt.target_model, Prompt.draft, Prompt.version_count)
                .where(Prompt.id == job.prompt_id, Prompt.refine_token == job.token)
                .with_for_update()
            )
        ).one_or_none()
        if row is None:
            raise RefineInProgressError(str(job.prompt_id))

        n = row.version_count + 1
        created_at = await self._session.scalar(
            insert(PromptVersion)
            .values(
                prompt_id=job.prompt_id,
                n=n,
                source=job.source,
                summary=job.summary,
                content=content,
                task_type=job.task_type,
                target_model=job.target_model,
                strategies=job.strategies,
                instruction=job.instruction,
                refined_with=refined_with,
            )
            .returning(PromptVersion.created_at)
        )
        maps = await PromptsService(self._session).option_maps()
        await self._session.execute(
            update(Prompt)
            .where(Prompt.id == job.prompt_id)
            .values(
                version_count=n,
                search_text=build_search_text(
                    row.title,
                    maps.task_types[row.task_type].label,
                    maps.target_models[row.target_model].label,
                    row.draft,
                    content,
                ),
                updated_at=func.now(),
                refine_started_at=None,
                refine_token=None,
            )
        )
        return VersionData(
            n=n,
            source=job.source,
            summary=job.summary,
            task_type=maps.ref("task_types", job.task_type),
            target_model=maps.ref("target_models", job.target_model),
            strategies=maps.strategy_refs(job.strategies),
            restored_from=None,
            char_count=len(content),
            created_at=created_at,
            content=content,
        )

    async def release(self, job: RefineJob) -> None:
        await self._session.rollback()
        await self._session.execute(
            update(Prompt)
            .where(Prompt.id == job.prompt_id, Prompt.refine_token == job.token)
            .values(refine_started_at=None, refine_token=None)
        )
        await self._session.commit()

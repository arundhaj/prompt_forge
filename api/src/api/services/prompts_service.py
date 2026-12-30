import base64
import binascii
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from sqlalchemy import delete, func, insert, or_, select, tuple_, update
from sqlalchemy.ext.asyncio import AsyncSession

from api import limits
from api.models import (
    ContextFile,
    Prompt,
    PromptStrategy,
    PromptVersion,
    Strategy,
    TargetModel,
    TaskType,
)
from api.models.prompt import not_deleted

SNIPPET_CHARS = 200


class PromptNotFoundError(Exception):
    """The prompt does not exist or is soft-deleted."""


class RefineInProgressError(Exception):
    """A refine lease is active for the prompt."""


class DraftFixedError(Exception):
    """The draft can no longer change because the prompt has a version."""


class InvalidCursorError(ValueError):
    """The pagination cursor is malformed."""


class InvalidPromptInputError(Exception):
    """Codes that do not exist or are inactive. `errors` is a list of (field, message)."""

    def __init__(self, errors: list[tuple[str, str]]) -> None:
        super().__init__(errors)
        self.errors = errors


@dataclass(frozen=True)
class OptionRef:
    code: str
    label: str


@dataclass(frozen=True)
class FileInfo:
    id: uuid.UUID
    name: str
    size: int
    type: str
    created_at: datetime


@dataclass(frozen=True)
class VersionData:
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


@dataclass(frozen=True)
class PromptDetail:
    id: uuid.UUID
    title: str
    task_type: OptionRef
    target_model: OptionRef
    strategies: list[OptionRef]
    draft: str
    files: list[FileInfo]
    latest_version: VersionData | None
    version_count: int
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class PromptSummaryData:
    id: uuid.UUID
    title: str
    task_type: OptionRef
    target_model: OptionRef
    version_count: int
    snippet: str
    updated_at: datetime


@dataclass(frozen=True)
class PromptPage:
    items: list[PromptSummaryData]
    total: int
    next_cursor: str | None


@dataclass(frozen=True)
class _Option:
    label: str
    sort_order: int
    is_active: bool
    is_default: bool


@dataclass
class _OptionMaps:
    task_types: dict[str, _Option] = field(default_factory=dict)
    target_models: dict[str, _Option] = field(default_factory=dict)
    strategies: dict[str, _Option] = field(default_factory=dict)

    def ref(self, kind: str, code: str) -> OptionRef:
        return OptionRef(code, getattr(self, kind)[code].label)

    def strategy_refs(self, codes: list[str]) -> list[OptionRef]:
        known = [c for c in codes if c in self.strategies]
        known.sort(key=lambda c: (self.strategies[c].sort_order, c))
        return [OptionRef(c, self.strategies[c].label) for c in known]

    def default(self, kind: str) -> str | None:
        return next((c for c, o in getattr(self, kind).items() if o.is_default and o.is_active), None)


# --- pure helpers -------------------------------------------------------------------------


def encode_cursor(updated_at: datetime, prompt_id: uuid.UUID) -> str:
    raw = f"{updated_at.isoformat()}|{prompt_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        at, pid = raw.split("|")
        parsed = datetime.fromisoformat(at)
        if parsed.tzinfo is None:
            raise ValueError("naive timestamp")
        return parsed, uuid.UUID(pid)
    except (ValueError, binascii.Error, UnicodeDecodeError) as exc:
        raise InvalidCursorError("Invalid cursor") from exc


def escape_like(term: str) -> str:
    """Escape LIKE/ILIKE wildcards; pair with escape="\\"."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def build_search_text(title: str, task_label: str, model_label: str, draft: str, latest_content: str | None) -> str:
    """The single definition of prompts.search_text: lower-cased, trigram-indexed in the database."""
    parts = [title, task_label, model_label, draft, latest_content or ""]
    return "\n".join(parts).lower()


# --- service ------------------------------------------------------------------------------


class PromptsService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # Reads

    async def list_prompts(
        self, *, q: str | None, task_type: str | None, limit: int, cursor: tuple[datetime, uuid.UUID] | None
    ) -> PromptPage:
        conditions = [not_deleted()]
        if task_type:
            conditions.append(Prompt.task_type == task_type)
        if q and q.strip():
            conditions.append(Prompt.search_text.ilike(f"%{escape_like(q.strip())}%", escape="\\"))

        total = await self._session.scalar(select(func.count()).select_from(Prompt).where(*conditions)) or 0

        page_conditions = list(conditions)
        if cursor is not None:
            page_conditions.append(tuple_(Prompt.updated_at, Prompt.id) < tuple_(cursor[0], cursor[1]))
        snippet = func.substr(func.coalesce(PromptVersion.content, Prompt.draft), 1, SNIPPET_CHARS)
        stmt = (
            select(
                Prompt.id,
                Prompt.title,
                Prompt.task_type,
                TaskType.label.label("task_label"),
                Prompt.target_model,
                TargetModel.label.label("model_label"),
                Prompt.version_count,
                Prompt.updated_at,
                snippet.label("snippet"),
            )
            .join(TaskType, TaskType.code == Prompt.task_type)
            .join(TargetModel, TargetModel.code == Prompt.target_model)
            .outerjoin(
                PromptVersion,
                (PromptVersion.prompt_id == Prompt.id) & (PromptVersion.n == Prompt.version_count),
            )
            .where(*page_conditions)
            .order_by(Prompt.updated_at.desc(), Prompt.id.desc())
            .limit(limit + 1)
        )
        rows = (await self._session.execute(stmt)).all()
        page = rows[:limit]
        items = [
            PromptSummaryData(
                id=r.id,
                title=r.title,
                task_type=OptionRef(r.task_type, r.task_label),
                target_model=OptionRef(r.target_model, r.model_label),
                version_count=r.version_count,
                snippet=r.snippet,
                updated_at=r.updated_at,
            )
            for r in page
        ]
        next_cursor = encode_cursor(page[-1].updated_at, page[-1].id) if len(rows) > limit else None
        return PromptPage(items=items, total=total, next_cursor=next_cursor)

    async def get_prompt(self, prompt_id: uuid.UUID) -> PromptDetail:
        detail = await self._detail(prompt_id)
        if detail is None:
            raise PromptNotFoundError(str(prompt_id))
        return detail

    # Writes

    async def create_prompt(
        self,
        *,
        title: str | None,
        task_type: str | None,
        target_model: str | None,
        strategies: list[str] | None,
        draft: str | None,
    ) -> PromptDetail:
        maps = await self._option_maps()
        errors: list[tuple[str, str]] = []
        if task_type is None:
            task_type = maps.default("task_types")
            if task_type is None:
                errors.append(("task_type", "No default task type is configured"))
        if target_model is None:
            target_model = maps.default("target_models")
            if target_model is None:
                errors.append(("target_model", "No default target model is configured"))
        if strategies is None:
            strategies = [c for c, o in maps.strategies.items() if o.is_default and o.is_active]
        errors += self._validate_codes(maps, task_type, target_model, strategies)
        if errors:
            raise InvalidPromptInputError(errors)
        assert task_type is not None and target_model is not None

        title = title or limits.DEFAULT_TITLE
        draft = draft or ""
        search_text = build_search_text(
            title, maps.task_types[task_type].label, maps.target_models[target_model].label, draft, None
        )
        new_id = await self._session.scalar(
            insert(Prompt)
            .values(
                title=title, task_type=task_type, target_model=target_model, draft=draft, search_text=search_text
            )
            .returning(Prompt.id)
        )
        if strategies:
            await self._session.execute(
                insert(PromptStrategy), [{"prompt_id": new_id, "strategy": s} for s in strategies]
            )
        await self._session.commit()
        return await self.get_prompt(new_id)

    async def update_prompt(self, prompt_id: uuid.UUID, changes: dict[str, Any]) -> PromptDetail:
        """Apply only the keys present in `changes` (the request's exclude_unset dict).

        The row is locked first so refine cannot interleave and two requests replacing the
        strategy set cannot both insert the same (prompt_id, strategy) row.
        """
        try:
            await self._apply_update(prompt_id, changes)
        except BaseException:
            await self._session.rollback()
            raise
        return await self.get_prompt(prompt_id)

    async def _apply_update(self, prompt_id: uuid.UUID, changes: dict[str, Any]) -> None:
        row = (
            await self._session.execute(
                select(
                    Prompt.title,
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

        if "draft" in changes and changes["draft"] != row.draft:
            if row.version_count > 0:
                raise DraftFixedError(str(prompt_id))
            if row.refine_started_at is not None and row.refine_started_at > row.now - limits.REFINE_LEASE_TIMEOUT:
                raise RefineInProgressError(str(prompt_id))

        maps = await self._option_maps()
        errors = self._validate_codes(
            maps, changes.get("task_type"), changes.get("target_model"), changes.get("strategies")
        )
        if errors:
            raise InvalidPromptInputError(errors)

        values: dict[str, Any] = {
            key: changes[key]
            for key in ("title", "task_type", "target_model", "draft")
            if key in changes and changes[key] != getattr(row, key)
        }

        strategies_changed = False
        if "strategies" in changes:
            wanted = set(changes["strategies"])
            current = set(
                await self._session.scalars(select(PromptStrategy.strategy).where(PromptStrategy.prompt_id == prompt_id))
            )
            if wanted != current:
                strategies_changed = True
                if current - wanted:
                    await self._session.execute(
                        delete(PromptStrategy).where(
                            PromptStrategy.prompt_id == prompt_id, PromptStrategy.strategy.in_(current - wanted)
                        )
                    )
                if wanted - current:
                    await self._session.execute(
                        insert(PromptStrategy),
                        [{"prompt_id": prompt_id, "strategy": s} for s in sorted(wanted - current)],
                    )

        if values:
            latest_content = await self._session.scalar(
                select(PromptVersion.content).where(
                    PromptVersion.prompt_id == prompt_id, PromptVersion.n == row.version_count
                )
            )
            merged = {k: values.get(k, getattr(row, k)) for k in ("title", "task_type", "target_model", "draft")}
            values["search_text"] = build_search_text(
                merged["title"],
                maps.task_types[merged["task_type"]].label,
                maps.target_models[merged["target_model"]].label,
                merged["draft"],
                latest_content,
            )
        if values or strategies_changed:
            values["updated_at"] = func.now()
            await self._session.execute(update(Prompt).where(Prompt.id == prompt_id).values(**values))
        await self._session.commit()

    async def delete_prompt(self, prompt_id: uuid.UUID) -> None:
        """Soft-delete a prompt.

        One conditional UPDATE checks "live and no active refine lease" and sets deleted_at
        atomically, so a refine that takes the lease concurrently cannot slip between a
        separate check and write. Only when no row matches do we read once to choose 404 vs 409.
        """
        stale_before = func.now() - limits.REFINE_LEASE_TIMEOUT
        stmt = (
            update(Prompt)
            .where(
                Prompt.id == prompt_id,
                not_deleted(),
                or_(Prompt.refine_started_at.is_(None), Prompt.refine_started_at < stale_before),
            )
            .values(deleted_at=func.now())
            .returning(Prompt.id)
        )
        deleted = (await self._session.execute(stmt)).scalar_one_or_none()
        if deleted is not None:
            await self._session.commit()
            return

        await self._session.rollback()
        exists = await self._session.scalar(select(Prompt.id).where(Prompt.id == prompt_id, not_deleted()))
        if exists is None:
            raise PromptNotFoundError(str(prompt_id))
        raise RefineInProgressError(str(prompt_id))

    # Internals

    async def _option_maps(self) -> _OptionMaps:
        maps = _OptionMaps()
        for attr, model in (("task_types", TaskType), ("target_models", TargetModel), ("strategies", Strategy)):
            rows = await self._session.execute(
                select(model.code, model.label, model.sort_order, model.is_active, model.is_default)
            )
            setattr(maps, attr, {r.code: _Option(r.label, r.sort_order, r.is_active, r.is_default) for r in rows})
        return maps

    @staticmethod
    def _validate_codes(
        maps: _OptionMaps, task_type: str | None, target_model: str | None, strategies: list[str] | None
    ) -> list[tuple[str, str]]:
        errors: list[tuple[str, str]] = []

        def active(options: dict[str, _Option], code: str) -> bool:
            return code in options and options[code].is_active

        if task_type is not None and not active(maps.task_types, task_type):
            errors.append(("task_type", f"Unknown or inactive task type: {task_type}"))
        if target_model is not None and not active(maps.target_models, target_model):
            errors.append(("target_model", f"Unknown or inactive target model: {target_model}"))
        for code in strategies or []:
            if not active(maps.strategies, code):
                errors.append(("strategies", f"Unknown or inactive strategy: {code}"))
        return errors

    async def _detail(self, prompt_id: uuid.UUID) -> PromptDetail | None:
        row = (
            await self._session.execute(
                select(
                    Prompt.id,
                    Prompt.title,
                    Prompt.task_type,
                    Prompt.target_model,
                    Prompt.draft,
                    Prompt.version_count,
                    Prompt.created_at,
                    Prompt.updated_at,
                ).where(Prompt.id == prompt_id, not_deleted())
            )
        ).one_or_none()
        if row is None:
            return None

        maps = await self._option_maps()
        strategy_codes = list(
            await self._session.scalars(select(PromptStrategy.strategy).where(PromptStrategy.prompt_id == prompt_id))
        )
        # Metadata only: the bytes live in context_file_blobs and are never selected here.
        file_rows = await self._session.execute(
            select(
                ContextFile.id, ContextFile.name, ContextFile.size_bytes, ContextFile.extension, ContextFile.created_at
            )
            .where(ContextFile.prompt_id == prompt_id)
            .order_by(ContextFile.created_at, ContextFile.name, ContextFile.id)
        )
        files = [FileInfo(f.id, f.name, f.size_bytes, f.extension.upper(), f.created_at) for f in file_rows]

        latest: VersionData | None = None
        if row.version_count > 0:
            v = (
                await self._session.execute(
                    select(
                        PromptVersion.n,
                        PromptVersion.source,
                        PromptVersion.summary,
                        PromptVersion.content,
                        PromptVersion.char_count,
                        PromptVersion.task_type,
                        PromptVersion.target_model,
                        PromptVersion.strategies,
                        PromptVersion.restored_from,
                        PromptVersion.created_at,
                    ).where(PromptVersion.prompt_id == prompt_id, PromptVersion.n == row.version_count)
                )
            ).one_or_none()
            if v is not None:
                latest = VersionData(
                    n=v.n,
                    source=v.source,
                    summary=v.summary,
                    task_type=maps.ref("task_types", v.task_type),
                    target_model=maps.ref("target_models", v.target_model),
                    strategies=maps.strategy_refs(list(v.strategies)),
                    restored_from=v.restored_from,
                    char_count=v.char_count,
                    created_at=v.created_at,
                    content=v.content,
                )
        return PromptDetail(
            id=row.id,
            title=row.title,
            task_type=maps.ref("task_types", row.task_type),
            target_model=maps.ref("target_models", row.target_model),
            strategies=maps.strategy_refs(strategy_codes),
            draft=row.draft,
            files=files,
            latest_version=latest,
            version_count=row.version_count,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

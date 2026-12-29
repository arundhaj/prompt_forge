from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.models import Strategy, TargetModel, TaskType


@dataclass(frozen=True)
class Option:
    code: str
    label: str
    is_default: bool = False
    provider: str | None = None


@dataclass(frozen=True)
class Options:
    task_types: list[Option]
    target_models: list[Option]
    strategies: list[Option]


class OptionsService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_options(self) -> Options:
        return Options(
            task_types=await self._load(TaskType),
            target_models=await self._load(TargetModel),
            strategies=await self._load(Strategy),
        )

    async def _load(self, model: type[TaskType] | type[TargetModel] | type[Strategy]) -> list[Option]:
        stmt = (
            select(model)
            .where(model.is_active)
            .order_by(model.sort_order, model.code)
        )
        rows = (await self._session.scalars(stmt)).all()
        return [
            Option(
                code=r.code,
                label=r.label,
                is_default=r.is_default,
                provider=getattr(r, "provider", None),
            )
            for r in rows
        ]

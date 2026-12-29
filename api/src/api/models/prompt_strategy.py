import uuid

from sqlalchemy import ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from api.models.base import Base


class PromptStrategy(Base):
    __tablename__ = "prompt_strategies"
    __table_args__ = (Index("prompt_strategies_by_strategy", "strategy"),)

    prompt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("prompts.id", ondelete="CASCADE"), primary_key=True
    )
    strategy: Mapped[str] = mapped_column(ForeignKey("strategies.code"), primary_key=True)

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.types import DateTime

from api.models.base import Base, CreatedAtMixin


class Prompt(CreatedAtMixin, Base):
    __tablename__ = "prompts"
    __table_args__ = (
        CheckConstraint("char_length(title) BETWEEN 1 AND 80", name="title_length"),
        CheckConstraint("char_length(draft) <= 10000", name="draft_length"),
        CheckConstraint("version_count >= 0", name="version_count_nonneg"),
        Index(
            "prompts_library",
            text("updated_at DESC"),
            text("id DESC"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index(
            "prompts_by_task",
            "task_type",
            text("updated_at DESC"),
            text("id DESC"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
        Index(
            "prompts_search_trgm",
            "search_text",
            postgresql_using="gin",
            postgresql_ops={"search_text": "gin_trgm_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    title: Mapped[str] = mapped_column(Text, server_default=text("'Untitled prompt'"))
    task_type: Mapped[str] = mapped_column(ForeignKey("task_types.code"))
    target_model: Mapped[str] = mapped_column(ForeignKey("target_models.code"))
    draft: Mapped[str] = mapped_column(Text, server_default=text("''"))
    version_count: Mapped[int] = mapped_column(server_default=text("0"))
    search_text: Mapped[str] = mapped_column(Text, server_default=text("''"))
    refine_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Lease token for the running refinement; only its holder clears refine_started_at/refine_token.
    refine_token: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def not_deleted() -> ColumnElement[bool]:
    """Filter for live prompts. Add it to every prompt query: `select(Prompt).where(not_deleted())`."""
    return Prompt.deleted_at.is_(None)

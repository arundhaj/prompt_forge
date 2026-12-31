import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, Computed, ForeignKey, ForeignKeyConstraint, Index, Text, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from api.models.base import Base, CreatedAtMixin


class PromptVersion(CreatedAtMixin, Base):
    """Append-only history; a database trigger rejects UPDATE (see the initial migration)."""

    __tablename__ = "prompt_versions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["prompt_id", "restored_from"],
            ["prompt_versions.prompt_id", "prompt_versions.n"],
            name="fk_prompt_versions_restored_from",
        ),
        CheckConstraint("n >= 1", name="n_positive"),
        CheckConstraint(
            "source IN ('refined', 'rerefined', 'manual', 'restored')", name="source_valid"
        ),
        CheckConstraint("char_length(summary) BETWEEN 1 AND 200", name="summary_length"),
        CheckConstraint("char_length(content) BETWEEN 1 AND 100000", name="content_length"),
        CheckConstraint("char_length(instruction) <= 10000", name="instruction_length"),
        CheckConstraint("(source = 'restored') = (restored_from IS NOT NULL)", name="restored_from_matches_source"),
        CheckConstraint("restored_from IS NULL OR restored_from < n", name="restored_from_earlier"),
        CheckConstraint(
            "(source IN ('refined', 'rerefined')) = (refined_with IS NOT NULL)",
            name="refined_with_matches_source",
        ),
        CheckConstraint(
            "(source IN ('refined', 'rerefined')) = (instruction IS NOT NULL)",
            name="instruction_matches_source",
        ),
        CheckConstraint("array_position(strategies, NULL) IS NULL", name="strategies_no_nulls"),
        # Library task-type filter: the filter applies to each prompt's latest version only.
        Index("prompt_versions_by_task", "task_type", "prompt_id"),
        # Library search (ILIKE on content / instruction); pg_trgm comes from the initial migration.
        Index(
            "prompt_versions_content_trgm",
            "content",
            postgresql_using="gin",
            postgresql_ops={"content": "gin_trgm_ops"},
        ),
        Index(
            "prompt_versions_instruction_trgm",
            "instruction",
            postgresql_using="gin",
            postgresql_ops={"instruction": "gin_trgm_ops"},
        ),
    )

    prompt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("prompts.id", ondelete="CASCADE"), primary_key=True
    )
    n: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    source: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    char_count: Mapped[int] = mapped_column(Computed("char_length(content)", persisted=True))
    # The settings chosen for this refine (the prompt itself no longer stores them); FKs to the lookups (retire options with is_active, never delete them).
    task_type: Mapped[str] = mapped_column(ForeignKey("task_types.code"))
    target_model: Mapped[str] = mapped_column(ForeignKey("target_models.code"))
    strategies: Mapped[list[str]] = mapped_column(ARRAY(Text), server_default=text("'{}'"))
    instruction: Mapped[str | None] = mapped_column(Text)
    restored_from: Mapped[int | None]
    refined_with: Mapped[str | None] = mapped_column(Text)

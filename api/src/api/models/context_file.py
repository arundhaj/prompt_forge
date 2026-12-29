import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, LargeBinary, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from api.models.base import Base, CreatedAtMixin


class ContextFile(CreatedAtMixin, Base):
    """File metadata and extracted text. The bytes live in context_file_blobs."""

    __tablename__ = "context_files"
    __table_args__ = (
        UniqueConstraint("prompt_id", "name", "size_bytes", name="uq_context_files_prompt_name_size"),
        CheckConstraint("char_length(name) BETWEEN 1 AND 255", name="name_length"),
        CheckConstraint(
            "extension IN ('md', 'txt', 'json', 'yaml', 'yml', 'py', 'ts', 'sql', 'pdf')",
            name="extension_valid",
        ),
        CheckConstraint("size_bytes BETWEEN 0 AND 1048576", name="size_bytes_range"),
        CheckConstraint("octet_length(sha256) = 32", name="sha256_length"),
        CheckConstraint("extraction_status IN ('ready', 'failed')", name="extraction_status_valid"),
        CheckConstraint("(extraction_status = 'ready') = (extracted_text IS NOT NULL)", name="extracted_text_matches_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    prompt_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("prompts.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(Text)
    extension: Mapped[str] = mapped_column(Text)
    media_type: Mapped[str] = mapped_column(Text)
    size_bytes: Mapped[int]
    sha256: Mapped[bytes] = mapped_column(LargeBinary)
    extracted_text: Mapped[str | None] = mapped_column(Text)
    extraction_status: Mapped[str] = mapped_column(Text)

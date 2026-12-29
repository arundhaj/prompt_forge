import uuid

from sqlalchemy import CheckConstraint, ForeignKey, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from api.models.base import Base


class ContextFileBlob(Base):
    """Raw bytes of a context file, 1:1 with context_files, so listing files never loads them."""

    __tablename__ = "context_file_blobs"
    __table_args__ = (CheckConstraint("octet_length(data) <= 1048576", name="data_size"),)

    file_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("context_files.id", ondelete="CASCADE"), primary_key=True
    )
    data: Mapped[bytes] = mapped_column(LargeBinary)

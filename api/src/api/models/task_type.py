from sqlalchemy import CheckConstraint, Index, text

from api.models.base import Base, OptionMixin


class TaskType(OptionMixin, Base):
    __tablename__ = "task_types"
    __table_args__ = (
        CheckConstraint("NOT is_default OR is_active", name="default_is_active"),
        Index("task_types_one_default", text("(true)"), unique=True, postgresql_where=text("is_default")),
    )

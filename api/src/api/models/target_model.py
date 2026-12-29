from sqlalchemy import CheckConstraint, Index, text
from sqlalchemy.orm import Mapped, mapped_column

from api.models.base import Base, OptionMixin


class TargetModel(OptionMixin, Base):
    __tablename__ = "target_models"
    __table_args__ = (
        CheckConstraint("NOT is_default OR is_active", name="default_is_active"),
        Index("target_models_one_default", text("(true)"), unique=True, postgresql_where=text("is_default")),
    )

    provider: Mapped[str]

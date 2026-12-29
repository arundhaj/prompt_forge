from sqlalchemy import CheckConstraint

from api.models.base import Base, OptionMixin


class Strategy(OptionMixin, Base):
    __tablename__ = "strategies"
    __table_args__ = (CheckConstraint("NOT is_default OR is_active", name="default_is_active"),)

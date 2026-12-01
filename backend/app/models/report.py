from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database.base import BaseModel, TimestampMixin


class SavedReport(BaseModel, TimestampMixin):
    """A report HR generated; its rows are rebuilt from live data for the saved month."""
    __tablename__ = "saved_reports"

    name = Column(String(200), nullable=False)
    kind = Column(String(30), nullable=False)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    creator = relationship("User")

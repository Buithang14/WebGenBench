"""SQLAlchemy 2.0 ORM model for the `experiments` table."""

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import relationship

from common.database.session import Base


class Experiment(Base):
    """Bảng lưu thông tin chiến dịch thí nghiệm (Experiment Batch)."""

    __tablename__ = "experiments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    config_snapshot_json = Column(Text, nullable=True)
    status = Column(String(30), default="RUNNING")
    created_at = Column(DateTime, default=datetime.now)

    runs = relationship("Run", back_populates="experiment", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Experiment(id={self.id}, name='{self.name}', status='{self.status}')>"

"""SQLAlchemy 2.0 ORM model for the `tasks` table."""

from datetime import datetime

from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.orm import relationship

from common.database.session import Base


class Task(Base):
    """Bảng lưu thông tin các bài tập Benchmark (Task Registry)."""

    __tablename__ = "tasks"

    task_id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    title_vi = Column(String(255), nullable=True)
    prompt_file = Column(String(255), nullable=True)
    prompt_text = Column(Text, nullable=False)
    reference_image = Column(String(255), nullable=True)
    expected_files_json = Column(Text, nullable=True)
    ui_requirements_json = Column(Text, nullable=True)
    technical_requirements_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    runs = relationship("Run", back_populates="task")

    def __repr__(self) -> str:
        return f"<Task(id='{self.task_id}', name='{self.name}')>"

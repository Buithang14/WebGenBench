"""SQLAlchemy 2.0 ORM models for `runs`, `generated_projects`, and `screenshots`."""

from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from common.database.session import Base


class Run(Base):
    """Bảng lưu trữ thông tin thực thi của một lần chạy (Run)."""

    __tablename__ = "runs"

    id = Column(String(100), primary_key=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=True)
    ide_name = Column(String(50), nullable=False)
    agent_name = Column(String(50), nullable=True)
    model_name = Column(String(50), nullable=True)
    ide_version = Column(String(50), nullable=True)
    task_id = Column(String(50), ForeignKey("tasks.task_id"), nullable=False)
    prompt_condition = Column(String(30), nullable=False)
    repetition_num = Column(Integer, default=1)
    prompt_used = Column(Text, nullable=False)
    start_time = Column(String(50), nullable=True)
    duration_seconds = Column(Float, default=0.0)
    status = Column(String(30), default="UNKNOWN")
    error_message = Column(Text, nullable=True)
    blind_code = Column(String(50), nullable=True, index=True)

    task = relationship("Task", back_populates="runs")
    experiment = relationship("Experiment", back_populates="runs")
    project = relationship("GeneratedProject", back_populates="run", uselist=False, cascade="all, delete-orphan")
    screenshots = relationship("Screenshot", back_populates="run", cascade="all, delete-orphan")
    automatic_metrics = relationship("AutomaticMetric", back_populates="run", cascade="all, delete-orphan")
    score = relationship("Score", back_populates="run", uselist=False, cascade="all, delete-orphan")
    human_ratings = relationship("HumanRating", back_populates="run", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Run(id='{self.id}', ide='{self.ide_name}', task='{self.task_id}', status='{self.status}')>"


class GeneratedProject(Base):
    """Bảng lưu thông tin mã nguồn và artifact sinh ra bởi IDE AI."""

    __tablename__ = "generated_projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), ForeignKey("runs.id"), unique=True, nullable=False)
    folder_path = Column(String(255), nullable=False)
    entry_html_file = Column(String(100), default="index.html")
    file_count = Column(Integer, default=0)
    total_lines_of_code = Column(Integer, default=0)
    sha256_hash = Column(String(64), nullable=False)
    files_json = Column(Text, nullable=False)

    run = relationship("Run", back_populates="project")

    def __repr__(self) -> str:
        return (
            f"<GeneratedProject(run_id='{self.run_id}', loc={self.total_lines_of_code}, "
            f"sha256='{self.sha256_hash[:8]}...')>"
        )


class Screenshot(Base):
    """Bảng lưu thông tin chụp màn hình theo từng Viewport (375px, 768px, 1440px)."""

    __tablename__ = "screenshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), ForeignKey("runs.id"), nullable=False)
    viewport_width = Column(Integer, nullable=False)
    image_path = Column(String(255), nullable=False)
    has_horizontal_overflow = Column(Boolean, default=False)
    layout_audit_json = Column(Text, nullable=True)

    run = relationship("Run", back_populates="screenshots")

    def __repr__(self) -> str:
        return (
            f"<Screenshot(run_id='{self.run_id}', viewport={self.viewport_width}px, "
            f"overflow={self.has_horizontal_overflow})>"
        )

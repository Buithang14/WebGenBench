"""SQLAlchemy 2.0 ORM models for `automatic_metrics`, `scores`, and `human_ratings`."""

from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from common.database.session import Base


class AutomaticMetric(Base):
    """Bảng lưu chi tiết kết quả của từng tiêu chí chấm điểm tự động."""

    __tablename__ = "automatic_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), ForeignKey("runs.id"), nullable=False)
    metric_name = Column(String(50), nullable=False)
    raw_score = Column(Float, nullable=False)
    raw_value_json = Column(Text, nullable=True)
    issues_json = Column(Text, nullable=True)

    run = relationship("Run", back_populates="automatic_metrics")

    def __repr__(self) -> str:
        return f"<AutomaticMetric(run_id='{self.run_id}', metric='{self.metric_name}', score={self.raw_score})>"


class Score(Base):
    """Bảng lưu điểm số tổng hợp cuối cùng và snapshot trọng số của Run."""

    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), ForeignKey("runs.id"), unique=True, nullable=False)
    html_validity_score = Column(Float, default=0.0)
    accessibility_score = Column(Float, default=0.0)
    responsive_score = Column(Float, default=0.0)
    design_similarity_score = Column(Float, default=0.0)
    code_quality_score = Column(Float, default=0.0)
    runtime_cleanliness_score = Column(Float, default=0.0)
    weighted_total_score = Column(Float, default=0.0)
    weights_snapshot_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.now)

    run = relationship("Run", back_populates="score")

    def __repr__(self) -> str:
        return f"<Score(run_id='{self.run_id}', total={self.weighted_total_score})>"


class HumanRating(Base):
    """Bảng lưu đánh giá định tính của con người (Blind Human Evaluation)."""

    __tablename__ = "human_ratings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(100), ForeignKey("runs.id"), nullable=False)
    blind_code = Column(String(50), nullable=True, index=True)
    rater_id = Column(String(50), nullable=False)
    layout_score = Column(Integer, nullable=False)
    aesthetics_score = Column(Integer, nullable=False)
    readability_score = Column(Integer, nullable=False)
    completeness_score = Column(Integer, nullable=False)
    average_rating = Column(Float, nullable=False)
    comment = Column(Text, nullable=True)
    rated_at = Column(DateTime, default=datetime.now)

    run = relationship("Run", back_populates="human_ratings")

    def __repr__(self) -> str:
        return f"<HumanRating(run_id='{self.run_id}', rater='{self.rater_id}', avg={self.average_rating})>"

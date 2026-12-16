"""CoverageReport, AIAnalysisResult, and Report ORM models."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CoverageReport(Base):
    __tablename__ = "coverage_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_path: Mapped[str] = mapped_column(String(500), nullable=False)
    line_coverage: Mapped[float] = mapped_column(Float, default=0.0)
    branch_coverage: Mapped[float] = mapped_column(Float, default=0.0)
    total_statements: Mapped[int] = mapped_column(Integer, default=0)
    covered_statements: Mapped[int] = mapped_column(Integer, default=0)
    missing_statements: Mapped[int] = mapped_column(Integer, default=0)
    module_breakdown: Mapped[list] = mapped_column(JSON, default=list)
    uncovered_modules: Mapped[list] = mapped_column(JSON, default=list)
    recommendations: Mapped[list] = mapped_column(JSON, default=list)
    created_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    project: Mapped["Project"] = relationship("Project", back_populates="coverage_reports")


class AIAnalysisResult(Base):
    __tablename__ = "ai_analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    analysis_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)  # test_generation, bug_detection, prioritization, coverage_advice
    input_summary: Mapped[str] = mapped_column(Text, nullable=False)
    result_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    created_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    report_type: Mapped[str] = mapped_column(String(60), nullable=False)  # project, execution, bug_analytics, coverage, quality_scorecard, weekly, monthly
    report_format: Mapped[str] = mapped_column(String(20), default="json")  # json, pdf, csv, xlsx
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    summary_data: Mapped[dict] = mapped_column(JSON, default=dict)
    generated_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

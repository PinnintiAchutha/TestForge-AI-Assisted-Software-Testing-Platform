"""BugReport, BugComment, BugAttachment, and BugStatusHistory ORM models."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BugReport(Base):
    __tablename__ = "bug_reports"
    __table_args__ = (Index("ix_bug_proj_status_sev", "project_id", "status", "severity"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    test_result_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("test_results.id", ondelete="SET NULL"), nullable=True
    )
    bug_key: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    steps_to_reproduce: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    environment: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="open", index=True)  # open, in_progress, resolved, verified, closed, wont_fix
    severity: Mapped[str] = mapped_column(String(30), default="major", index=True)  # blocker, critical, major, minor, trivial
    priority: Mapped[str] = mapped_column(String(30), default="high")  # urgent, high, medium, low
    category: Mapped[str] = mapped_column(String(60), default="functional")
    root_cause_suggestion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    debugging_steps: Mapped[list] = mapped_column(JSON, default=list)
    is_flaky_suspected: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("bug_reports.id", ondelete="SET NULL"), nullable=True)
    reporter_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assignee_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    project: Mapped["Project"] = relationship("Project", back_populates="bug_reports")
    comments: Mapped[List["BugComment"]] = relationship(
        "BugComment", back_populates="bug", cascade="all, delete-orphan", order_by="BugComment.created_at"
    )
    attachments: Mapped[List["BugAttachment"]] = relationship(
        "BugAttachment", back_populates="bug", cascade="all, delete-orphan"
    )
    status_history: Mapped[List["BugStatusHistory"]] = relationship(
        "BugStatusHistory", back_populates="bug", cascade="all, delete-orphan", order_by="BugStatusHistory.created_at"
    )


class BugComment(Base):
    __tablename__ = "bug_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bug_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bug_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    bug: Mapped["BugReport"] = relationship("BugReport", back_populates="comments")
    author: Mapped[Optional["User"]] = relationship("User")


class BugAttachment(Base):
    __tablename__ = "bug_attachments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bug_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bug_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    bug: Mapped["BugReport"] = relationship("BugReport", back_populates="attachments")


class BugStatusHistory(Base):
    __tablename__ = "bug_status_histories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bug_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bug_reports.id", ondelete="CASCADE"), nullable=False, index=True
    )
    old_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    new_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    bug: Mapped["BugReport"] = relationship("BugReport", back_populates="status_history")

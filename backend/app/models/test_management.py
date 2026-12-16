"""Requirements, TestCase, TestStep, TestCaseVersion, TestSuite, and TestSuiteCase ORM models."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Requirement(Base):
    __tablename__ = "requirements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    module_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    category: Mapped[str] = mapped_column(String(60), default="functional")
    priority: Mapped[str] = mapped_column(String(30), default="medium")
    business_impact: Mapped[int] = mapped_column(Integer, default=3)  # 1-5
    extracted_keywords: Mapped[list] = mapped_column(JSON, default=list)
    created_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    project: Mapped["Project"] = relationship("Project", back_populates="requirements")
    test_cases: Mapped[List["TestCase"]] = relationship("TestCase", back_populates="requirement")


class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("requirements.id", ondelete="SET NULL"), nullable=True, index=True
    )
    code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    preconditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expected_result: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="functional", index=True)
    test_type: Mapped[str] = mapped_column(String(40), default="positive")  # positive, negative, boundary, equivalence, edge_case
    priority: Mapped[str] = mapped_column(String(30), default="medium", index=True)  # critical, high, medium, low
    severity: Mapped[str] = mapped_column(String(30), default="major")  # blocker, critical, major, minor, trivial
    status: Mapped[str] = mapped_column(String(30), default="active", index=True)  # draft, active, deprecated
    is_automated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    priority_score: Mapped[float] = mapped_column(Float, default=0.0)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    project: Mapped["Project"] = relationship("Project", back_populates="test_cases")
    requirement: Mapped[Optional["Requirement"]] = relationship("Requirement", back_populates="test_cases")
    steps: Mapped[List["TestStep"]] = relationship(
        "TestStep", back_populates="test_case", cascade="all, delete-orphan", order_by="TestStep.step_number"
    )
    versions: Mapped[List["TestCaseVersion"]] = relationship(
        "TestCaseVersion", back_populates="test_case", cascade="all, delete-orphan", order_by="TestCaseVersion.version_number.desc()"
    )
    suite_links: Mapped[List["TestSuiteCase"]] = relationship(
        "TestSuiteCase", back_populates="test_case", cascade="all, delete-orphan"
    )


class TestStep(Base):
    __tablename__ = "test_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    test_case_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step_number: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    test_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expected_result: Mapped[str] = mapped_column(Text, nullable=False)

    test_case: Mapped["TestCase"] = relationship("TestCase", back_populates="steps")


class TestCaseVersion(Base):
    __tablename__ = "test_case_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    test_case_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    change_note: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    changed_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    test_case: Mapped["TestCase"] = relationship("TestCase", back_populates="versions")


class TestSuite(Base):
    __tablename__ = "test_suites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    suite_type: Mapped[str] = mapped_column(String(50), default="regression")  # smoke, regression, integration, e2e, api
    created_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    project: Mapped["Project"] = relationship("Project", back_populates="test_suites")
    case_links: Mapped[List["TestSuiteCase"]] = relationship(
        "TestSuiteCase", back_populates="test_suite", cascade="all, delete-orphan", order_by="TestSuiteCase.order_index"
    )


class TestSuiteCase(Base):
    __tablename__ = "test_suite_cases"
    __table_args__ = (UniqueConstraint("test_suite_id", "test_case_id", name="uq_suite_case"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    test_suite_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    test_case_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    test_suite: Mapped["TestSuite"] = relationship("TestSuite", back_populates="case_links")
    test_case: Mapped["TestCase"] = relationship("TestCase", back_populates="suite_links")

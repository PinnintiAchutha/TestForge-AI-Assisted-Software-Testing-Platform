"""APICollection, APIRequest, and APIExecutionHistory ORM models."""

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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class APICollection(Base):
    __tablename__ = "api_collections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    base_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    default_headers: Mapped[dict] = mapped_column(JSON, default=dict)
    created_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    project: Mapped["Project"] = relationship("Project", back_populates="api_collections")
    requests: Mapped[List["APIRequest"]] = relationship(
        "APIRequest", back_populates="collection", cascade="all, delete-orphan"
    )


class APIRequest(Base):
    __tablename__ = "api_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    collection_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("api_collections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    method: Mapped[str] = mapped_column(String(16), default="GET")  # GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS
    url: Mapped[str] = mapped_column(String(800), nullable=False)
    headers: Mapped[dict] = mapped_column(JSON, default=dict)
    query_params: Mapped[dict] = mapped_column(JSON, default=dict)
    body_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    expected_status: Mapped[int] = mapped_column(Integer, default=200)
    max_response_time_ms: Mapped[int] = mapped_column(Integer, default=2000)
    response_schema: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    collection: Mapped["APICollection"] = relationship("APICollection", back_populates="requests")
    executions: Mapped[List["APIExecutionHistory"]] = relationship(
        "APIExecutionHistory", back_populates="api_request", cascade="all, delete-orphan", order_by="APIExecutionHistory.created_at.desc()"
    )


class APIExecutionHistory(Base):
    __tablename__ = "api_execution_histories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    api_request_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("api_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    response_time_ms: Mapped[float] = mapped_column(Float, default=0.0)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    status_valid: Mapped[bool] = mapped_column(Boolean, default=False)
    schema_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    response_time_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    response_headers: Mapped[dict] = mapped_column(JSON, default=dict)
    response_body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    validation_errors: Mapped[list] = mapped_column(JSON, default=list)
    executed_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    api_request: Mapped["APIRequest"] = relationship("APIRequest", back_populates="executions")

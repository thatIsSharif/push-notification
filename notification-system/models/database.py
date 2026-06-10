"""
Database models using SQLAlchemy ORM.
Defines all tables and relationships.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    String,
    Integer,
    Boolean,
    DateTime,
    Text,
    JSON,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Base class for all ORM models."""


class DeviceToken(Base):
    """User device tokens for push notifications."""

    __tablename__ = "device_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    token: Mapped[str] = mapped_column(String(1024), nullable=False)
    platform: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # android, ios, web
    device_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    device_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    app_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    registered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        UniqueConstraint("user_id", "token", name="uq_user_token"),
        Index("idx_user_active", "user_id", "is_active"),
    )

    def __repr__(self):
        return f"<DeviceToken {self.user_id}:{self.platform}>"


class NotificationLog(Base):
    """Tracks all notification lifecycle events."""

    __tablename__ = "notification_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[str] = mapped_column(
        String(36), nullable=False, unique=True, index=True
    )  # UUID
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    data: Mapped[Optional[dict]] = mapped_column(JSON, default={})

    status: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # REQUESTED, QUEUED, PROCESSING, DELIVERED, FAILED, RETRYING, DLQ
    platform: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    expo_ticket_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    queued_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    failed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        Index("idx_user_status", "user_id", "status"),
        Index("idx_created_status", "created_at", "status"),
    )

    def __repr__(self):
        return f"<NotificationLog {self.event_id}:{self.status}>"


class NotificationReceipt(Base):
    """Stores Expo delivery confirmations."""

    __tablename__ = "notification_receipts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    expo_ticket_id: Mapped[str] = mapped_column(
        String(255), nullable=False, unique=True, index=True
    )
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    status: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )  # ok, error, delivered
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    details: Mapped[Optional[dict]] = mapped_column(JSON, default={})

    received_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )

    __table_args__ = (Index("idx_event_ticket", "event_id", "expo_ticket_id"),)

    def __repr__(self):
        return f"<NotificationReceipt {self.expo_ticket_id}:{self.status}>"


class AnalyticsEvent(Base):
    """Analytics and engagement tracking."""

    __tablename__ = "analytics_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True, index=True
    )
    event_type: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True
    )  # notification_sent, delivered, clicked, error
    user_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True, index=True
    )

    data: Mapped[Optional[dict]] = mapped_column(JSON, default={})
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )

    __table_args__ = (
        Index("idx_user_event", "user_id", "event_type"),
        Index("idx_event_time", "event_type", "created_at"),
    )

    def __repr__(self):
        return f"<AnalyticsEvent {self.event_type}:{self.user_id}>"

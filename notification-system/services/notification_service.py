"""
Notification business logic service.
Orchestrates notification delivery flow.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import distinct
from sqlalchemy.orm import Session

from models.database import NotificationLog, DeviceToken
from models.schema import (
    AllUsersNotificationRequest,
    NotificationRequest,
    NotificationStatusEnum,
)
from producers.sns_producer import SNSProducer
from utils.logger import get_logger

logger = get_logger(__name__)


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


def _new_event_id() -> str:
    return str(uuid.uuid4())


class NotificationService:
    """Service for managing notifications."""

    def __init__(self, db: Session, sns_producer: Optional[SNSProducer] = None) -> None:
        self.db = db
        self.sns_producer = sns_producer or SNSProducer()

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def create_and_send(self, request: NotificationRequest) -> tuple[str, bool]:
        """
        Create a notification log entry and publish to SNS.

        Returns (event_id, success).
        """
        event_id = _new_event_id()

        try:
            notification = NotificationLog(
                event_id=event_id,
                user_id=str(request.user_id),
                title=str(request.title),
                body=str(request.body) if request.body else None,
                data=dict(request.data or {}),
                status=str(NotificationStatusEnum.REQUESTED),
                created_at=_utcnow(),
            )
            self.db.add(notification)
            self.db.commit()

            logger.info(
                "Created notification entry",
                extra={"event_id": event_id, "user_id": request.user_id},
            )

            success = self.sns_producer.publish_notification(
                event_id=event_id,
                user_id=str(request.user_id),
                title=str(request.title),
                body=str(request.body) if request.body else None,
                data=dict(request.data or {}),
                badge=request.badge,
                sound=str(request.sound) if request.sound else None,
                priority=str(request.priority) if request.priority else None,
            )

            if success:
                notification.status = str(NotificationStatusEnum.QUEUED)
                notification.queued_at = _utcnow()
                logger.info("Published to SNS", extra={"event_id": event_id})
            else:
                notification.status = str(NotificationStatusEnum.FAILED)
                notification.failed_at = _utcnow()
                notification.last_error = "Failed to publish to SNS"
                logger.error("Failed to publish to SNS", extra={"event_id": event_id})

            self.db.commit()
            return event_id, success

        except Exception as exc:
            self.db.rollback()
            logger.exception(
                "Error creating notification",
                extra={"user_id": request.user_id},
            )
            raise RuntimeError("Failed to create and send notification") from exc

    def send_to_all_users(
        self,
        request: AllUsersNotificationRequest,
    ) -> tuple[list[str], list[str]]:
        """
        Broadcast a notification to all users with active devices.

        Returns (event_ids, user_ids).
        """
        try:
            rows = (
                self.db.query(distinct(DeviceToken.user_id))
                .filter(DeviceToken.is_active == True)  # noqa: E712
                .all()
            )
            user_ids: list[str] = [str(row[0]) for row in rows]

            logger.info(
                "Broadcast notification started",
                extra={"total_users": len(user_ids)},
            )

            event_ids: list[str] = []

            for user_id in user_ids:
                event_id = _new_event_id()

                notification = NotificationLog(
                    event_id=event_id,
                    user_id=user_id,
                    title=str(request.title),
                    body=str(request.body) if request.body else None,
                    data=dict(request.data or {}),
                    status=str(NotificationStatusEnum.REQUESTED),
                    created_at=_utcnow(),
                )
                self.db.add(notification)
                self.db.commit()

                success = self.sns_producer.publish_notification(
                    event_id=event_id,
                    user_id=user_id,
                    title=str(request.title),
                    body=str(request.body) if request.body else None,
                    data=dict(request.data or {}),
                    badge=request.badge,
                    sound=str(request.sound) if request.sound else None,
                    priority=str(request.priority) if request.priority else None,
                )

                if success:
                    notification.status = str(NotificationStatusEnum.QUEUED)
                    notification.queued_at = _utcnow()
                    logger.info(
                        "Broadcast notification queued",
                        extra={"event_id": event_id, "user_id": user_id},
                    )
                else:
                    notification.status = str(NotificationStatusEnum.FAILED)
                    notification.failed_at = _utcnow()
                    notification.last_error = "Failed to publish to SNS"
                    logger.error(
                        "Broadcast publish failed",
                        extra={"event_id": event_id, "user_id": user_id},
                    )

                self.db.commit()
                event_ids.append(event_id)

            return event_ids, user_ids

        except Exception as exc:
            self.db.rollback()
            logger.exception("Broadcast notification failed")
            raise RuntimeError("Failed to broadcast notification") from exc

    def update_status(
        self,
        event_id: str,
        status: NotificationStatusEnum,
        expo_ticket_id: Optional[str] = None,
        error: Optional[str] = None,
    ) -> bool:
        """Update the status of a notification event."""
        try:
            notification: Optional[NotificationLog] = (
                self.db.query(NotificationLog)
                .filter(NotificationLog.event_id == event_id)
                .first()
            )

            if not notification:
                logger.warning(
                    "Notification not found for status update",
                    extra={"event_id": event_id},
                )
                return False

            notification.status = str(status)
            notification.updated_at = _utcnow()  # type: ignore[assignment]

            if status == NotificationStatusEnum.PROCESSING:
                notification.started_at = _utcnow()
            elif status == NotificationStatusEnum.DELIVERED:
                notification.delivered_at = _utcnow()
                if expo_ticket_id:
                    notification.expo_ticket_id = str(expo_ticket_id)
            elif status == NotificationStatusEnum.FAILED:
                notification.failed_at = _utcnow()

            if error:
                notification.last_error = str(error)
                notification.attempt_count = int(notification.attempt_count) + 1

            self.db.commit()
            return True

        except Exception as exc:
            self.db.rollback()
            logger.exception(
                "Failed to update notification status",
                extra={"event_id": event_id},
            )
            raise RuntimeError("Failed to update notification status") from exc

    def move_to_dlq(self, event_id: str) -> bool:
        """Move a notification to DLQ after max retries exhausted."""
        try:
            notification: Optional[NotificationLog] = (
                self.db.query(NotificationLog)
                .filter(NotificationLog.event_id == event_id)
                .first()
            )

            if not notification:
                return False

            notification.status = str(NotificationStatusEnum.DLQ)
            notification.updated_at = _utcnow()  # type: ignore[assignment]
            self.db.commit()

            logger.warning("Moved notification to DLQ", extra={"event_id": event_id})
            return True

        except Exception as exc:
            self.db.rollback()
            logger.exception(
                "Failed to move notification to DLQ",
                extra={"event_id": event_id},
            )
            raise RuntimeError("Failed to move notification to DLQ") from exc

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def get_notification_status(self, event_id: str) -> Optional[NotificationLog]:
        """Return the NotificationLog for a given event ID, or None."""
        return (
            self.db.query(NotificationLog)
            .filter(NotificationLog.event_id == event_id)
            .first()
        )

    def get_user_devices_for_notification(self, user_id: str) -> list[DeviceToken]:
        """Return all active device tokens for a user."""
        return (
            self.db.query(DeviceToken)
            .filter(
                DeviceToken.user_id == user_id,
                DeviceToken.is_active == True,  # noqa: E712
            )
            .all()
        )

    def get_pending_notifications(self, limit: int = 100) -> list[NotificationLog]:
        """Return notifications in QUEUED state, up to limit."""
        return (
            self.db.query(NotificationLog)
            .filter(NotificationLog.status == str(NotificationStatusEnum.QUEUED))
            .limit(limit)
            .all()
        )

    def get_stuck_notifications(self, minutes: int = 30) -> list[NotificationLog]:
        """Return notifications stuck in PROCESSING state beyond the timeout."""
        cutoff = _utcnow() - timedelta(minutes=minutes)
        return (
            self.db.query(NotificationLog)
            .filter(
                NotificationLog.status == str(NotificationStatusEnum.PROCESSING),
                NotificationLog.started_at < cutoff,
            )
            .all()
        )

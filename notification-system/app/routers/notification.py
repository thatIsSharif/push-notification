"""
Notification routes.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from models.schema import (
    NotificationRequest,
    NotificationResponse,
    NotificationStatusResponse,
    AllUsersNotificationRequest,
    AllUsersNotificationResponse,
)
from services.notification_service import NotificationService
from db.session import get_db
from utils.logger import get_logger, RequestIdContext

logger = get_logger(__name__)

router = APIRouter(prefix="/notify", tags=["notification"])


@router.post("", response_model=NotificationResponse)
async def send_notification(
    request: NotificationRequest, db: Session = Depends(get_db)
):
    """
    Send a notification to a user.

    This is async - the notification is queued immediately and processed
    by consumer processes. Returns event_id for tracking.

    The notification will be delivered to all active devices registered for the user.
    """
    request_id = RequestIdContext.generate_id()

    logger.info(
        "Notification send request",
        extra={"user_id": request.user_id, "request_id": request_id},
    )

    try:
        service = NotificationService(db)
        event_id, success = service.create_and_send(request)

        if not success:
            logger.warning(
                "Failed to publish notification",
                extra={
                    "event_id": event_id,
                    "user_id": request.user_id,
                    "request_id": request_id,
                },
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to queue notification",
            )

        logger.info(
            "Notification queued successfully",
            extra={
                "event_id": event_id,
                "user_id": request.user_id,
                "request_id": request_id,
            },
        )

        return NotificationResponse(
            event_id=event_id,
            status="REQUESTED",
            user_id=request.user_id,
            timestamp=datetime.utcnow(),
            message="Notification queued for delivery",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error sending notification: {str(e)}",
            extra={"user_id": request.user_id, "request_id": request_id},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send notification",
        ) from e


@router.post("/broadcast", response_model=AllUsersNotificationResponse)
async def broadcast_notification(
    request: AllUsersNotificationRequest, db: Session = Depends(get_db)
):
    """
    Send notification to all registered users.
    """

    try:
        service = NotificationService(db)

        event_ids, user_ids = service.send_to_all_users(request)

        return AllUsersNotificationResponse(
            event_ids=event_ids,
            status="QUEUED",
            user_ids=user_ids,
            timestamp=datetime.utcnow(),
            message="Broadcast notification queued",
        )

    except Exception as e:
        logger.error(f"Broadcast failed: {str(e)}")

        raise HTTPException(
            status_code=500, detail="Failed to broadcast notification"
        ) from e


@router.get("/status/{event_id}", response_model=NotificationStatusResponse)
async def get_notification_status(event_id: str, db: Session = Depends(get_db)):
    """Get the current status of a notification."""

    try:
        service = NotificationService(db)
        notification = service.get_notification_status(event_id)

        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found"
            )

        return NotificationStatusResponse(
            event_id=notification.event_id,
            status=notification.status,
            user_id=notification.user_id,
            created_at=notification.created_at,
            delivered_at=notification.delivered_at,
            attempt_count=notification.attempt_count,
            last_error=notification.last_error,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching status: {str(e)}", extra={"event_id": event_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch status",
        ) from e

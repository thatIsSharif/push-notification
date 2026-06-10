"""
Device management service.
Handles device registration and retrieval.
"""

from datetime import datetime
from sqlalchemy import and_
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from models.database import DeviceToken
from models.schema import DeviceRegisterRequest
from utils.logger import get_logger

logger = get_logger(__name__)


class DeviceService:
    """Service for managing device tokens."""

    def __init__(self, db: Session):
        self.db = db

    def register_device(self, user_id: int, request: DeviceRegisterRequest) -> DeviceToken:
        """
        Register or update a device token for a given user.

        Each device for a user is uniquely identified by (user_id, device_id).
        If the device already exists, its token and metadata are updated.
        """
        now = datetime.utcnow()

        # Check if device_id already exists for this user
        existing = (
            self.db.query(DeviceToken)
            .filter(
                and_(
                    DeviceToken.user_id == user_id,
                    DeviceToken.device_id == request.device_id,
                )
            )
            .first()
        )

        try:
            if existing:
                # Update existing device
                existing.token = request.token
                existing.device_type = request.device_type
                existing.device_name = request.device_name
                existing.app_version = request.app_version
                existing.is_active = True
                existing.last_seen_at = now
                existing.updated_at = now

                logger.info(
                    "Updated device token",
                    extra={
                        "user_id": user_id,
                        "device_id": request.device_id,
                        "device_type": request.device_type,
                    },
                )
            else:
                # Create new device
                device = DeviceToken(
                    user_id=user_id,
                    token=request.token,
                    device_id=request.device_id,
                    device_type=request.device_type,
                    device_name=request.device_name,
                    app_version=request.app_version,
                    is_active=True,
                    registered_at=now,
                    updated_at=now,
                )
                self.db.add(device)
                existing = device

                logger.info(
                    "Registered new device",
                    extra={
                        "user_id": user_id,
                        "device_id": request.device_id,
                        "device_type": request.device_type,
                    },
                )

            self.db.commit()
            self.db.refresh(existing)
            return existing

        except Exception as e:
            self.db.rollback()
            logger.error(
                f"Failed to register device: {str(e)}",
                extra={"user_id": user_id, "device_id": request.device_id},
            )
            raise

    def get_user_devices(self, user_id: int) -> list[DeviceToken]:
        """Get all active devices for a user."""
        return (
            self.db.query(DeviceToken)
            .filter(and_(DeviceToken.user_id == user_id, DeviceToken.is_active == True))
            .all()
        )

    def get_all_active_devices(self) -> list[DeviceToken]:
        """Get all active devices across all users."""
        return self.db.query(DeviceToken).filter(DeviceToken.is_active == True).all()

    def mark_inactive(self, user_id: int, device_id: str) -> bool:
        """Mark a device token as inactive."""
        try:
            device = (
                self.db.query(DeviceToken)
                .filter(
                    and_(
                        DeviceToken.user_id == user_id,
                        DeviceToken.device_id == device_id,
                    )
                )
                .first()
            )

            if device:
                device.is_active = False
                device.updated_at = datetime.utcnow()
                self.db.commit()
                logger.info(
                    "Marked device as inactive",
                    extra={"user_id": user_id, "device_id": device_id},
                )
                return True

            return False

        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to mark device inactive: {str(e)}")
            raise

    def delete_old_tokens(self, days: int = 30) -> int:
        """Delete device tokens not seen in N days."""
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days)

        try:
            deleted = (
                self.db.query(DeviceToken)
                .filter(DeviceToken.last_seen_at < cutoff_date)
                .delete()
            )

            self.db.commit()
            logger.info(f"Deleted {deleted} old device tokens")
            return deleted

        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to delete old tokens: {str(e)}")
            raise

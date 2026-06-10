"""
Device registration routes.
All endpoints require JWT authentication.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from models.schema import (
    DeviceRegisterRequest,
    DeviceRegisterResponse,
    UserDevicesResponse,
    DeviceTokenResponse,
)
from models.database import User
from services.device_service import DeviceService
from db.session import get_db
from utils.logger import get_logger, RequestIdContext
from utils.auth import get_current_user

logger = get_logger(__name__)

router = APIRouter(prefix="/device", tags=["device"])


@router.post("/register", response_model=DeviceRegisterResponse)
async def register_device(
    request: DeviceRegisterRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Register or update a device token for push notifications.

    User identity is derived from the JWT token.
    Requires a unique device_id and device_type (android/ios).
    A single user can register multiple devices.
    """
    request_id = RequestIdContext.generate_id()
    logger.info(
        "Device registration request",
        extra={
            "user_id": current_user.id,
            "device_id": request.device_id,
            "device_type": request.device_type,
            "request_id": request_id,
        },
    )

    try:
        service = DeviceService(db)
        device = service.register_device(current_user.id, request)

        logger.info(
            "Device registration successful",
            extra={
                "user_id": current_user.id,
                "device_id": device.device_id,
                "request_id": request_id,
            },
        )

        return DeviceRegisterResponse(
            device_id=str(device.device_id),
            user_id=int(device.user_id),
            device_type=str(device.device_type),
            status="registered",
            is_active=bool(device.is_active),
            timestamp=datetime.utcnow(),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Device registration failed: {str(e)}",
            extra={"user_id": current_user.id, "request_id": request_id},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register device",
        ) from e


@router.get("/my", response_model=UserDevicesResponse)
async def get_my_devices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all registered devices for the authenticated user."""

    user_id = current_user.id
    logger.info("Fetching devices for user", extra={"user_id": user_id})

    try:
        service = DeviceService(db)
        devices = service.get_user_devices(user_id)

        device_responses = [
            DeviceTokenResponse(
                id=d.id,
                user_id=int(d.user_id),
                device_id=str(d.device_id),
                device_type=str(d.device_type),
                is_active=bool(d.is_active),
                last_seen_at=(
                    d.last_seen_at
                    if isinstance(d.last_seen_at, datetime)
                    else datetime.utcnow()
                ),
                registered_at=(
                    d.registered_at
                    if isinstance(d.registered_at, datetime)
                    else datetime.utcnow()
                ),
            )
            for d in devices
        ]

        return UserDevicesResponse(
            user_id=user_id, devices=device_responses, count=len(device_responses)
        )

    except Exception as e:
        logger.error(f"Failed to fetch devices: {str(e)}", extra={"user_id": user_id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch devices",
        ) from e

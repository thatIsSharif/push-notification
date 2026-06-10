"""
Device registration routes.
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
from services.device_service import DeviceService
from db.session import get_db
from utils.logger import get_logger, RequestIdContext

logger = get_logger(__name__)

router = APIRouter(prefix="/device", tags=["device"])


@router.post("/register", response_model=DeviceRegisterResponse)
async def register_device(
    request: DeviceRegisterRequest, db: Session = Depends(get_db)
):
    """
    Register or update a device token for push notifications.

    This endpoint should be called when:
    - User first logs in to app
    - App receives new Expo token
    - Device settings change
    """
    request_id = RequestIdContext.generate_id()
    logger.info(
        "Device registration request",
        extra={
            "user_id": request.user_id,
            "platform": request.platform,
            "request_id": request_id,
        },
    )

    try:
        service = DeviceService(db)
        device = service.register_device(request)

        logger.info(
            "Device registration successful",
            extra={
                "user_id": request.user_id,
                "device_id": device.id,
                "request_id": request_id,
            },
        )

        return DeviceRegisterResponse(
            device_id=str(device.device_id) if device.device_id is not None else None,
            user_id=str(device.user_id),
            platform=str(device.platform),
            status="registered",
            is_active=bool(device.is_active),
            timestamp=datetime.utcnow(),
        )

    except Exception as e:
        logger.error(
            f"Device registration failed: {str(e)}",
            extra={"user_id": request.user_id, "request_id": request_id},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register device",
        ) from e


@router.get("/user/{user_id}", response_model=UserDevicesResponse)
async def get_user_devices(user_id: str, db: Session = Depends(get_db)):
    """Get all registered devices for a user."""

    logger.info("Fetching devices for user", extra={"user_id": user_id})

    try:
        service = DeviceService(db)
        devices = service.get_user_devices(user_id)

        device_responses = [
            DeviceTokenResponse(
                id=d.id,  # type: ignore[arg-type]
                user_id=str(d.user_id),
                platform=str(d.platform),
                device_id=str(d.device_id) if d.device_id is not None else None,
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

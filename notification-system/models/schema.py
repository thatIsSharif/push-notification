"""
Pydantic schema definitions for request/response validation.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class DeviceTypeEnum(str, Enum):
    """Supported device types."""
    ANDROID = "android"
    IOS = "ios"


class NotificationStatusEnum(str, Enum):
    """Notification lifecycle statuses."""
    REQUESTED = "REQUESTED"
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    RETRYING = "RETRYING"
    DLQ = "DLQ"


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class UserRegisterRequest(BaseModel):
    """Request to register a new user."""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    device_type: Optional[DeviceTypeEnum] = Field(
        DeviceTypeEnum.ANDROID, description="Type of device for push notifications"
    )


class UserLoginRequest(BaseModel):
    """Request to log in."""
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)
    device_type: Optional[DeviceTypeEnum] = Field(
        DeviceTypeEnum.ANDROID, description="Type of device for push notifications"
    )


class UserResponse(BaseModel):
    """Public user information."""
    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Response with JWT token and user info."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# Device Registration
class DeviceRegisterRequest(BaseModel):
    """Request to register a device token."""
    token: str = Field(..., min_length=10, max_length=1024, description="Expo push token")
    device_id: str = Field(..., min_length=1, max_length=255, description="Unique device identifier")
    device_type: DeviceTypeEnum = Field(..., description="Device type (android or ios)")
    device_name: Optional[str] = Field(None, max_length=255)
    app_version: Optional[str] = Field(None, max_length=50)


class DeviceRegisterResponse(BaseModel):
    """Response from device registration."""
    device_id: str
    user_id: int
    device_type: str
    status: str = "registered"
    is_active: bool
    timestamp: datetime


# Notifications
class NotificationRequest(BaseModel):
    """Request to send a notification."""
    title: str = Field(..., min_length=1, max_length=255)
    body: Optional[str] = Field(None, max_length=1000)
    data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    badge: Optional[int] = None
    sound: Optional[str] = None
    priority: Optional[str] = Field(None, pattern="^(high|normal)$")


class AllUsersNotificationRequest(BaseModel):
    """Request to send a notification to all users."""
    title: str = Field(..., min_length=1, max_length=255)
    body: Optional[str] = Field(None, max_length=1000)
    data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    badge: Optional[int] = None
    sound: Optional[str] = None
    priority: Optional[str] = Field(None, pattern="^(high|normal)$")


class AllUsersNotificationResponse(BaseModel):
    """Response from sending a notification to all users."""
    event_ids: list[str]
    status: str
    user_ids: list[int]
    timestamp: datetime
    message: str


class NotificationResponse(BaseModel):
    """Response from notification submission."""
    event_id: str
    status: str
    user_id: int
    timestamp: datetime
    message: str


class NotificationStatusResponse(BaseModel):
    """Response with notification status."""
    event_id: str
    status: NotificationStatusEnum
    user_id: int
    created_at: datetime
    delivered_at: Optional[datetime] = None
    attempt_count: int
    last_error: Optional[str] = None


# Device Response
class DeviceTokenResponse(BaseModel):
    """Device token information."""
    id: int
    user_id: int
    device_id: str
    device_type: str
    is_active: bool
    last_seen_at: datetime
    registered_at: datetime


class UserDevicesResponse(BaseModel):
    """Response with all user devices."""
    user_id: int
    devices: list[DeviceTokenResponse]
    count: int


# Health Check
class HealthCheckResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    timestamp: datetime
    database: str = "unknown"
    aws_sqs: str = "unknown"


# Error Response
class ErrorResponse(BaseModel):
    """Standard error response."""
    error: str
    message: str
    timestamp: datetime
    request_id: Optional[str] = None

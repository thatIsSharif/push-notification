"""
Abstract provider interface for push notifications.
Supports Expo, FCM, APNs, etc.
"""

from abc import ABC, abstractmethod
from typing import List, Any, Optional
from dataclasses import dataclass


@dataclass
class DeviceInfo:
    """Device information for sending notifications."""

    token: str
    platform: str  # android, ios
    device_id: Optional[str] = None


@dataclass
class NotificationPayload:
    """Notification payload to send."""

    title: str
    body: str
    data: Optional[dict[str, Any]] = None
    badge: Optional[int] = None
    sound: Optional[str] = None
    priority: Optional[str] = None  # high, normal


@dataclass
class SendResponse:
    """Response from sending notification."""

    success: bool
    ticket_id: Optional[str] = None
    message: str = ""
    error: Optional[str] = None


class PushProvider(ABC):
    """Abstract base class for push notification providers."""

    @abstractmethod
    async def send(
        self, devices: List[DeviceInfo], payload: NotificationPayload
    ) -> List[SendResponse]:
        """
        Send notification to devices.

        Args:
            devices: List of devices to send to
            payload: Notification payload

        Returns:
            List of SendResponse objects
        """

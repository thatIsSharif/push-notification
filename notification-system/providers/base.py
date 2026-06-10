"""
Abstract provider interface for push notifications.
Supports Expo, FCM, APNs, etc.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class DeviceInfo:
    """Device information for sending notifications."""

    token: str
    platform: str  # android, ios, web
    device_id: Optional[str] = None


@dataclass
class NotificationPayload:
    """Notification payload to send."""

    title: str
    body: str
    data: Optional[Dict[str, Any]] = None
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

    @abstractmethod
    async def get_receipts(self, ticket_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get delivery receipts for notification tickets.

        Args:
            ticket_ids: List of ticket IDs to check

        Returns:
            Dictionary mapping ticket_id to receipt info
        """


class MockProvider(PushProvider):
    """Mock provider for testing."""

    async def send(
        self, devices: List[DeviceInfo], payload: NotificationPayload
    ) -> List[SendResponse]:
        """Mock send - always succeeds."""
        responses = []
        for device in devices:
            responses.append(
                SendResponse(
                    success=True,
                    ticket_id=f"mock_ticket_{device.token[:10]}",
                    message="Mock send successful",
                )
            )
        return responses

    async def get_receipts(self, ticket_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """Mock receipts - all delivered."""
        receipts = {}
        for ticket_id in ticket_ids:
            receipts[ticket_id] = {"status": "ok", "message": "Delivered"}
        return receipts

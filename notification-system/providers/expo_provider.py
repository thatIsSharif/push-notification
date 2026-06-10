"""
Expo Push API provider implementation.
Handles Android, iOS, and Web push through Expo service.
"""

import httpx
import json
from typing import List, Dict, Any, Optional
from datetime import datetime

from providers.base import PushProvider, DeviceInfo, NotificationPayload, SendResponse
from app.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class ExpoProvider(PushProvider):
    """Send push notifications via Expo."""

    def __init__(self, access_token: Optional[str] = None):
        self.api_url = config.EXPO_API_URL
        self.access_token = access_token or config.EXPO_ACCESS_TOKEN
        self.timeout = 30  # seconds

        if not self.access_token:
            logger.warning("EXPO_ACCESS_TOKEN not configured")

    async def send(
        self, devices: List[DeviceInfo], payload: NotificationPayload
    ) -> List[SendResponse]:
        """
        Send notification via Expo Push API.

        Batches up to 100 devices per request.
        Expo internally routes to FCM (Android), APNs (iOS), Web Push.

        Args:
            devices: List of devices to send to
            payload: Notification payload

        Returns:
            List of SendResponse objects
        """
        if not devices:
            logger.warning("No devices to send to")
            return []

        responses = []

        # Batch devices (Expo supports up to 100 per request)
        batch_size = 100
        for i in range(0, len(devices), batch_size):
            batch = devices[i : i + batch_size]
            batch_responses = await self._send_batch(batch, payload)
            responses.extend(batch_responses)

        return responses

    async def _send_batch(
        self, devices: List[DeviceInfo], payload: NotificationPayload
    ) -> List[SendResponse]:
        """Send a batch of notifications."""

        # Build Expo API request
        messages = []
        for device in devices:
            message = self._build_message(device, payload)
            if message:
                messages.append(message)

        if not messages:
            logger.warning("No valid messages to send in batch")
            return []

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.api_url,
                    json=messages,
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Content-Type": "application/json",
                    },
                )

                if response.status_code == 200:
                    return self._parse_response(response.json(), devices)
                else:
                    error_msg = f"HTTP {response.status_code}: {response.text}"
                    logger.error(f"Expo API error: {error_msg}")

                    # Return errors for all devices in batch
                    return [
                        SendResponse(
                            success=False,
                            error=error_msg,
                            message=f"Failed to send to {device.token[:20]}...",
                        )
                        for device in devices
                    ]

        except httpx.TimeoutException as e:
            logger.error(f"Expo API timeout: {str(e)}")
            return [
                SendResponse(
                    success=False, error="Request timeout", message="Expo API timeout"
                )
                for device in devices
            ]

        except Exception as e:
            logger.error(f"Unexpected error calling Expo API: {str(e)}")
            return [
                SendResponse(success=False, error=str(e), message="Unexpected error")
                for device in devices
            ]

    def _build_message(
        self, device: DeviceInfo, payload: NotificationPayload
    ) -> Optional[Dict[str, Any]]:
        """Build a single message for Expo API."""

        # Validate token format
        if not device.token.startswith("ExponentPushToken["):
            logger.warning(f"Invalid Expo token format: {device.token[:20]}...")
            return None

        message = {
            "to": device.token,
            "title": payload.title,
            "body": payload.body,
        }

        # Add optional fields
        if payload.data:
            message["data"] = payload.data

        if payload.badge is not None:
            message["badge"] = payload.badge

        if payload.sound:
            message["sound"] = payload.sound

        if payload.priority:
            message["priority"] = payload.priority
        else:
            message["priority"] = "high"  # Default to high

        # Platform-specific settings
        if device.platform == "ios":
            message["_displayInForeground"] = True
        elif device.platform == "android":
            message["channelId"] = "default"

        return message

    def _parse_response(
        self, response_data: Dict[str, Any], devices: List[DeviceInfo]
    ) -> List[SendResponse]:
        """Parse Expo API response."""
        responses = []

        tickets = response_data.get("data", [])
        errors = response_data.get("errors", [])

        # Handle ticket-based responses
        for i, ticket in enumerate(tickets):
            device = devices[i] if i < len(devices) else None

            if not device:
                continue

            if "id" in ticket:
                # Success - ticket ID returned
                responses.append(
                    SendResponse(
                        success=True,
                        ticket_id=ticket["id"],
                        message=f"Sent to {device.platform}",
                    )
                )
            elif "message" in ticket:
                # Error in response
                responses.append(
                    SendResponse(
                        success=False,
                        error=ticket.get("message"),
                        message=f"Failed for {device.token[:20]}...",
                    )
                )

        # Handle request-level errors
        for error in errors:
            responses.append(
                SendResponse(
                    success=False,
                    error=error.get("message"),
                    message="Request-level error",
                )
            )

        return responses

    async def get_receipts(self, ticket_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get delivery receipts from Expo.

        Polls Expo API for ticket status.
        """
        if not ticket_ids:
            return {}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.api_url.replace("/send", "/getReceipts"),
                    json={"ids": ticket_ids},
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Content-Type": "application/json",
                    },
                )

                if response.status_code == 200:
                    receipts_data = response.json()
                    return receipts_data.get("data", {})
                else:
                    logger.error(f"Failed to get receipts: HTTP {response.status_code}")
                    return {}

        except Exception as e:
            logger.error(f"Error getting receipts: {str(e)}")
            return {}

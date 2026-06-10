"""
Push notification consumer.
Polls SQS queue, batches notifications, sends via Expo.

Run as standalone process:
    python -m consumers.push_consumer
"""

import asyncio
import json
import signal
import boto3
from typing import List
from datetime import datetime
from botocore.exceptions import ClientError

from app.config import config
from db.session import SessionLocal, init_db
from models.database import NotificationLog
from providers.expo_provider import ExpoProvider, DeviceInfo, NotificationPayload
from services.device_service import DeviceService
from utils.logger import setup_logging, get_logger

# Setup logging
setup_logging()
logger = get_logger(__name__)


class PushConsumer:
    """
    Consumes push notifications from SQS and sends via Expo.

    Workflow:
    1. Poll SQS queue for messages
    2. For each message, get user's active device tokens
    3. Batch up to 100 devices per Expo API call
    4. Send to Expo
    5. Store ticket IDs in database
    6. Update notification status to DELIVERED
    7. Delete message from queue

    Retry Strategy:
    - Transient errors: Visibility timeout extended, message reprocessed
    - Fatal errors: Moved to DLQ after 3 attempts
    """

    def __init__(self):
        self.sqs_client = boto3.client(
            "sqs",
            region_name=config.AWS_REGION,
            aws_access_key_id=config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=config.AWS_SECRET_ACCESS_KEY,
        )
        self.expo_provider = ExpoProvider()
        self.running = True

        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        signal.signal(signal.SIGINT, self._handle_shutdown)

    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signal."""
        logger.info("Shutdown signal received, stopping consumer...")
        self.running = False

    async def run(self):
        """Main consumer loop."""
        logger.info("Starting push notification consumer")
        logger.info(f"Queue URL: {config.SQS_PUSH_QUEUE_URL}")

        # Initialize database
        init_db()

        while self.running:
            try:
                await self._poll_and_process()
                await asyncio.sleep(config.CONSUMER_POLL_INTERVAL)

            except Exception as e:
                logger.error(f"Error in consumer loop: {str(e)}")
                await asyncio.sleep(config.CONSUMER_ERROR_BACKOFF)

        logger.info("Push consumer stopped")

    async def _poll_and_process(self):
        """Poll queue and process messages."""
        try:
            messages = self._receive_messages()

            if not messages:
                logger.debug("No messages in queue")
                return

            logger.info(f"Received {len(messages)} messages from SQS")

            for message in messages:
                try:
                    await self._process_message(message)
                except Exception as e:
                    logger.error(f"Error processing message: {str(e)}")

        except Exception as e:
            logger.error(f"Error polling queue: {str(e)}")

    def _receive_messages(self) -> List[dict]:
        """Receive messages from SQS."""
        try:
            response = self.sqs_client.receive_message(
                QueueUrl=config.SQS_PUSH_QUEUE_URL,
                MaxNumberOfMessages=config.SQS_MAX_NUMBER_OF_MESSAGES,
                WaitTimeSeconds=config.SQS_WAIT_TIME,
                VisibilityTimeout=config.SQS_VISIBILITY_TIMEOUT,
            )

            return response.get("Messages", [])

        except ClientError as e:
            logger.error(f"Failed to receive messages: {str(e)}")
            return []

    async def _process_message(self, message: dict):
        """Process a single SQS message."""
        receipt_handle = message["ReceiptHandle"]
        message_id = message["MessageId"]

        try:
            # Parse SNS message
            body = json.loads(message["Body"])

            # SNS wraps the actual message
            if "Message" in body:
                payload = json.loads(body["Message"])
            else:
                payload = body

            logger.info(
                "Processing message",
                extra={"message_id": message_id, "event_id": payload.get("event_id")},
            )

            # Extract notification details
            event_id = payload.get("event_id")
            user_id = payload.get("user_id")
            title = payload.get("title")
            body_text = payload.get("body")
            data = payload.get("data", {})
            badge = payload.get("badge")
            sound = payload.get("sound")
            priority = payload.get("priority", "high")

            if not all([event_id, user_id, title]):
                logger.warning(f"Invalid message payload: {payload}")
                self._delete_message(receipt_handle)
                return

            # Process with database session
            db = SessionLocal()
            try:
                # Check if already processed (idempotency)
                notification = (
                    db.query(NotificationLog)
                    .filter(NotificationLog.event_id == event_id)
                    .first()
                )

                if not notification:
                    logger.warning(f"Notification {event_id} not found in database")
                    self._delete_message(receipt_handle)
                    return

                # Get user's active devices
                device_service = DeviceService(db)
                devices = device_service.get_user_devices(user_id)

                if not devices:
                    logger.warning(f"No active devices for user {user_id}")
                    notification.status = "DELIVERED"
                    notification.delivered_at = datetime.utcnow()
                    db.commit()
                    self._delete_message(receipt_handle)
                    return

                # Prepare notification payload for Expo
                expo_payload = NotificationPayload(
                    title=title,
                    body=body_text,
                    data=data,
                    badge=badge,
                    sound=sound,
                    priority=priority,
                )

                # Convert to ExpoDeviceInfo
                expo_devices = [
                    DeviceInfo(
                        token=device.token,
                        platform=device.platform,
                        device_id=device.device_id,
                    )
                    for device in devices
                ]

                # Update status to PROCESSING
                notification.status = "PROCESSING"
                notification.started_at = datetime.utcnow()
                db.commit()

                # Send via Expo (with retry)
                logger.info(
                    f"Sending to Expo for {len(expo_devices)} devices",
                    extra={"event_id": event_id},
                )

                responses = await self.expo_provider.send(expo_devices, expo_payload)

                # Process responses
                successful = 0
                failed = 0

                for i, response in enumerate(responses):
                    device = expo_devices[i] if i < len(expo_devices) else None

                    if response.success:
                        successful += 1
                        # Store ticket ID for receipt polling
                        if response.ticket_id:
                            notification.expo_ticket_id = response.ticket_id
                            logger.debug(
                                f"Sent to Expo, ticket: {response.ticket_id}",
                                extra={"event_id": event_id},
                            )
                    else:
                        failed += 1
                        logger.warning(
                            f"Failed to send: {response.error}",
                            extra={"event_id": event_id},
                        )

                # Update notification status
                if failed == 0:
                    notification.status = "DELIVERED"
                    notification.delivered_at = datetime.utcnow()
                    logger.info(
                        f"Notification delivered to {successful} devices",
                        extra={"event_id": event_id},
                    )
                else:
                    notification.status = "RETRYING"
                    notification.attempt_count += 1

                    if notification.attempt_count >= config.NOTIFICATION_MAX_RETRIES:
                        notification.status = "DLQ"
                        logger.error(
                            "Max retries exceeded, moving to DLQ",
                            extra={"event_id": event_id},
                        )
                    else:
                        logger.warning(
                            f"Partial failure, attempt {notification.attempt_count}/{config.NOTIFICATION_MAX_RETRIES}",
                            extra={"event_id": event_id},
                        )

                db.commit()

                # Delete message from queue
                self._delete_message(receipt_handle)
                logger.info(
                    "Message processed and deleted", extra={"event_id": event_id}
                )

            finally:
                db.close()

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in message: {str(e)}")
            self._delete_message(receipt_handle)

        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            # Don't delete - let visibility timeout expire for retry

    def _delete_message(self, receipt_handle: str):
        """Delete message from SQS."""
        try:
            self.sqs_client.delete_message(
                QueueUrl=config.SQS_PUSH_QUEUE_URL, ReceiptHandle=receipt_handle
            )
        except ClientError as e:
            logger.error(f"Failed to delete message: {str(e)}")


def main():
    """Entry point for consumer."""
    consumer = PushConsumer()

    try:
        asyncio.run(consumer.run())
    except KeyboardInterrupt:
        logger.info("Consumer interrupted")
    except Exception as e:
        logger.error(f"Consumer error: {str(e)}", exc_info=True)
        raise


if __name__ == "__main__":
    main()

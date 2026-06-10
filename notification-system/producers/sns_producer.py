"""
SNS producer for publishing notification events.
Abstracts AWS SNS interaction.
"""

import json
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError

from app.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class SNSProducer:
    """Publishes notification events to an SNS topic."""

    def __init__(self) -> None:
        self.sns_client = boto3.client(
            "sns",
            region_name=config.AWS_REGION,
            aws_access_key_id=config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=config.AWS_SECRET_ACCESS_KEY,
            endpoint_url=config.AWS_ENDPOINT_URL,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def publish_notification(
        self,
        event_id: str,
        user_id: str,
        title: str,
        body: Optional[str],
        data: dict[str, Any],
        **kwargs: Any,
    ) -> bool:
        """
        Publish a notification event to SNS.

        Returns True if published successfully, False otherwise.
        """
        message: dict[str, Any] = {
            "event_id": event_id,
            "user_id": user_id,
            "title": title,
            "body": body,
            "data": data,
            **kwargs,
        }

        try:
            response = self.sns_client.publish(
                TopicArn=config.SNS_TOPIC_ARN,
                Message=json.dumps(message),
                Subject="Notification Event",
                MessageAttributes={
                    "event_type": {
                        "StringValue": "notification",
                        "DataType": "String",
                    },
                    "user_id": {
                        "StringValue": user_id,
                        "DataType": "String",
                    },
                },
            )

            sns_message_id: str = str(response.get("MessageId", ""))
            logger.info(
                "Published notification to SNS",
                extra={"event_id": event_id, "sns_message_id": sns_message_id},
            )
            return True

        except ClientError as exc:
            error_code: str = str(exc.response["Error"]["Code"])
            logger.error(
                "Failed to publish to SNS",
                extra={"event_id": event_id, "error_code": error_code},
            )
            return False

        except Exception:
            logger.exception(
                "Unexpected error publishing to SNS",
                extra={"event_id": event_id},
            )
            return False

    def publish_batch(self, events: list[dict[str, Any]]) -> dict[str, int]:
        """
        Publish multiple notification events sequentially.

        Returns a dict with 'published' and 'failed' counts.
        """
        results: dict[str, int] = {"published": 0, "failed": 0}

        for event in events:
            key = "published" if self.publish_notification(**event) else "failed"
            results[key] += 1

        logger.info(
            "Batch publish complete",
            extra={"published": results["published"], "failed": results["failed"]},
        )
        return results

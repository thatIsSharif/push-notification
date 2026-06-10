"""
SQS producer for publishing notification events directly to SQS.
Replaces the previous SNS → SQS fan-out since there is only a single consumer.
"""

import json
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError

from app.config import config
from utils.logger import get_logger

logger = get_logger(__name__)


class SQSProducer:
    """Publishes notification events directly to an SQS queue."""

    def __init__(self) -> None:
        self.sqs_client = boto3.client(
            "sqs",
            region_name=config.AWS_REGION,
            aws_access_key_id=config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=config.AWS_SECRET_ACCESS_KEY,
            endpoint_url=config.AWS_ENDPOINT_URL,
        )

    def publish_notification(
        self,
        event_id: str,
        user_id: int,
        title: str,
        body: Optional[str],
        data: dict[str, Any],
        **kwargs: Any,
    ) -> bool:
        """
        Publish a notification event directly to SQS.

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
            response = self.sqs_client.send_message(
                QueueUrl=config.SQS_PUSH_QUEUE_URL,
                MessageBody=json.dumps(message),
                MessageAttributes={
                    "event_type": {
                        "StringValue": "notification",
                        "DataType": "String",
                    },
                    "user_id": {
                        "StringValue": str(user_id),
                        "DataType": "String",
                    },
                },
            )

            sqs_message_id: str = str(response.get("MessageId", ""))
            logger.info(
                "Published notification to SQS",
                extra={"event_id": event_id, "sqs_message_id": sqs_message_id},
            )
            return True

        except ClientError as exc:
            error_code: str = str(exc.response["Error"]["Code"])
            logger.error(
                "Failed to publish to SQS",
                extra={"event_id": event_id, "error_code": error_code},
            )
            return False

        except Exception:
            logger.exception(
                "Unexpected error publishing to SQS",
                extra={"event_id": event_id},
            )
            return False

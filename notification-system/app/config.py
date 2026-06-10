"""
Configuration management using environment variables.
Handles all app, database, AWS, and Expo settings.
"""

import os


class Config:
    """Base configuration class with defaults and environment variable overrides."""

    # App
    APP_NAME = "Push Notification System"
    APP_VERSION = "1.0.0"
    DEBUG = os.getenv("DEBUG", "false").lower() == "true"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

    # Database
    DATABASE_URL = os.getenv(
        "DATABASE_URL", "postgresql://postgres:root@localhost:5432/notifications"
    )
    DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "20"))
    DB_MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", "40"))

    # AWS
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

    # SNS
    SNS_TOPIC_ARN = os.getenv(
        "SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:notification-topic"
    )

    # SQS
    SQS_PUSH_QUEUE_URL = os.getenv(
        "SQS_PUSH_QUEUE_URL",
        "https://sqs.us-east-1.amazonaws.com/123456789012/push-queue",
    )
    SQS_ANALYTICS_QUEUE_URL = os.getenv(
        "SQS_ANALYTICS_QUEUE_URL",
        "https://sqs.us-east-1.amazonaws.com/123456789012/analytics-queue",
    )
    SQS_VISIBILITY_TIMEOUT = int(os.getenv("SQS_VISIBILITY_TIMEOUT", "300"))
    SQS_WAIT_TIME = int(os.getenv("SQS_WAIT_TIME", "20"))
    SQS_MAX_NUMBER_OF_MESSAGES = int(os.getenv("SQS_MAX_NUMBER_OF_MESSAGES", "10"))

    # Expo
    EXPO_API_URL = os.getenv("EXPO_API_URL", "https://exp.host/--/api/v2/push/send")
    EXPO_ACCESS_TOKEN = os.getenv("EXPO_ACCESS_TOKEN", "")
    AWS_ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL", "http://localhost:4566")

    # Notification Settings
    NOTIFICATION_BATCH_SIZE = int(os.getenv("NOTIFICATION_BATCH_SIZE", "100"))
    NOTIFICATION_MAX_RETRIES = int(os.getenv("NOTIFICATION_MAX_RETRIES", "3"))
    NOTIFICATION_RETRY_BACKOFF = int(
        os.getenv("NOTIFICATION_RETRY_BACKOFF", "5")
    )  # seconds

    # Receipt Polling (for Expo ticket status)
    RECEIPT_POLL_INTERVAL = int(os.getenv("RECEIPT_POLL_INTERVAL", "300"))  # 5 minutes
    RECEIPT_POLL_TIMEOUT = int(os.getenv("RECEIPT_POLL_TIMEOUT", "3600"))  # 1 hour

    # Consumer Settings
    CONSUMER_POLL_INTERVAL = int(os.getenv("CONSUMER_POLL_INTERVAL", "5"))  # seconds
    CONSUMER_ERROR_BACKOFF = int(os.getenv("CONSUMER_ERROR_BACKOFF", "30"))  # seconds

    # Logging & Observability
    LOG_FORMAT = os.getenv("LOG_FORMAT", "json")  # json or plain
    SENTRY_DSN = os.getenv("SENTRY_DSN", "")


class DevelopmentConfig(Config):
    """Development configuration with defaults suitable for local development."""

    DEBUG = True
    LOG_LEVEL = "DEBUG"
    EXPO_API_URL = "https://exp.host/--/api/v2/push/send"


class TestingConfig(Config):
    """Testing configuration with in-memory database and mock services for fast, isolated tests."""

    DATABASE_URL = "sqlite:///:memory:"
    DEBUG = True
    LOG_LEVEL = "DEBUG"


class ProductionConfig(Config):
    """Production configuration with secure defaults and optimizations for performance and reliability."""

    DEBUG = False
    LOG_LEVEL = "INFO"


def get_config() -> Config:
    """Get configuration based on environment."""
    env = os.getenv("ENVIRONMENT", "development").lower()

    if env == "testing":
        return TestingConfig()
    elif env == "production":
        return ProductionConfig()
    else:
        return DevelopmentConfig()


config = get_config()

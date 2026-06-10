# Push Notification System

A **push notification backend** built with FastAPI, JWT authentication, AWS SQS, and Expo Push API. Supports Android and iOS notifications with multi-device support.

## ✨ Key Features

- **JWT Authentication**: User registration and login with secure token-based auth
- **Multi-Device Support**: Users can register multiple devices; notifications delivered to all active devices
- **Async Processing**: FastAPI publishes to SQS; independent consumer processes asynchronously
- **Multi-Platform**: Supports Android (FCM) and iOS (APNs) push via Expo
- **Dead Letter Queue**: Failed messages automatically routed after max retries
- **Structured Logging**: JSON logs for easy aggregation and debugging

## 🏗️ Architecture

```
FastAPI (HTTP) → SQS → Push Consumer → Expo → FCM/APNs
```

The messaging layer uses **direct SQS integration** (no SNS fan-out) since there is only a single consumer.

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- PostgreSQL 12+
- AWS Account (SQS, IAM)
- Expo Access Token

### 1. Clone & Setup

```bash
cd notification-system
cp .env.example .env
# Edit .env with your AWS credentials, JWT secret key, and Expo token
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Setup AWS Infrastructure

Follow the detailed guide in [AWS_SETUP.md](./AWS_SETUP.md):

```bash
# Create SQS queues
aws sqs create-queue --queue-name push-queue
aws sqs create-queue --queue-name push-dlq
```

### 4. Initialize Database

```bash
# PostgreSQL
createdb notifications

# Run migrations (auto-created by SQLAlchemy)
python -c "from db.session import init_db; init_db()"
```

### 5. Run Services

**Terminal 1 - FastAPI Server:**
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Push Consumer:**
```bash
python -m consumers.push_consumer
```

### 6. Test It

**Register a User:**
```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "securepassword"
  }'
```

**Login:**
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "securepassword"
  }'
```

**Register a Device (authenticated):**
```bash
curl -X POST http://localhost:8000/device/register \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-token>" \
  -d '{
    "token": "ExponentPushToken[your-token-here]",
    "device_id": "my-phone-01",
    "device_type": "android"
  }'
```

**Send Notification (authenticated):**
```bash
curl -X POST http://localhost:8000/notify \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-token>" \
  -d '{
    "title": "Hello!",
    "body": "This is a test notification",
    "data": {"action": "open_app"}
  }'
```

## 📁 Project Structure

```
notification-system/
├── app/
│   ├── config.py              # Configuration (env vars)
│   ├── main.py                # FastAPI app entry
│   └── routers/
│       ├── auth.py            # Registration and login endpoints
│       ├── device.py          # Device registration endpoints
│       └── notification.py    # Notification endpoints
│
├── services/
│   ├── device_service.py      # Device token management
│   └── notification_service.py # Notification business logic
│
├── providers/
│   ├── base.py                # Abstract provider interface
│   └── expo_provider.py       # Expo implementation
│
├── models/
│   ├── database.py            # SQLAlchemy ORM models
│   └── schema.py              # Pydantic request/response models
│
├── db/
│   └── session.py             # Database connection & sessions
│
├── producers/
│   └── sqs_producer.py        # Direct SQS message publisher
│
├── consumers/
│   └── push_consumer.py       # Main notification consumer
│
├── utils/
│   ├── auth.py                # JWT authentication utilities
│   └── logger.py              # Structured JSON logging
│
├── requirements.txt
├── .env.example
├── AWS_SETUP.md               # AWS infrastructure setup
└── README.md
```

## 🔄 Notification Lifecycle

```
REQUESTED → QUEUED → PROCESSING → DELIVERED ✓
                          ↓
                     RETRYING → DLQ
                          ↓
                       FAILED ✗
```

**Key State Transitions:**
- **REQUESTED**: User calls POST /notify
- **QUEUED**: Message in SQS, waiting for consumer
- **PROCESSING**: Consumer fetching devices and sending to Expo
- **DELIVERED**: Successfully sent to Expo (ticket ID received)
- **RETRYING**: Transient failure, will retry
- **FAILED**: Max retries exceeded, moved to DLQ
- **DLQ**: Dead letter queue, requires manual investigation

## 🔌 API Endpoints

### Authentication

**POST** `/auth/register`

Register a new user.

```json
{
  "username": "testuser",
  "email": "test@example.com",
  "password": "securepassword",
  "device_type": "android"
}
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "username": "testuser",
    "email": "test@example.com",
    "is_active": true,
    "created_at": "2024-01-15T10:30:00Z"
  }
}
```

**POST** `/auth/login`

Authenticate and receive a JWT token.

```json
{
  "username": "testuser",
  "password": "securepassword",
  "device_type": "android"
}
```

### Device Registration

**POST** `/device/register` (Authenticated)

Register a device for push notifications. User identity is derived from the JWT token.

```json
{
  "token": "ExponentPushToken[xxxxx]",
  "device_id": "my-phone-01",
  "device_type": "android",
  "device_name": "Pixel 7",
  "app_version": "1.0.0"
}
```

Response:
```json
{
  "device_id": "my-phone-01",
  "user_id": 1,
  "device_type": "android",
  "status": "registered",
  "is_active": true,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Get My Devices

**GET** `/device/my` (Authenticated)

Get all registered devices for the authenticated user.

Response:
```json
{
  "user_id": 1,
  "devices": [
    {
      "id": 1,
      "user_id": 1,
      "device_id": "my-phone-01",
      "device_type": "android",
      "is_active": true,
      "last_seen_at": "2024-01-15T10:30:00Z",
      "registered_at": "2024-01-14T15:20:00Z"
    }
  ],
  "count": 1
}
```

### Send Notification

**POST** `/notify` (Authenticated)

Send a notification to the authenticated user (async, queued). Delivered to all active devices.

```json
{
  "title": "Order Shipped",
  "body": "Your order #456 is on the way",
  "data": {
    "order_id": "456",
    "action": "navigate_to_order"
  },
  "badge": 1,
  "sound": "default",
  "priority": "high"
}
```

Response:
```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "REQUESTED",
  "user_id": 1,
  "timestamp": "2024-01-15T10:30:00Z",
  "message": "Notification queued for delivery"
}
```

### Check Notification Status

**GET** `/notify/status/{event_id}` (Authenticated)

Check the current status of a notification (own notifications only).

Response:
```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "DELIVERED",
  "user_id": 1,
  "created_at": "2024-01-15T10:30:00Z",
  "delivered_at": "2024-01-15T10:30:05Z",
  "attempt_count": 1,
  "last_error": null
}
```

### Health Check

**GET** `/health`

System health status.

Response:
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2024-01-15T10:30:00Z",
  "database": "connected",
  "aws_sqs": "ready"
}
```

## 🗄️ Database Schema

### users

Stores registered users.

| Column | Type | Notes |
|--------|------|-------|
| id | BIGSERIAL | PRIMARY KEY |
| username | VARCHAR(255) | UNIQUE, indexed |
| email | VARCHAR(255) | UNIQUE, indexed |
| password_hash | VARCHAR(255) | bcrypt hash |
| is_active | BOOLEAN | Active flag |
| created_at | TIMESTAMP | Creation time |
| updated_at | TIMESTAMP | Last update |

### device_tokens

Stores device tokens for push notifications. Supports multiple devices per user.

| Column | Type | Index | Notes |
|--------|------|-------|-------|
| id | BIGSERIAL | PRIMARY KEY | |
| user_id | INTEGER | Yes | FK to users.id |
| token | VARCHAR(1024) | | Expo push token |
| device_id | VARCHAR(255) | | Unique per user |
| device_type | VARCHAR(50) | | android or ios |
| device_name | VARCHAR(255) | | Device name |
| app_version | VARCHAR(50) | | App version |
| is_active | BOOLEAN | Yes | Active flag |
| last_seen_at | TIMESTAMP | | Last activity |
| registered_at | TIMESTAMP | | Registration time |
| updated_at | TIMESTAMP | | Last update |

**Constraint:** `UNIQUE(user_id, device_id)`

### notification_log

Tracks all notification lifecycle events.

| Column | Type | Notes |
|--------|------|-------|
| id | BIGSERIAL | PRIMARY KEY |
| event_id | VARCHAR(36) | UNIQUE, UUID |
| user_id | INTEGER | FK to users.id |
| title | VARCHAR(255) | Notification title |
| body | TEXT | Notification body |
| data | JSONB | Additional data |
| status | VARCHAR(50) | Current status |
| expo_ticket_id | VARCHAR(255) | Expo ticket ID |
| attempt_count | INT | Retry attempts |
| last_error | TEXT | Last error message |
| created_at | TIMESTAMP | Creation time |
| delivered_at | TIMESTAMP | Delivery time |

## ⚙️ Configuration

All configuration is environment-based. See `.env.example` for all options.

**Critical Settings:**

```env
# JWT
JWT_SECRET_KEY=change-this-to-a-secure-random-key

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/notifications

# AWS
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=xxx
AWS_SECRET_ACCESS_KEY=xxx
SQS_PUSH_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789012/push-queue

# Expo
EXPO_ACCESS_TOKEN=xxx

# Notifications
NOTIFICATION_BATCH_SIZE=100
NOTIFICATION_MAX_RETRIES=3
```

## 📊 Monitoring

### Logging

Structured JSON logging for easy aggregation:

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "INFO",
  "message": "Notification delivered",
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": 1,
  "module": "push_consumer"
}
```

Integrate with CloudWatch, DataDog, or Splunk for centralized logging.

### Alerting

Set alerts for:

- DLQ message count > 10
- API p99 latency > 500ms
- Consumer processing delay > 5 minutes
- Database connection pool exhaustion
- Expo API error rate > 5%

## 🔐 Security Considerations

1. **Environment Variables**: Never commit `.env` to git
2. **JWT Secret**: Use a strong, random secret key in production
3. **IAM Permissions**: Use least-privilege IAM policy
4. **Database**: Use connection pooling and parameterized queries (SQLAlchemy handles this)
5. **CORS**: Configure based on client domains
6. **Password Storage**: Passwords hashed with bcrypt
7. **Validation**: All inputs validated with Pydantic

## 🚀 Deployment

### Docker

The included Dockerfile and docker-compose.yml run the full stack locally with LocalStack.

```bash
docker-compose up -d
```

### Kubernetes

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: notification-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: notification-api
  template:
    metadata:
      labels:
        app: notification-api
    spec:
      containers:
      - name: api
        image: notification-system:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: notification-secrets
              key: database-url
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 30
```

### AWS ECS

Deploy FastAPI and consumers as separate ECS services:

- **FastAPI Service**: 3-10 tasks (auto-scale on CPU)
- **Push Consumer**: 2-10 tasks (auto-scale on SQS queue depth)

Use CloudFormation or Terraform for infrastructure as code.

## 🐛 Troubleshooting

### Messages stuck in SQS

Check consumer logs:
```bash
tail -f logs/push_consumer.log | grep ERROR
```

Common issues:
- Expo token invalid
- Database connection pool exhausted
- Network connectivity to Expo API

### High DLQ count

Messages moved to DLQ after 3 retries. Check:
- Expo API status and rate limits
- Database performance
- Network connectivity
- Device token validity

### Consumer lag increasing

Consumer can't keep up with queue. Solutions:
- Increase number of consumer instances
- Optimize database queries
- Reduce `NOTIFICATION_BATCH_SIZE` for faster processing

## 📚 References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [AWS SQS Documentation](https://docs.aws.amazon.com/sqs/)
- [Expo Push API](https://docs.expo.dev/push-notifications/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)

---

# Push Notification System

A **scalable push notification backend** built with FastAPI, AWS SNS/SQS, and Expo Push API. Supports Android, iOS, and Web notifications with strong guarantees around delivery and idempotency.

## ✨ Key Features

- **Event-Driven Architecture**: FastAPI publishes to SNS, independent consumers process asynchronously
- **Scalable Components**: Each consumer scales independently based on workload
- **Multi-Platform**: Supports Android (FCM), iOS (APNs), and Web push via Expo
- **At-Least-Once Delivery**: Idempotency keys prevent duplicate notifications
- **Dead Letter Queue**: Failed messages automatically routed after max retries
- **Structured Logging**: JSON logs for easy aggregation and debugging
- **Retry Logic**: Exponential backoff with configurable max attempts

## 🏗️ Architecture

```
FastAPI (HTTP) → SNS → SQS → Push Consumer → Expo → FCM/APNs/Web Push
                      ↓
                    Analytics Queue → Analytics Consumer → Database
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- PostgreSQL 12+
- AWS Account (SNS, SQS, IAM)
- Expo Access Token

### 1. Clone & Setup

```bash
cd notification-system
cp .env.example .env
# Edit .env with your AWS credentials and Expo token
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Setup AWS Infrastructure

Follow the detailed guide in [AWS_SETUP.md](./AWS_SETUP.md):

```bash
# Create SNS topic
aws sns create-topic --name notification-topic

# Create SQS queues
aws sqs create-queue --queue-name push-queue
aws sqs create-queue --queue-name analytics-queue
# ... (see AWS_SETUP.md for full setup)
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

**Register a Device:**
```bash
curl -X POST http://localhost:8000/device/register \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_123",
    "token": "ExponentPushToken[your-token-here]",
    "platform": "android"
  }'
```

**Send Notification:**
```bash
curl -X POST http://localhost:8000/notify \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_123",
    "title": "Hello!",
    "body": "This is a test notification",
    "data": {"action": "open_app"}
  }'
```

**Check Status:**
```bash
curl http://localhost:8000/notify/status/evt_<event_id>
```

## 📁 Project Structure

```
notification-system/
├── app/
│   ├── config.py              # Configuration (env vars)
│   ├── main.py                # FastAPI app entry
│   └── routers/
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
│   ├── session.py             # Database connection & sessions
│   └── migrations/            # SQL migrations (if needed)
│
├── producers/
│   └── sns_producer.py        # SNS message publisher
│
├── consumers/
│   ├── push_consumer.py       # Main notification consumer
│   └── (analytics_consumer.py) # For future expansion
│
├── utils/
│   ├── logger.py              # Structured JSON logging
│   └── retry.py               # Retry logic with backoff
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

### Device Registration

**POST** `/device/register`

Register a device token for a user.

```json
{
  "user_id": "user_123",
  "token": "ExponentPushToken[xxxxx]",
  "platform": "android",
  "device_id": "device_uuid",
  "app_version": "1.0.0"
}
```

Response:
```json
{
  "device_id": "device_uuid",
  "user_id": "user_123",
  "platform": "android",
  "status": "registered",
  "is_active": true,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Get User Devices

**GET** `/device/user/{user_id}`

Get all registered devices for a user.

Response:
```json
{
  "user_id": "user_123",
  "devices": [
    {
      "id": 1,
      "user_id": "user_123",
      "platform": "android",
      "device_id": "device_uuid",
      "is_active": true,
      "last_seen_at": "2024-01-15T10:30:00Z",
      "registered_at": "2024-01-14T15:20:00Z"
    }
  ],
  "count": 1
}
```

### Send Notification

**POST** `/notify`

Send a notification to a user (async, queued).

```json
{
  "user_id": "user_123",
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
  "event_id": "evt_550e8400e29b41d4a716446655440000",
  "status": "REQUESTED",
  "user_id": "user_123",
  "timestamp": "2024-01-15T10:30:00Z",
  "message": "Notification queued for delivery"
}
```

### Check Notification Status

**GET** `/notify/status/{event_id}`

Check the current status of a notification.

Response:
```json
{
  "event_id": "evt_550e8400e29b41d4a716446655440000",
  "status": "DELIVERED",
  "user_id": "user_123",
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

### device_tokens

Stores device tokens for push notifications.

| Column | Type | Index | Notes |
|--------|------|-------|-------|
| id | BIGSERIAL | PRIMARY KEY | |
| user_id | VARCHAR(255) | Yes | User identifier |
| token | VARCHAR(1024) | | Expo token |
| platform | VARCHAR(50) | Yes | android, ios, web |
| device_id | VARCHAR(255) | | Device identifier |
| device_name | VARCHAR(255) | | Device name |
| app_version | VARCHAR(50) | | App version |
| is_active | BOOLEAN | Yes | Active flag |
| last_seen_at | TIMESTAMP | | Last activity |
| registered_at | TIMESTAMP | | Registration time |
| updated_at | TIMESTAMP | | Last update |

**Constraint:** `UNIQUE(user_id, token)`

### notification_log

Tracks all notification lifecycle events.

| Column | Type | Notes |
|--------|------|-------|
| id | BIGSERIAL | PRIMARY KEY |
| event_id | VARCHAR(36) | UNIQUE, UUID |
| user_id | VARCHAR(255) | Target user |
| title | VARCHAR(255) | Notification title |
| body | TEXT | Notification body |
| data | JSONB | Additional data |
| status | VARCHAR(50) | Current status |
| expo_ticket_id | VARCHAR(255) | Expo ticket ID |
| attempt_count | INT | Retry attempts |
| last_error | TEXT | Last error message |
| created_at | TIMESTAMP | Creation time |
| delivered_at | TIMESTAMP | Delivery time |

### notification_receipts

Stores Expo delivery confirmations.

| Column | Type | Notes |
|--------|------|-------|
| id | BIGSERIAL | PRIMARY KEY |
| event_id | VARCHAR(36) | Related event |
| expo_ticket_id | VARCHAR(255) | UNIQUE, Expo ticket |
| user_id | VARCHAR(255) | Target user |
| status | VARCHAR(50) | ok, error, delivered |
| details | JSONB | Receipt details |
| received_at | TIMESTAMP | Receipt time |

## ⚙️ Configuration

All configuration is environment-based. See `.env.example` for all options.

**Critical Settings:**

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/notifications

# AWS
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=xxx
AWS_SECRET_ACCESS_KEY=xxx
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:123456789012:notification-topic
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
  "event_id": "evt_550e8400e29b41d4a716446655440000",
  "user_id": "user_123",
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
2. **IAM Permissions**: Use least-privilege IAM policy
3. **Database**: Use connection pooling and parameterized queries (SQLAlchemy handles this)
4. **CORS**: Configure based on client domains
5. **Rate Limiting**: Implement at API gateway level (future)
6. **Validation**: All inputs validated with Pydantic

## 🚀 Deployment

### Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t notification-system .
docker run -p 8000:8000 --env-file .env notification-system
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
        # ... more env vars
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
- **Analytics Consumer**: 1-3 tasks

Use CloudFormation or Terraform for infrastructure as code.

## 🐛 Troubleshooting

### Messages stuck in SQS

Check consumer logs:
```bash
tail -f logs/push_consumer.log | grep ERROR
```

Common issues:
- Expo token invalid (device_id not found in app)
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

## 🖥️ Frontend (Web Dashboard)

A Next.js 15 web dashboard for sending and broadcasting push notifications.

### Tech Stack

- **Next.js 16** with App Router
- **React 19**
- **TypeScript**
- **Tailwind CSS v4**
- **No authentication** (works with the backend as-is)

### Quick Start

```bash
cd frontend
cp .env.example .env.local
# Edit .env.local with your backend URL
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_BACKEND_URL` | `http://localhost:8000` | Backend API base URL |

### Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx     # Root layout
│   │   ├── page.tsx       # Dashboard with tab navigation
│   │   └── globals.css    # Tailwind imports
│   ├── components/
│   │   ├── SendNotification.tsx      # Single-user notification form
│   │   ├── BroadcastNotification.tsx # Broadcast notification form
│   │   └── ResponseViewer.tsx        # API response & payload viewer
│   └── lib/
│       └── api.ts         # API client (fetch-based)
├── .env.example
├── .env.local
├── package.json
└── tsconfig.json
```

### Screenshots

> Add screenshots here showing:
> 1. **Send Notification** — Form with User ID, Title, Body, and Data fields
> 2. **Broadcast Notification** — Form with Title, Body, and Data fields
> 3. **API Response** — Success/failure status and event IDs displayed

## 📚 References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [AWS SNS/SQS Documentation](https://docs.aws.amazon.com/sns/)
- [Expo Push API](https://docs.expo.dev/push-notifications/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)

---

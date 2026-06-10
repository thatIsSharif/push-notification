# Quick Reference Card

**What is this?** A push notification backend.

**How does it work?**
1. API receives notification request
2. Publishes to AWS SNS
3. SNS fans out to SQS queues
4. Consumer polls SQS
5. Sends to Expo (handles Android, iOS, Web)
6. Devices receive notification

**Stack:**
- Backend: FastAPI (Python)
- Queue: AWS SNS + SQS
- Database: PostgreSQL
- Push Service: Expo Push API

---

## 🚀 Getting Started (5 Minutes)

```bash
# 1. Setup
cd notification-system
cp .env.example .env

# 2. Run with Docker
docker-compose up

# 3. Test API
curl http://localhost:8000/docs

# 4. Register device
curl -X POST http://localhost:8000/device/register \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user1",
    "token": "ExponentPushToken[xxx]",
    "platform": "android"
  }'

# 5. Send notification
curl -X POST http://localhost:8000/notify \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user1",
    "title": "Hello!",
    "body": "Test notification"
  }'
```

---

## 🔧 Configuration

Essential environment variables:

```env
# Database (required)
DATABASE_URL=postgresql://user:pass@localhost/notifications

# Expo (required for real notifications)
EXPO_ACCESS_TOKEN=your_token_here

# AWS (required for production)
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:xxx:notification-topic
SQS_PUSH_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/xxx/push-queue
```

---

## 🎯 Key Endpoints

```
POST /device/register
  Register device token for a user

POST /notify
  Send notification (async, returns event_id)

GET /notify/status/{event_id}
  Check notification status

GET /health
  Health check

GET /docs
  Interactive API documentation (Swagger)
```

---

## 🗄️ Database Tables

| Table | Purpose | Key Column |
|-------|---------|-----------|
| device_tokens | User devices | user_id, token |
| notification_log | All notifications | event_id |
| notification_receipts | Delivery confirmations | expo_ticket_id |
| analytics_events | Engagement tracking | event_id |

---

## 📊 Notification States

```
REQUESTED
  ↓
QUEUED
  ↓
PROCESSING
  ↓
DELIVERED ✓ (Success)
OR
RETRYING → DLQ (Max retries exceeded)
OR
FAILED ✗ (Error)
```

---

## 🛠️ Common Tasks

### Run API locally
```bash
python -m uvicorn app.main:app --reload
```

### Run consumer locally
```bash
python -m consumers.push_consumer
```

### Check database
```bash
psql postgresql://user:pass@localhost/notifications
SELECT * FROM notification_log;
```

### View logs
```bash
docker logs notification_api
docker logs notification_push_consumer
```

### Clear everything
```bash
docker-compose down -v
```

---

## ⚠️ Common Issues

| Issue | Solution |
|-------|----------|
| "Connection refused" | Is database running? `docker-compose up` |
| "Invalid token" | Use a real Expo token, not placeholder |
| "SQS not found" | Set AWS credentials in .env |
| "No devices" | Register a device first with POST /device/register |
| Messages in DLQ | Check consumer logs, review error message |

---

## 📦 Project Contents

```
notification-system/
├── app/                 # FastAPI application
├── models/              # Database & API schemas
├── services/            # Business logic
├── providers/           # Push provider abstraction
├── producers/           # SNS publisher
├── consumers/           # Queue consumer (standalone)
├── db/                  # Database connection
├── utils/               # Logging, retry logic
├── requirements.txt     # Python dependencies
├── .env.example         # Configuration template
├── Dockerfile           # Container image
├── docker-compose.yml   # Local dev environment
└── [Documentation files]
```

---

## 🎓 Architecture Overview

```
┌─────────────┐
│  Mobile App │─── POST /notify
└─────────────┘
       │
       ▼
┌─────────────────┐
│  FastAPI (API)  │── SNS Publish
└─────────────────┘
       │
       ▼
    ┌─SNS─┐
    │Topic│
    └─────┘
      │   
   ┌─-┘   
   ▼       
 SQS  
(Push)
   │
   ▼
┌────────────┐
│ Consumer   │── Expo API
└────────────┘
   │
   ▼
┌──────────────────┐
│ Expo Service     │
│ FCM/APNs/WebPush │
└──────────────────┘
   │
   ▼
[Device: Android/iOS/Web]
```

---

## 📊 Key Concepts

**Event-Driven**: Push work to queues, process asynchronously

**Idempotency**: Same event won't be processed twice (UUID-based)

**Retry Logic**: Automatic retry with exponential backoff (1s, 2s, 4s...)

**DLQ**: Failed messages after max retries go to Dead Letter Queue

**Fan-Out**: One SNS topic sends to multiple SQS queues (push + analytics)

**Batching**: Up to 100 devices sent in single Expo API call

---

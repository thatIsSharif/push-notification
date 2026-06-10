# Push Notification System - AWS Setup Guide

## Prerequisites

- AWS Account with permissions to create SNS, SQS, IAM roles
- AWS CLI configured with appropriate credentials
- Region: us-east-1 (adjust as needed)
- Account ID: Replace `123456789012` with your actual AWS Account ID

---

## Step 1: Skip (Direct SQS)

```bash
# Create the main notification topic
aws sns create-topic \
  --name notification-topic \
  --region us-east-1
```

**Expected Output:**
```json
{
  "TopicArn": "arn:aws:sns:us-east-1:123456789012:notification-topic"
}
```

Save this ARN for later use.

---

## Step 2: Create SQS Queues

### 2.1 Create Push Queue

```bash
aws sqs create-queue \
  --queue-name push-queue \
  --attributes '{
    "VisibilityTimeout": "300",
    "MessageRetentionPeriod": "86400",
    "ReceiveMessageWaitTimeSeconds": "20"
  }' \
  --region us-east-1
```

**Expected Output:**
```json
{
  "QueueUrl": "https://sqs.us-east-1.amazonaws.com/123456789012/push-queue"
}
```

### 2.2 Create Push Dead Letter Queue (DLQ)

```bash
aws sqs create-queue \
  --queue-name push-dlq \
  --attributes '{
    "MessageRetentionPeriod": "604800"
  }' \
  --region us-east-1
```

**Expected Output:**
```json
{
  "QueueUrl": "https://sqs.us-east-1.amazonaws.com/123456789012/push-dlq"
}
```

### 2.3 Create Analytics Queue

```bash
aws sqs create-queue \
  --queue-name analytics-queue \
  --attributes '{
    "VisibilityTimeout": "300",
    "MessageRetentionPeriod": "86400"
  }' \
  --region us-east-1
```

**Expected Output:**
```json
{
  "QueueUrl": "https://sqs.us-east-1.amazonaws.com/123456789012/analytics-queue"
}
```

---

## Step 3: Get Queue ARNs

You'll need the ARNs to configure subscriptions and DLQ policies.

```bash
# Get ARN for push-queue
aws sqs get-queue-attributes \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue \
  --attribute-names QueueArn \
  --region us-east-1
```

**Output Example:**
```json
{
  "Attributes": {
    "QueueArn": "arn:aws:sqs:us-east-1:123456789012:push-queue"
  }
}
```

Repeat for `push-dlq` and `analytics-queue`.

---

## Step 4: Set Up DLQ Redrive Policy

This configures the push queue to automatically move messages to DLQ after 3 failed deliveries.

```bash
aws sqs set-queue-attributes \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue \
  --attributes '{
    "RedrivePolicy": "{\"deadLetterTargetArn\": \"arn:aws:sqs:us-east-1:123456789012:push-dlq\", \"maxReceiveCount\": \"3\"}"
  }' \
  --region us-east-1
```

**Verify:**
```bash
aws sqs get-queue-attributes \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue \
  --attribute-names RedrivePolicy \
  --region us-east-1
```

---

## Step 5: Subscribe Queues to SNS Topic

### 5.1 Subscribe Push Queue

```bash
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:123456789012:notification-topic \
  --protocol sqs \
  --notification-endpoint arn:aws:sqs:us-east-1:123456789012:push-queue \
  --region us-east-1
```

### 5.2 Subscribe Analytics Queue

```bash
aws sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:123456789012:notification-topic \
  --protocol sqs \
  --notification-endpoint arn:aws:sqs:us-east-1:123456789012:analytics-queue \
  --region us-east-1
```

---

## Step 6: Configure SQS Queue Policies

SNS needs permission to send messages to the SQS queues.

### 6.1 Create Policy Document

**File: `queue-policy.json`**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "sns.amazonaws.com"
      },
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:us-east-1:123456789012:push-queue",
      "Condition": {
        "ArnEquals": {
          "aws:SourceArn": "arn:aws:sns:us-east-1:123456789012:notification-topic"
        }
      }
    },
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "sns.amazonaws.com"
      },
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:us-east-1:123456789012:analytics-queue",
      "Condition": {
        "ArnEquals": {
          "aws:SourceArn": "arn:aws:sns:us-east-1:123456789012:notification-topic"
        }
      }
    }
  ]
}
```

### 6.2 Apply Policy to Push Queue

```bash
aws sqs set-queue-attributes \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue \
  --attributes "Policy=$(cat queue-policy.json)" \
  --region us-east-1
```

### 6.3 Apply Policy to Analytics Queue

```bash
# Modify queue-policy.json to reference analytics-queue
# Then apply:

aws sqs set-queue-attributes \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/analytics-queue \
  --attributes "Policy=$(cat queue-policy-analytics.json)" \
  --region us-east-1
```

---

## Step 7: Create IAM Role/User for Application

### 7.1 Create IAM Policy

**File: `notification-app-policy.json`**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "SNSPublish",
      "Effect": "Allow",
      "Action": [
        "sns:Publish"
      ],
      "Resource": "arn:aws:sns:us-east-1:123456789012:notification-topic"
    },
    {
      "Sid": "SQSConsumer",
      "Effect": "Allow",
      "Action": [
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:GetQueueAttributes",
        "sqs:ChangeMessageVisibility"
      ],
      "Resource": [
        "arn:aws:sqs:us-east-1:123456789012:push-queue*",
        "arn:aws:sqs:us-east-1:123456789012:analytics-queue*"
      ]
    }
  ]
}
```

### 7.2 Create IAM User

```bash
# Create user
aws iam create-user --user-name notification-app

# Create policy
aws iam put-user-policy \
  --user-name notification-app \
  --policy-name notification-app-policy \
  --policy-document file://notification-app-policy.json

# Create access key
aws iam create-access-key --user-name notification-app
```

Save the access key and secret key for your `.env` file.

---

## Step 8: Verify Setup

### 8.1 Verify SNS Topic

```bash
aws sns list-topics --region us-east-1
```

### 8.2 Verify SQS Queues

```bash
aws sqs list-queues --region us-east-1
```

### 8.3 Test SNS to SQS

Send a test message:

```bash
aws sns publish \
  --topic-arn arn:aws:sns:us-east-1:123456789012:notification-topic \
  --message '{"test": "message"}' \
  --region us-east-1
```

Receive from queue:

```bash
aws sqs receive-message \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue \
  --region us-east-1
```

You should see the message arrived!

---

## Step 9: Update Application Configuration

Create `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` with your AWS details:

```env
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_access_key_here
AWS_SECRET_ACCESS_KEY=your_secret_key_here

SNS_TOPIC_ARN=arn:aws:sns:us-east-1:123456789012:notification-topic
SQS_PUSH_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789012/push-queue
SQS_ANALYTICS_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789012/analytics-queue

EXPO_ACCESS_TOKEN=your_expo_token_here
```

---

## Step 10: Monitor and Troubleshoot

### View Queue Metrics

```bash
aws sqs get-queue-attributes \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue \
  --attribute-names All \
  --region us-east-1
```

### Check DLQ for Failed Messages

```bash
aws sqs receive-message \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-dlq \
  --attribute-names All \
  --message-attribute-names All \
  --region us-east-1
```

### Clear Queue (Careful!)

```bash
aws sqs purge-queue \
  --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue \
  --region us-east-1
```

---

## Infrastructure as Code (CloudFormation)

For production, use CloudFormation to manage infrastructure:

**File: `cloudformation.yaml`**

```yaml
AWSTemplateFormatVersion: '2010-09-09'
Description: 'Push Notification System Infrastructure'

Resources:
  NotificationTopic:
    Type: AWS::SNS::Topic
    Properties:
      TopicName: notification-topic

  PushQueue:
    Type: AWS::SQS::Queue
    Properties:
      QueueName: push-queue
      VisibilityTimeout: 300
      MessageRetentionPeriod: 86400
      ReceiveMessageWaitTimeSeconds: 20
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt PushDLQ.Arn
        maxReceiveCount: 3

  PushDLQ:
    Type: AWS::SQS::Queue
    Properties:
      QueueName: push-dlq
      MessageRetentionPeriod: 604800

  AnalyticsQueue:
    Type: AWS::SQS::Queue
    Properties:
      QueueName: analytics-queue
      VisibilityTimeout: 300
      MessageRetentionPeriod: 86400

  PushQueuePolicy:
    Type: AWS::SQS::QueuePolicy
    Properties:
      Queues:
        - !Ref PushQueue
      PolicyText:
        Statement:
          - Effect: Allow
            Principal:
              Service: sns.amazonaws.com
            Action: sqs:SendMessage
            Resource: !GetAtt PushQueue.Arn
            Condition:
              ArnEquals:
                aws:SourceArn: !Ref NotificationTopic

  PushQueueSubscription:
    Type: AWS::SNS::Subscription
    Properties:
      Protocol: sqs
      TopicArn: !Ref NotificationTopic
      Endpoint: !GetAtt PushQueue.Arn

Outputs:
  TopicArn:
    Value: !Ref NotificationTopic
  PushQueueUrl:
    Value: !Ref PushQueue
  AnalyticsQueueUrl:
    Value: !Ref AnalyticsQueue
```

Deploy with:

```bash
aws cloudformation create-stack \
  --stack-name notification-system \
  --template-body file://cloudformation.yaml \
  --region us-east-1
```

---

## Cleanup (Remove Everything)

```bash
# Delete queues
aws sqs delete-queue --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-queue
aws sqs delete-queue --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/push-dlq
aws sqs delete-queue --queue-url https://sqs.us-east-1.amazonaws.com/123456789012/analytics-queue

# Delete topic
aws sns delete-topic --topic-arn arn:aws:sns:us-east-1:123456789012:notification-topic

# Delete IAM user
aws iam delete-user-policy --user-name notification-app --policy-name notification-app-policy
aws iam delete-access-key --user-name notification-app --access-key-id YOUR_KEY_ID
aws iam delete-user --user-name notification-app
```

---

## Cost Estimation

For 1 million notifications/day:

- SNS: ~$0.05 (publish)
- SQS: ~$0.40 (receive/delete/ack)
- **Total: ~$0.45/day or ~$13.50/month**

(Pricing as of 2024, may vary by region)


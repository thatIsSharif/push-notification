#!/bin/sh

echo "Creating SNS topic..."

awslocal sns create-topic \
  --name notification-topic

echo "Creating SQS queues..."

awslocal sqs create-queue \
  --queue-name push-queue

awslocal sqs create-queue \
  --queue-name analytics-queue

awslocal sqs create-queue \
  --queue-name push-dlq

echo "Getting queue ARNs..."

PUSH_QUEUE_ARN=$(awslocal sqs get-queue-attributes \
  --queue-url http://localhost:4566/000000000000/push-queue \
  --attribute-name QueueArn \
  --query 'Attributes.QueueArn' \
  --output text)

ANALYTICS_QUEUE_ARN=$(awslocal sqs get-queue-attributes \
  --queue-url http://localhost:4566/000000000000/analytics-queue \
  --attribute-name QueueArn \
  --query 'Attributes.QueueArn' \
  --output text)

echo "Subscribing queues to SNS..."

awslocal sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:000000000000:notification-topic \
  --protocol sqs \
  --notification-endpoint $PUSH_QUEUE_ARN

awslocal sns subscribe \
  --topic-arn arn:aws:sns:us-east-1:000000000000:notification-topic \
  --protocol sqs \
  --notification-endpoint $ANALYTICS_QUEUE_ARN

echo "Infrastructure setup complete."
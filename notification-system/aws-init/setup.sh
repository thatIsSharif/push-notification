#!/bin/sh

echo "Creating SQS queues..."

awslocal sqs create-queue \
  --queue-name push-queue

awslocal sqs create-queue \
  --queue-name push-dlq

echo "Infrastructure setup complete."
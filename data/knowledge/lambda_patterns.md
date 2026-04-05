# AWS Lambda Best Practices

## Python Handler Template
```python
import json
import logging
import os
import boto3
from aws_lambda_powertools import Logger, Tracer, Metrics
from aws_lambda_powertools.metrics import MetricUnit

logger = Logger(service=os.environ["SERVICE_NAME"])
tracer = Tracer()
metrics = Metrics()

@logger.inject_lambda_context(log_event=True)
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def handler(event, context):
    try:
        # Validate input
        body = json.loads(event.get("body", "{}"))
        result = process(body)
        return {"statusCode": 200, "body": json.dumps(result)}
    except ValueError as e:
        logger.warning("Validation error", error=str(e))
        return {"statusCode": 400, "body": json.dumps({"error": str(e)})}
    except Exception as e:
        logger.exception("Unhandled error")
        raise  # Let Lambda retry / DLQ handle it
```

## Environment Variables (never hardcode)
```python
TABLE_NAME = os.environ["DYNAMODB_TABLE"]
BUCKET_NAME = os.environ["S3_BUCKET"]
SECRET_ARN = os.environ["SECRET_ARN"]
```

## IAM Policy Minimum for DynamoDB
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:Query"], "Resource": "arn:aws:dynamodb:*:*:table/${TABLE_NAME}"},
    {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"], "Resource": "arn:aws:logs:*:*:*"}
  ]
}
```

## Deployment Packaging
```bash
# requirements.txt → layer or zip
pip install -r requirements.txt -t ./package
cd package && zip -r ../function.zip . && cd ..
zip -g function.zip handler.py
```

## Terraform Lambda Resource
```hcl
resource "aws_lambda_function" "this" {
  function_name    = var.function_name
  filename         = data.archive_file.lambda.output_path
  source_code_hash = data.archive_file.lambda.output_base64sha256
  handler          = "handler.handler"
  runtime          = "python3.12"
  role             = aws_iam_role.lambda.arn
  timeout          = 30
  memory_size      = 256

  environment {
    variables = {
      SERVICE_NAME    = var.function_name
      DYNAMODB_TABLE  = var.table_name
    }
  }

  tracing_config { mode = "Active" }

  reserved_concurrent_executions = var.reserved_concurrency

  tags = var.tags
}
```

## Aliases for Blue/Green Deployments
```hcl
resource "aws_lambda_alias" "live" {
  name             = "live"
  function_name    = aws_lambda_function.this.arn
  function_version = aws_lambda_function.this.version
}

resource "aws_lambda_alias" "canary" {
  name             = "canary"
  function_name    = aws_lambda_function.this.arn
  function_version = aws_lambda_function.this.version

  routing_config {
    additional_version_weights = { (aws_lambda_function.this.version) = 0.1 }
  }
}
```

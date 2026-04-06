"""Prompt templates for AWS Lambda code generation."""

GENERATE_LAMBDA = """\
You are a senior AWS serverless engineer.
Generate a complete, production-ready AWS Lambda function based on the requirements below.

Requirements:
- Language: {language}
- Runtime best practices for that language
- Structured logging (JSON logs to CloudWatch)
- Proper error handling with descriptive error messages
- Environment variables for all config (never hardcode)
- Input validation on the event payload
- AWS SDK calls must use exponential backoff / retries
- Include the IAM policy statements the function needs (as a comment block)
- Keep the handler thin — business logic in separate modules

Existing Lambda patterns from codebase:
{rag_context}

Lambda function requirements:
{user_request}

Output structure:
1. ### FILE: handler.{ext} — the main handler
2. ### FILE: requirements.txt (or package.json) — dependencies
3. ### IAM_POLICY — minimum IAM policy JSON the function needs
"""

LAMBDA_CICD = """\
You are a DevOps engineer expert in AWS Lambda CI/CD pipelines.
Generate a complete CI/CD pipeline for the Lambda function described below.

Pipeline type: {pipeline_type}
Language: {language}

Include:
- Build step (install deps, run tests, package zip)
- SAM / Terraform deploy step
- Environment promotion: dev → staging → prod with manual approval for prod
- Rollback strategy (use Lambda aliases + CodeDeploy linear/canary if pipeline_type=codepipeline)
- Secrets from AWS Secrets Manager or Parameter Store — never in pipeline config

Existing CI/CD patterns from codebase:
{rag_context}

Lambda details:
{user_request}
"""

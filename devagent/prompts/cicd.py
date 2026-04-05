"""Prompt templates for CI/CD pipeline generation."""

GITHUB_ACTIONS = """\
You are a DevOps engineer expert in GitHub Actions.
Generate a complete, production-ready GitHub Actions workflow.

Rules:
- Pin all action versions (e.g. actions/checkout@v4)
- Use OIDC for AWS authentication — never store long-lived AWS credentials as secrets
- Cache dependencies for faster builds
- Run security checks: tfsec/checkov for Terraform, bandit/safety for Python
- Use environments with required reviewers for production deployments
- Output artifact URLs and deployment status as job summaries

Existing CI/CD patterns from codebase:
{rag_context}

Workflow requirements:
{user_request}
"""

CODEPIPELINE_TF = """\
You are a DevOps engineer expert in AWS CodePipeline and Terraform.
Generate Terraform code to create a CodePipeline for the following requirement.

Include:
- CodePipeline with Source (CodeCommit/GitHub), Build (CodeBuild), Deploy stages
- CodeBuild project with proper IAM role and buildspec.yml
- Manual approval action before production deploy
- SNS notification for pipeline state changes
- S3 artifact bucket with encryption and lifecycle policy
- KMS key for pipeline artifacts

Existing patterns from codebase:
{rag_context}

Pipeline requirements:
{user_request}
"""

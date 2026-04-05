# CI/CD Patterns for Terraform and Lambda

## GitHub Actions — Terraform Plan/Apply with OIDC
```yaml
name: Terraform
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

permissions:
  id-token: write   # OIDC
  contents: read
  pull-requests: write

jobs:
  terraform:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Configure AWS credentials (OIDC)
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ vars.AWS_ROLE_ARN }}
          aws-region: ${{ vars.AWS_REGION }}

      - uses: hashicorp/setup-terraform@v3
        with:
          terraform_version: "~1.8"

      - name: Terraform Init
        run: terraform init -backend-config="bucket=${{ vars.TF_STATE_BUCKET }}"

      - name: Terraform Security Scan
        uses: aquasecurity/tfsec-action@v1.0.3

      - name: Terraform Plan
        id: plan
        run: terraform plan -no-color -out=tfplan
        if: github.event_name == 'pull_request'

      - name: Terraform Apply
        run: terraform apply -auto-approve tfplan
        if: github.ref == 'refs/heads/main' && github.event_name == 'push'
```

## GitHub Actions — Lambda Deploy
```yaml
name: Lambda Deploy
on:
  push:
    branches: [main]
    paths: ['src/**', 'requirements.txt']

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ vars.DEPLOY_ROLE_ARN }}
          aws-region: us-east-1

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip

      - run: pip install -r requirements.txt -t ./package
      - run: |
          cd package && zip -r ../function.zip . && cd ..
          zip -g function.zip src/*.py

      - name: Deploy Lambda
        run: |
          aws lambda update-function-code \
            --function-name ${{ vars.FUNCTION_NAME }} \
            --zip-file fileb://function.zip

      - name: Publish version & update alias
        run: |
          VERSION=$(aws lambda publish-version \
            --function-name ${{ vars.FUNCTION_NAME }} \
            --query Version --output text)
          aws lambda update-alias \
            --function-name ${{ vars.FUNCTION_NAME }} \
            --name live \
            --function-version $VERSION
```

## Terragrunt Run-All Pattern
```yaml
- name: Terragrunt Plan All
  run: |
    cd live/${{ matrix.env }}
    terragrunt run-all plan --terragrunt-non-interactive \
      --terragrunt-ignore-external-dependencies \
      -no-color 2>&1 | tee plan.txt
```

## OIDC Trust Policy (Terraform)
```hcl
data "aws_iam_policy_document" "github_oidc_trust" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github.arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringLike"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:${var.github_org}/${var.github_repo}:*"]
    }
  }
}
```

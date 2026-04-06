# Terraform / Terragrunt Best Practices

## Module Structure
Every Terraform module must have these files:
- `main.tf` — resources only
- `variables.tf` — all input variables with description and type
- `outputs.tf` — all outputs with description
- `versions.tf` — required_providers and terraform version constraint

## Naming Conventions
- Resources: `<resource_type>_<purpose>` e.g. `aws_s3_bucket_artifacts`
- Variables: snake_case, prefixed with resource type when ambiguous
- Outputs: descriptive, e.g. `bucket_arn`, `function_name`
- Tags: always include `Environment`, `ManagedBy = "Terraform"`, `Owner`

## Security Defaults
- S3: always enable `block_public_acls`, `block_public_policy`, `ignore_public_acls`, `restrict_public_buckets`
- S3: enable `versioning`, `server_side_encryption_configuration` with KMS
- RDS: `storage_encrypted = true`, `deletion_protection = true`, `skip_final_snapshot = false`
- Lambda: `reserved_concurrent_executions` set, VPC attachment for private resources
- IAM: least privilege, no `*` actions except where explicitly documented
- KMS: separate keys per service, enable key rotation

## Terragrunt Pattern
```hcl
# terragrunt.hcl
terraform {
  source = "git::https://github.com/org/terraform-modules.git//modules/s3?ref=v1.2.0"
}

include "root" {
  path = find_in_parent_folders()
}

inputs = {
  bucket_name = "my-artifacts-${local.env}"
  environment = local.env
}
```

## Remote State
Always use S3 backend with DynamoDB locking:
```hcl
remote_state {
  backend = "s3"
  config = {
    bucket         = "${local.account_id}-terraform-state"
    key            = "${path_relative_to_include()}/terraform.tfstate"
    region         = local.aws_region
    encrypt        = true
    dynamodb_table = "terraform-state-lock"
  }
}
```

## Variable Types
Always use typed variables:
```hcl
variable "tags" {
  type        = map(string)
  default     = {}
  description = "Resource tags to apply"
}

variable "vpc_id" {
  type        = string
  description = "VPC ID where the resource will be created"
}
```

## Lifecycle Rules
```hcl
lifecycle {
  create_before_destroy = true
  prevent_destroy       = true  # for stateful resources in prod
  ignore_changes        = [tags["LastUpdated"]]
}
```

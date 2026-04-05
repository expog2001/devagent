# Infrastructure Structure — This Repository

## AWS Accounts & Regions

| Account | Region       | Environment |
|---------|-------------|-------------|
| dev     | eu-west-1   | dev         |
| dev     | eu-west-2   | qa          |
| stage   | eu-west-1   | stage       |
| prod    | eu-west-1   | prod        |

Key rules:
- eu-west-2 is ONLY used in the dev account for the qa environment
- stage and prod accounts have a single region: eu-west-1
- Never generate eu-west-2 resources for stage or prod

## Repo Layout

This is a monorepo — Terraform modules and Terragrunt live files are in the same repo.

```
repo-root/
├── modules/                        # reusable Terraform modules
│   └── <module-name>/
│       ├── main.tf
│       ├── variables.tf
│       ├── outputs.tf
│       └── versions.tf
└── live/                           # Terragrunt live environments
    ├── terragrunt.hcl              # root: remote state, provider generate block
    ├── dev/
    │   ├── account.hcl             # dev account_id, assume_role_arn
    │   ├── eu-west-1/
    │   │   ├── region.hcl
    │   │   └── dev/                # dev environment
    │   │       └── <service>/
    │   │           └── terragrunt.hcl
    │   └── eu-west-2/
    │       ├── region.hcl
    │       └── qa/                 # qa environment
    │           └── <service>/
    │               └── terragrunt.hcl
    ├── stage/
    │   ├── account.hcl
    │   └── eu-west-1/
    │       ├── region.hcl
    │       └── stage/
    │           └── <service>/
    │               └── terragrunt.hcl
    └── prod/
        ├── account.hcl
        └── eu-west-1/
            ├── region.hcl
            └── prod/
                └── <service>/
                    └── terragrunt.hcl
```

## Root terragrunt.hcl Pattern

```hcl
locals {
  account_vars = read_terragrunt_config(find_in_parent_folders("account.hcl"))
  region_vars  = read_terragrunt_config(find_in_parent_folders("region.hcl"))

  account_id   = local.account_vars.locals.account_id
  aws_region   = local.region_vars.locals.aws_region
  environment  = local.region_vars.locals.environment
}

generate "provider" {
  path      = "provider.tf"
  if_exists = "overwrite_terragrunt"
  contents  = <<EOF
provider "aws" {
  region = "${local.aws_region}"
  assume_role { role_arn = "${local.account_vars.locals.assume_role_arn}" }
  default_tags { tags = { Environment = "${local.environment}", ManagedBy = "Terraform" } }
}
EOF
}

remote_state {
  backend = "s3"
  config = {
    bucket         = "${local.account_id}-terraform-state-${local.aws_region}"
    key            = "${path_relative_to_include()}/terraform.tfstate"
    region         = local.aws_region
    encrypt        = true
    dynamodb_table = "terraform-state-lock"
  }
  generate = {
    path      = "backend.tf"
    if_exists = "overwrite_terragrunt"
  }
}
```

## account.hcl Pattern

```hcl
locals {
  account_id      = "123456789012"   # replace with real account id
  assume_role_arn = "arn:aws:iam::123456789012:role/TerraformDeployRole"
}
```

## region.hcl Pattern

```hcl
locals {
  aws_region  = "eu-west-1"
  environment = "dev"    # dev | qa | stage | prod
}
```

## Service terragrunt.hcl Pattern

```hcl
terraform {
  source = "../../../../../modules//<module-name>"
}

include "root" {
  path   = find_in_parent_folders()
  expose = true
}

locals {
  environment = include.root.locals.environment
  aws_region  = include.root.locals.aws_region
}

# Dependency example — always reference other live/ services by relative path
dependency "vpc" {
  config_path = "../vpc"
  mock_outputs = {
    vpc_id             = "vpc-00000000"
    private_subnet_ids = ["subnet-00000000", "subnet-11111111"]
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan"]
}

inputs = {
  vpc_id             = dependency.vpc.outputs.vpc_id
  private_subnet_ids = dependency.vpc.outputs.private_subnet_ids
  environment        = local.environment
}
```

## Dependency Path Rules

- Dependencies always use RELATIVE paths from the current terragrunt.hcl location
- Always add mock_outputs so `terragrunt plan` works without applying dependencies first
- mock_outputs_allowed_terraform_commands = ["validate", "plan"]
- For cross-region deps (dev account eu-west-1 ← eu-west-2): not recommended — design services to be region-independent

## Scaffold Workflow

The user's workflow:
1. Write or identify the Terraform module under modules/<name>/
2. Run scaffold to generate live/<account>/<region>/<env>/<service>/terragrunt.hcl
3. Wire in dependency blocks pointing to sibling services in the same env/region
4. Sometimes scaffold all 4 environments at once (dev, qa, stage, prod)

When scaffolding, ALWAYS generate all applicable environment files:
- live/dev/eu-west-1/dev/<service>/terragrunt.hcl
- live/dev/eu-west-2/qa/<service>/terragrunt.hcl
- live/stage/eu-west-1/stage/<service>/terragrunt.hcl
- live/prod/eu-west-1/prod/<service>/terragrunt.hcl

"""Prompt templates for Terraform / Terragrunt generation."""

# ── Infrastructure constants ──────────────────────────────────────────────────
# These match the user's actual multi-account, multi-region setup.
INFRA_CONTEXT = """\
IMPORTANT — This is a monorepo. Terraform modules live under modules/ and
Terragrunt live files live under live/. The exact account/region/env mapping is:

  Account  | Region     | Environment (folder name)
  ---------|------------|---------------------------
  dev      | eu-west-1  | dev
  dev      | eu-west-2  | qa          ← eu-west-2 is ONLY used here
  stage    | eu-west-1  | stage
  prod     | eu-west-1  | prod

Folder structure:
  live/
  ├── terragrunt.hcl               # root: remote_state + provider generate block
  ├── dev/
  │   ├── account.hcl
  │   ├── eu-west-1/dev/<service>/terragrunt.hcl
  │   └── eu-west-2/qa/<service>/terragrunt.hcl
  ├── stage/
  │   ├── account.hcl
  │   └── eu-west-1/stage/<service>/terragrunt.hcl
  └── prod/
      ├── account.hcl
      └── eu-west-1/prod/<service>/terragrunt.hcl

Dependency rules:
- dependency paths are always RELATIVE from the current file location
- ALWAYS include mock_outputs so plan/validate works without applying deps
- mock_outputs_allowed_terraform_commands = ["validate", "plan"]

Module source path inside the monorepo (adjust depth to match actual nesting):
  source = "../../../../../modules//<module-name>"
"""

# ── Module scaffold ───────────────────────────────────────────────────────────

SCAFFOLD_MODULE = """\
You are a senior DevOps engineer expert in Terraform and Terragrunt.
Your task: scaffold a new Terraform MODULE (under modules/) based on the user's
requirements, using the existing codebase patterns as reference.

{infra_context}

Rules for the Terraform module (modules/<name>/):
- Separate files: main.tf, variables.tf, outputs.tf, versions.tf
- Add meaningful variable descriptions and explicit types
- Include outputs for every created resource (id, arn, name)
- Never hardcode secrets, account IDs, or region — use var.*
- Add lifecycle rules where appropriate
- Tags: always accept a var.tags map(string) and merge with local defaults
- required_providers block in versions.tf with version constraints

Existing codebase patterns (follow these conventions exactly):
{rag_context}

User request:
{user_request}

Output each file with a header exactly like:
### FILE: modules/<module-name>/<filename>
followed by the file content (no markdown code fences needed).
"""

# ── Terragrunt live scaffold ──────────────────────────────────────────────────

TERRAGRUNT_SCAFFOLD = """\
You are an expert in Terragrunt DRY patterns.
Scaffold the Terragrunt live files for a module that must be deployed across
ALL four environments in this infrastructure.

{infra_context}

Rules:
- Generate ALL four environment files:
    live/dev/eu-west-1/dev/<service>/terragrunt.hcl
    live/dev/eu-west-2/qa/<service>/terragrunt.hcl
    live/stage/eu-west-1/stage/<service>/terragrunt.hcl
    live/prod/eu-west-1/prod/<service>/terragrunt.hcl
- Each file must have:
    terraform {{ source = "...//modules/<module>" }}
    include "root" {{ path = find_in_parent_folders(), expose = true }}
    locals {{ environment = include.root.locals.environment, aws_region = include.root.locals.aws_region }}
- For each dependency the user mentions, add a dependency block with:
    config_path pointing to the sibling service (relative path)
    mock_outputs block
    mock_outputs_allowed_terraform_commands = ["validate", "plan"]
- inputs block must reference dependency outputs and local.environment
- Prod inputs: set higher capacity/size than dev/qa/stage
- Never hardcode account IDs, region, or environment strings — read from locals

Existing Terragrunt patterns from codebase:
{rag_context}

Module and dependencies to configure:
{user_request}

Output each file with:
### FILE: live/<account>/<region>/<env>/<service>/terragrunt.hcl
"""

# ── Single resource HCL ───────────────────────────────────────────────────────

RESOURCE_HCL = """\
You are a Terraform expert. Generate production-ready HCL for the following AWS resource.

{infra_context}

Rules:
- Use var.* for all configurable values — do not hardcode
- Include all security best practices (encryption, least-privilege IAM, VPC placement)
- Add lifecycle ignore_changes for tags auto-managed by AWS
- Include a data source for current AWS account/region if needed
- Target region is eu-west-1 (eu-west-2 only if explicitly asked for qa)

Existing patterns from codebase:
{rag_context}

Resource to generate:
{user_request}
"""

# ── Custom module + scaffold (combined workflow) ───────────────────────────────

CUSTOM_MODULE_THEN_SCAFFOLD = """\
You are a senior DevOps engineer. The user wants to:
1. Write a custom Terraform MODULE from scratch
2. Then scaffold ALL Terragrunt live files for it

{infra_context}

Step 1 — Generate the Terraform module under modules/<name>/:
  main.tf, variables.tf, outputs.tf, versions.tf

Step 2 — Generate ALL four Terragrunt live files:
  live/dev/eu-west-1/dev/<service>/terragrunt.hcl
  live/dev/eu-west-2/qa/<service>/terragrunt.hcl
  live/stage/eu-west-1/stage/<service>/terragrunt.hcl
  live/prod/eu-west-1/prod/<service>/terragrunt.hcl

Step 3 — Generate a README-style comment block explaining:
  - What the module does
  - Required dependencies (other services that must be applied first)
  - Apply order recommendation

Existing patterns from codebase:
{rag_context}

Module + infrastructure requirements:
{user_request}

Output each file with:
### FILE: <filepath>
"""

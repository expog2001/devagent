"""Terraform and Terragrunt agent tools."""

from __future__ import annotations

import re
import typer
from pathlib import Path
from rich.console import Console

from devagent.agent.base import get_agent
from devagent.prompts.terraform import (
    SCAFFOLD_MODULE,
    RESOURCE_HCL,
    TERRAGRUNT_SCAFFOLD,
    CUSTOM_MODULE_THEN_SCAFFOLD,
    INFRA_CONTEXT,
)

console = Console()
app = typer.Typer(help="Terraform / Terragrunt code generation")

# Inject infra_context into every prompt that needs it
def _with_infra(template: str) -> str:
    return template.replace("{infra_context}", INFRA_CONTEXT)


@app.command("scaffold")
def scaffold_module(
    request: str = typer.Argument(
        ...,
        help="Describe the module (e.g. 'SQS queue with DLQ, used by order-service Lambda')",
    ),
    with_live: bool = typer.Option(
        True, "--live/--no-live",
        help="Also generate all 4 Terragrunt live files (dev/qa/stage/prod)",
    ),
    sources: bool = typer.Option(False, "--sources", "-s", help="Show RAG source files used"),
    output: str = typer.Option(None, "--output", "-o", help="Write files to this directory"),
):
    """
    Scaffold a Terraform module + all Terragrunt live files.

    Generates:
      modules/<name>/  (main.tf, variables.tf, outputs.tf, versions.tf)
      live/dev/eu-west-1/dev/<service>/terragrunt.hcl
      live/dev/eu-west-2/qa/<service>/terragrunt.hcl
      live/stage/eu-west-1/stage/<service>/terragrunt.hcl
      live/prod/eu-west-1/prod/<service>/terragrunt.hcl
    """
    template = _with_infra(SCAFFOLD_MODULE)
    if with_live:
        # Append the terragrunt scaffold prompt automatically
        template = _with_infra(CUSTOM_MODULE_THEN_SCAFFOLD)

    agent = get_agent()
    result = agent.run(
        command="tf.scaffold",
        prompt_template=template,
        user_request=request,
        show_sources=sources,
    )
    if output:
        _write_files_from_response(result, output)


@app.command("live")
def scaffold_live(
    request: str = typer.Argument(
        ...,
        help=(
            "Module name and dependencies, e.g. "
            "'module=rds, depends on vpc (outputs: vpc_id, private_subnet_ids) "
            "and secrets-manager (outputs: secret_arn)'"
        ),
    ),
    sources: bool = typer.Option(False, "--sources", "-s"),
    output: str = typer.Option(None, "--output", "-o", help="Repo root to write live/ files into"),
):
    """
    Generate Terragrunt live files for ALL 4 environments.

    Use this when the Terraform module already exists and you only need
    to scaffold the live/dev, live/dev/qa, live/stage, live/prod files.
    Include dependency names so the correct dependency blocks are generated.
    """
    agent = get_agent()
    result = agent.run(
        command="tf.live",
        prompt_template=_with_infra(TERRAGRUNT_SCAFFOLD),
        user_request=request,
        show_sources=sources,
    )
    if output:
        _write_files_from_response(result, output)


@app.command("resource")
def generate_resource(
    request: str = typer.Argument(
        ...,
        help="Describe the AWS resource (e.g. 'RDS Aurora PostgreSQL in private subnet')",
    ),
    sources: bool = typer.Option(False, "--sources", "-s"),
):
    """Generate HCL for a specific AWS resource with security best practices."""
    agent = get_agent()
    agent.run(
        command="tf.resource",
        prompt_template=_with_infra(RESOURCE_HCL),
        user_request=request,
        show_sources=sources,
    )


def _write_files_from_response(response: str, output_dir: str) -> None:
    """
    Parse ### FILE: <path> blocks from LLM response and write them to disk.
    Paths are written relative to output_dir.
    """
    blocks = re.split(r"###\s*FILE:\s*(.+)", response)
    if len(blocks) < 3:
        console.print("[yellow]No FILE: blocks found in response — output not written.[/yellow]")
        return

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    i = 1
    written = []
    while i + 1 < len(blocks):
        filename = blocks[i].strip()
        content = blocks[i + 1].strip()
        # Strip markdown code fences if present
        content = re.sub(r"^```\w*\n?", "", content)
        content = re.sub(r"\n?```$", "", content)
        filepath = out / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        filepath.write_text(content + "\n", encoding="utf-8")
        written.append(str(filepath.relative_to(out)))
        i += 2

    console.print(f"[green]Written {len(written)} files under {out}:[/green]")
    for f in written:
        console.print(f"  [cyan]{f}[/cyan]")

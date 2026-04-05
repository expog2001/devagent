"""CI/CD pipeline generation tools."""

import typer
from rich.console import Console

from devagent.agent.base import get_agent
from devagent.prompts.cicd import GITHUB_ACTIONS, CODEPIPELINE_TF

console = Console()
app = typer.Typer(help="CI/CD pipeline generation")


@app.command("github-actions")
def github_actions(
    request: str = typer.Argument(..., help="Describe the workflow (e.g. 'Terraform plan/apply on PR and merge to main')"),
    sources: bool = typer.Option(False, "--sources", "-s"),
    output: str = typer.Option(None, "--output", "-o", help="Write .github/workflows/ files here"),
):
    """Generate a GitHub Actions workflow with OIDC AWS auth."""
    agent = get_agent()
    result = agent.run(
        command="cicd.github-actions",
        prompt_template=GITHUB_ACTIONS,
        user_request=request,
        show_sources=sources,
    )
    if output:
        from devagent.agent.tools.terraform import _write_files_from_response
        _write_files_from_response(result, output)


@app.command("codepipeline")
def codepipeline(
    request: str = typer.Argument(..., help="Describe the CodePipeline (source, stages, targets)"),
    sources: bool = typer.Option(False, "--sources", "-s"),
    output: str = typer.Option(None, "--output", "-o"),
):
    """Generate Terraform code for an AWS CodePipeline."""
    agent = get_agent()
    result = agent.run(
        command="cicd.codepipeline",
        prompt_template=CODEPIPELINE_TF,
        user_request=request,
        show_sources=sources,
    )
    if output:
        from devagent.agent.tools.terraform import _write_files_from_response
        _write_files_from_response(result, output)

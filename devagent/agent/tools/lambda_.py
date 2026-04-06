"""Lambda code generation tools."""

import typer
from rich.console import Console

from devagent.agent.base import get_agent
from devagent.prompts.lambda_ import GENERATE_LAMBDA, LAMBDA_CICD

console = Console()
app = typer.Typer(help="AWS Lambda code generation")

LANGUAGE_EXTS = {
    "python": "py",
    "typescript": "ts",
    "javascript": "js",
    "go": "go",
    "java": "java",
}


@app.command("generate")
def generate_lambda(
    request: str = typer.Argument(..., help="Describe the Lambda function (trigger, purpose, integrations)"),
    language: str = typer.Option("python", "--lang", "-l", help="python | typescript | javascript | go"),
    sources: bool = typer.Option(False, "--sources", "-s", help="Show RAG source files used"),
    output: str = typer.Option(None, "--output", "-o", help="Write files to this directory"),
):
    """Generate a complete AWS Lambda function with IAM policy."""
    ext = LANGUAGE_EXTS.get(language.lower(), "py")
    agent = get_agent()
    result = agent.run(
        command="lambda.generate",
        prompt_template=GENERATE_LAMBDA,
        user_request=request,
        extra_vars={"language": language, "ext": ext},
        show_sources=sources,
    )

    if output:
        from devagent.agent.tools.terraform import _write_files_from_response
        _write_files_from_response(result, output)


@app.command("cicd")
def lambda_cicd(
    request: str = typer.Argument(..., help="Describe the Lambda function and deployment requirements"),
    pipeline_type: str = typer.Option(
        "github-actions",
        "--pipeline", "-p",
        help="github-actions | codepipeline",
    ),
    language: str = typer.Option("python", "--lang", "-l"),
    sources: bool = typer.Option(False, "--sources", "-s"),
    output: str = typer.Option(None, "--output", "-o"),
):
    """Generate a CI/CD pipeline for Lambda deployment."""
    agent = get_agent()
    result = agent.run(
        command="lambda.cicd",
        prompt_template=LAMBDA_CICD,
        user_request=request,
        extra_vars={"pipeline_type": pipeline_type, "language": language},
        show_sources=sources,
    )

    if output:
        from devagent.agent.tools.terraform import _write_files_from_response
        _write_files_from_response(result, output)

"""Architecture design tools (HLD / LLD)."""

import typer
from rich.console import Console

from devagent.agent.base import get_agent
from devagent.prompts.arch import HLD_PROMPT, LLD_PROMPT, ARCH_REVIEW

console = Console()
app = typer.Typer(help="Architecture design — HLD and LLD generation")


@app.command("hld")
def create_hld(
    request: str = typer.Argument(..., help="Describe the system to design at high level"),
    sources: bool = typer.Option(False, "--sources", "-s"),
    output: str = typer.Option(None, "--output", "-o", help="Save output to a .md file"),
):
    """Generate a High Level Design document."""
    agent = get_agent()
    result = agent.run(
        command="arch.hld",
        prompt_template=HLD_PROMPT,
        user_request=request,
        show_sources=sources,
    )
    if output:
        from pathlib import Path
        Path(output).write_text(result, encoding="utf-8")
        console.print(f"[green]HLD saved to {output}[/green]")


@app.command("lld")
def create_lld(
    request: str = typer.Argument(..., help="Describe the component to design in detail"),
    sources: bool = typer.Option(False, "--sources", "-s"),
    output: str = typer.Option(None, "--output", "-o", help="Save output to a .md file"),
):
    """Generate a Low Level Design document."""
    agent = get_agent()
    result = agent.run(
        command="arch.lld",
        prompt_template=LLD_PROMPT,
        user_request=request,
        show_sources=sources,
    )
    if output:
        from pathlib import Path
        Path(output).write_text(result, encoding="utf-8")
        console.print(f"[green]LLD saved to {output}[/green]")


@app.command("review")
def review_architecture(
    request: str = typer.Argument(..., help="Paste or describe your architecture for review"),
    sources: bool = typer.Option(False, "--sources", "-s"),
):
    """Get an architecture review with security and scalability feedback."""
    agent = get_agent()
    agent.run(
        command="arch.review",
        prompt_template=ARCH_REVIEW,
        user_request=request,
        show_sources=sources,
    )

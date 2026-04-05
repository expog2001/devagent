"""DevAgent CLI — main entry point."""

from __future__ import annotations

import sys
from typing import List
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

app = typer.Typer(
    name="devagent",
    help="[bold cyan]DevAgent[/bold cyan] — your local AI assistant for Terraform, Lambda, CI/CD, and architecture.",
    rich_markup_mode="rich",
    no_args_is_help=True,
)
console = Console()

# ── Sub-command groups ────────────────────────────────────────────────────────

from devagent.agent.tools.terraform import app as tf_app
from devagent.agent.tools.lambda_ import app as lambda_app
from devagent.agent.tools.arch import app as arch_app
from devagent.agent.tools.cicd import app as cicd_app

app.add_typer(tf_app, name="tf", help="Terraform / Terragrunt code generation")
app.add_typer(lambda_app, name="lambda", help="AWS Lambda function generation")
app.add_typer(arch_app, name="arch", help="Architecture design — HLD / LLD")
app.add_typer(cicd_app, name="cicd", help="CI/CD pipeline generation")


# ── RAG index command ─────────────────────────────────────────────────────────

@app.command("index")
def index_codebase(
    paths: List[str] = typer.Argument(..., help="Paths to index (directories or files)"),
    label: str = typer.Option("custom", "--label", "-l", help="Source label for filtering"),
    knowledge: bool = typer.Option(False, "--knowledge", help="Also index built-in knowledge base"),
):
    """
    Index your codebase into the local vector store.

    Examples:
      devagent index ~/projects/infra/terraform --label terraform
      devagent index ~/projects/lambdas --label lambda
      devagent index ~/projects/infra/.github --label cicd
    """
    from devagent.rag import index_path, index_knowledge_base

    total = 0
    for path in paths:
        count = index_path(path, label=label)
        console.print(f"[green]✓ Indexed {count} files from {path}[/green]")
        total += count

    if knowledge:
        count = index_knowledge_base()
        console.print(f"[green]✓ Indexed {count} knowledge base files[/green]")
        total += count

    console.print(f"\n[bold green]Total indexed: {total} files[/bold green]")


# ── Interactive chat ──────────────────────────────────────────────────────────

@app.command("chat")
def interactive_chat(
    sources: bool = typer.Option(False, "--sources", "-s", help="Show RAG sources"),
):
    """
    Start an interactive chat session with full codebase context.
    Type 'exit' or Ctrl+C to quit.
    """
    from devagent.agent.base import get_agent
    from devagent.rag import get_retriever
    from devagent.security import sanitize_prompt, SecurityError

    agent = get_agent()
    retriever = get_retriever()

    SYSTEM_PROMPT = (
        "You are DevAgent, an expert DevOps and cloud engineer assistant. "
        "You help with Terraform, Terragrunt, AWS Lambda, CI/CD pipelines, and architecture design. "
        "Be concise, accurate, and always follow AWS and Terraform best practices. "
        "When generating code, include security hardening by default."
    )

    console.print(Panel(
        "[bold cyan]DevAgent Chat[/bold cyan]\n"
        "[dim]Ask anything about Terraform, Lambda, CI/CD, or AWS architecture.\n"
        "Type [bold]exit[/bold] to quit.[/dim]",
        border_style="cyan",
    ))

    history: List[dict] = [{"role": "system", "text": SYSTEM_PROMPT}]

    while True:
        try:
            user_input = typer.prompt("\n[You]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if user_input.strip().lower() in {"exit", "quit", "bye"}:
            console.print("[dim]Goodbye.[/dim]")
            break

        try:
            clean = sanitize_prompt(user_input)
        except SecurityError as e:
            console.print(f"[red]⚠ {e}[/red]")
            continue

        # Inject RAG context as a system message
        rag_ctx = ""
        try:
            if retriever.has_index:
                rag_ctx = retriever.retrieve_as_text(clean)
        except Exception:
            pass

        full_message = clean
        if rag_ctx:
            full_message = (
                f"Relevant context from the codebase:\n{rag_ctx}\n\n"
                f"User question: {clean}"
            )

        history.append({"role": "user", "text": full_message})

        console.print("\n[bold cyan]DevAgent:[/bold cyan]")
        response = agent.chat(history)
        history.append({"role": "assistant", "text": response})


# ── Status / info command ─────────────────────────────────────────────────────

@app.command("status")
def show_status():
    """Show agent configuration and Ollama model status."""
    from devagent.config import settings, INDEX_DIR
    import httpx

    table = Table(title="DevAgent Status", border_style="cyan")
    table.add_column("Setting", style="bold")
    table.add_column("Value")

    table.add_row("LLM Model", settings.ollama_llm_model)
    table.add_row("Embed Model", settings.ollama_embed_model)
    table.add_row("Ollama URL", settings.ollama_base_url)
    table.add_row("Vector Index", str(INDEX_DIR))
    table.add_row("Secrets scan", "✓ enabled" if settings.enable_secrets_scan else "✗ disabled")
    table.add_row("Audit log", "✓ enabled" if settings.enable_audit_log else "✗ disabled")

    # Check Ollama connectivity
    try:
        r = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=3)
        models = [m["name"] for m in r.json().get("models", [])]
        ollama_status = f"[green]✓ connected[/green] ({len(models)} models)"
        llm_available = settings.ollama_llm_model in models
        embed_available = settings.ollama_embed_model in models
    except Exception as e:
        ollama_status = f"[red]✗ unreachable ({e})[/red]"
        llm_available = embed_available = False

    table.add_row("Ollama", ollama_status)
    if ollama_status.startswith("[green"):
        table.add_row(
            f"  {settings.ollama_llm_model}",
            "[green]✓ pulled[/green]" if llm_available else "[yellow]⚠ not pulled — run: ollama pull " + settings.ollama_llm_model + "[/yellow]",
        )
        table.add_row(
            f"  {settings.ollama_embed_model}",
            "[green]✓ pulled[/green]" if embed_available else "[yellow]⚠ not pulled — run: ollama pull " + settings.ollama_embed_model + "[/yellow]",
        )

    # Check index
    index_exists = INDEX_DIR.exists() and any(INDEX_DIR.iterdir()) if INDEX_DIR.exists() else False
    table.add_row("Index built", "[green]✓ yes[/green]" if index_exists else "[yellow]⚠ no — run: devagent index <path>[/yellow]")

    console.print(table)


if __name__ == "__main__":
    app()

"""Base LLM agent — wraps Ollama via LlamaIndex with RAG context injection."""

from __future__ import annotations

from typing import Dict, List, Optional
from llama_index.llms.ollama import Ollama
from llama_index.core.llms import ChatMessage, MessageRole
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from devagent.config import settings
from devagent.rag import get_retriever
from devagent.security import sanitize_prompt, log_query, log_error, SecurityError

console = Console()


class DevAgent:
    """Core agent: sanitize → retrieve RAG context → call LLM → stream output."""

    def __init__(self):
        self._llm = Ollama(
            model=settings.ollama_llm_model,
            base_url=settings.ollama_base_url,
            temperature=settings.llm_temperature,
            context_window=settings.llm_context_window,
            request_timeout=180.0,
        )
        self._retriever = get_retriever()

    def run(
        self,
        command: str,
        prompt_template: str,
        user_request: str,
        extra_vars: Optional[Dict] = None,
        rag_query: Optional[str] = None,
        show_sources: bool = False,
    ) -> str:
        """
        Execute a single agent turn.

        Args:
            command: Name of the command (for audit log).
            prompt_template: Jinja/str.format template with {rag_context} and {user_request}.
            user_request: The sanitized user input to embed in the template.
            extra_vars: Additional template variables.
            rag_query: Override query for RAG retrieval (defaults to user_request).
            show_sources: Print RAG source file names.
        """
        try:
            user_request = sanitize_prompt(user_request)
        except SecurityError as e:
            console.print(f"[bold red]Security check failed:[/bold red] {e}")
            log_error(command, str(e))
            raise

        # Retrieve RAG context
        rag_context = ""
        rag_docs_used = 0
        try:
            if self._retriever.has_index:
                query = rag_query or user_request
                rag_context = self._retriever.retrieve_as_text(query)
                rag_docs_used = len(self._retriever.retrieve(query))
                if show_sources and rag_context:
                    nodes = self._retriever.retrieve(query)
                    sources = {n.node.metadata.get("file_name", "?") for n in nodes}
                    console.print(
                        Panel(
                            "\n".join(f"• {s}" for s in sorted(sources)),
                            title="[dim]RAG sources used[/dim]",
                            border_style="dim",
                        )
                    )
        except Exception as e:
            console.print(f"[yellow]RAG unavailable (run 'devagent rag index' first): {e}[/yellow]")

        # Build final prompt
        template_vars = {
            "rag_context": rag_context or "No indexed context available.",
            "user_request": user_request,
            **(extra_vars or {}),
        }
        final_prompt = prompt_template.format(**template_vars)

        # Call LLM with streaming output
        console.print()
        full_response = []
        with console.status("[cyan]Thinking...[/cyan]", spinner="dots"):
            response = self._llm.stream_complete(final_prompt)

        console.print(Panel("[bold cyan]DevAgent Response[/bold cyan]", expand=False))

        text_buffer = []
        for chunk in self._llm.stream_complete(final_prompt):
            delta = chunk.delta or ""
            text_buffer.append(delta)
            console.print(delta, end="", markup=False)

        full_text = "".join(text_buffer)
        console.print()  # newline after streaming

        log_query(
            command=command,
            prompt=user_request,
            model=settings.ollama_llm_model,
            rag_docs_used=rag_docs_used,
            response_tokens=len(full_text.split()),
        )

        return full_text

    def chat(self, messages: List[Dict]) -> str:
        """Multi-turn chat. messages = [{"role": "user"|"assistant", "text": "..."}]"""
        chat_messages = []
        for m in messages:
            role = MessageRole.USER if m["role"] == "user" else MessageRole.ASSISTANT
            chat_messages.append(ChatMessage(role=role, content=m["text"]))

        full_text = []
        for chunk in self._llm.stream_chat(chat_messages):
            delta = chunk.delta or ""
            full_text.append(delta)
            console.print(delta, end="", markup=False)
        console.print()
        return "".join(full_text)


# Module-level singleton
_agent: Optional[DevAgent] = None


def get_agent() -> DevAgent:
    global _agent
    if _agent is None:
        _agent = DevAgent()
    return _agent

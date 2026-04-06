"""Index local codebases and knowledge files into ChromaDB."""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Union

import chromadb
from llama_index.core import (
    SimpleDirectoryReader,
    VectorStoreIndex,
    StorageContext,
    Settings as LISettings,
)
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from devagent.config import settings, INDEX_DIR, KNOWLEDGE_DIR
from devagent.security import sanitize_path, is_safe_file, log_index_event

console = Console()

# Supported source file extensions
SUPPORTED_EXTENSIONS = {
    ".tf", ".hcl",        # Terraform / Terragrunt
    ".py",                # Python Lambda
    ".ts", ".js",         # Node Lambda
    ".yaml", ".yml",      # CI/CD, CloudFormation
    ".json",              # Config
    ".md",                # Docs / ADRs
    ".sh",                # Shell scripts
    ".toml", ".ini",      # Config files
}


def _build_llama_settings() -> None:
    """Configure LlamaIndex global settings to use Ollama."""
    LISettings.llm = Ollama(
        model=settings.ollama_llm_model,
        base_url=settings.ollama_base_url,
        temperature=settings.llm_temperature,
        context_window=settings.llm_context_window,
        request_timeout=120.0,
    )
    LISettings.embed_model = OllamaEmbedding(
        model_name=settings.ollama_embed_model,
        base_url=settings.ollama_base_url,
    )
    LISettings.chunk_size = settings.chunk_size
    LISettings.chunk_overlap = settings.chunk_overlap


def _get_chroma_store() -> tuple[chromadb.Collection, ChromaVectorStore]:
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(INDEX_DIR))
    collection = client.get_or_create_collection(settings.chroma_collection)
    return collection, ChromaVectorStore(chroma_collection=collection)


def get_index() -> VectorStoreIndex:
    """Load the existing ChromaDB index (must have been built first)."""
    _build_llama_settings()
    _, vector_store = _get_chroma_store()
    storage_ctx = StorageContext.from_defaults(vector_store=vector_store)
    return VectorStoreIndex.from_vector_store(vector_store, storage_context=storage_ctx)


def index_path(source_path: Union[str, Path], label: str = "custom") -> int:
    """
    Index all supported files under source_path into ChromaDB.
    Returns the number of files indexed.
    """
    _build_llama_settings()

    safe_path = sanitize_path(source_path)

    # Collect files, skipping unsafe ones
    files: list[Path] = []
    if safe_path.is_file():
        if is_safe_file(safe_path) and safe_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files = [safe_path]
    else:
        for ext in SUPPORTED_EXTENSIONS:
            for f in safe_path.rglob(f"*{ext}"):
                if is_safe_file(f):
                    files.append(f)

    if not files:
        console.print(f"[yellow]No supported files found under {safe_path}[/yellow]")
        return 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(
            f"[cyan]Indexing {len(files)} files from {safe_path.name}...", total=None
        )

        reader = SimpleDirectoryReader(
            input_files=[str(f) for f in files],
            filename_as_id=True,
        )
        documents = reader.load_data()

        # Tag docs with source label for later filtering
        for doc in documents:
            doc.metadata["source_label"] = label
            doc.metadata["source_path"] = str(safe_path)

        _, vector_store = _get_chroma_store()
        storage_ctx = StorageContext.from_defaults(vector_store=vector_store)
        VectorStoreIndex.from_documents(documents, storage_context=storage_ctx)
        progress.update(task, description=f"[green]Indexed {len(files)} files")

    log_index_event(str(safe_path), len(files), action="index")
    return len(files)


def index_knowledge_base() -> int:
    """Index the built-in knowledge base under data/knowledge/."""
    if not KNOWLEDGE_DIR.exists():
        return 0
    return index_path(KNOWLEDGE_DIR, label="knowledge")

"""RAG retrieval — fetch relevant context chunks for a query."""

from __future__ import annotations

from typing import List, Optional
from llama_index.core import VectorStoreIndex
from llama_index.core.schema import NodeWithScore

from devagent.config import settings
from devagent.rag.indexer import get_index


class Retriever:
    """Thin wrapper around LlamaIndex retriever with relevance scoring."""

    def __init__(self, index: VectorStoreIndex | None = None):
        self._index = index

    def _load(self) -> VectorStoreIndex:
        if self._index is None:
            self._index = get_index()
        return self._index

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        source_label: Optional[str] = None,
    ) -> List[NodeWithScore]:
        """
        Retrieve top_k relevant chunks.
        Optionally filter by source_label (e.g. 'terraform', 'lambda').
        """
        k = top_k or settings.rag_top_k
        index = self._load()
        retriever = index.as_retriever(similarity_top_k=k)
        nodes = retriever.retrieve(query)

        if source_label:
            nodes = [
                n for n in nodes
                if n.node.metadata.get("source_label") == source_label
            ]

        return nodes

    def retrieve_as_text(self, query: str, top_k: Optional[int] = None) -> str:
        """Return retrieved chunks joined as a single context string."""
        nodes = self.retrieve(query, top_k=top_k)
        if not nodes:
            return ""
        parts = []
        for i, node in enumerate(nodes, 1):
            src = node.node.metadata.get("file_name", "unknown")
            parts.append(f"### Context {i} (from: {src})\n{node.node.get_content()}")
        return "\n\n".join(parts)

    @property
    def has_index(self) -> bool:
        """Check whether any documents have been indexed."""
        try:
            idx = self._load()
            return True
        except Exception:
            return False


# Module-level singleton
_retriever: Optional[Retriever] = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever

from __future__ import annotations

from typing import Any, Callable

from .chunking import _dot
from .embeddings import _mock_embed
from .models import Document


class EmbeddingStore:
    """
    A vector store for text chunks.
    Tries to use ChromaDB if available; falls back to an in-memory store.
    """

    def __init__(
        self,
        collection_name: str = "documents",
        embedding_fn: Callable[[str], list[float]] | None = None,
    ) -> None:
        self._embedding_fn = embedding_fn or _mock_embed
        self._collection_name = collection_name
        self._use_chroma = False
        self._store: list[dict[str, Any]] = []
        self._collection = None
        self._next_index = 0

        try:
            import chromadb
            client = chromadb.Client()
            self._collection = client.get_or_create_collection(name=collection_name)
            self._use_chroma = True
        except Exception:
            self._use_chroma = False
            self._collection = None

    def _make_record(self, doc: Document) -> dict[str, Any]:
        """Build a normalized stored record for one document."""
        metadata = dict(doc.metadata) if doc.metadata else {}
        # Đảm bảo có doc_id (trỏ về file gốc)
        if "doc_id" not in metadata:
            metadata["doc_id"] = doc.id.split("::")[0] if "::" in doc.id else doc.id

        record_id = f"{doc.id}::{self._next_index}"
        return {
            "id": record_id,
            "content": doc.content,
            "metadata": metadata,
            "embedding": self._embedding_fn(doc.content),
        }

    def _search_records(
        self, query: str, records: list[dict[str, Any]], top_k: int
    ) -> list[dict[str, Any]]:
        """Run in-memory similarity search over provided records."""
        if not records:
            return []
        query_vector = self._embedding_fn(query)
        scored = []
        for record in records:
            score = _dot(query_vector, record["embedding"])
            scored.append({
                "id": record["id"],
                "content": record["content"],
                "metadata": record["metadata"],
                "score": score,
            })
        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]

    def add_documents(self, docs: list[Document]) -> None:
        """Embed each document's content and store it."""
        if not docs:
            return
        for doc in docs:
            record = self._make_record(doc)
            self._store.append(record)
            self._next_index += 1

            if self._use_chroma and self._collection is not None:
                self._collection.add(
                    ids=[record["id"]],
                    documents=[record["content"]],
                    embeddings=[record["embedding"]],
                    metadatas=[record["metadata"]],
                )

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Find the top_k most similar documents to query."""
        return self._search_records(query, self._store, top_k)

    def get_collection_size(self) -> int:
        """Return the total number of stored chunks."""
        return len(self._store)

    def search_with_filter(
        self, query: str, top_k: int = 3, metadata_filter: dict = None
    ) -> list[dict]:
        """
        Search with optional metadata pre-filtering.
        Filter first, then rank.
        """
        if metadata_filter is None:
            return self.search(query, top_k=top_k)

        filtered = []
        for record in self._store:
            meta = record.get("metadata", {})
            if all(meta.get(k) == v for k, v in metadata_filter.items()):
                filtered.append(record)

        return self._search_records(query, filtered, top_k)

    def delete_document(self, doc_id: str) -> bool:
        """
        Remove all chunks belonging to a document.
        Returns True if any chunks were removed, False otherwise.
        """
        before = len(self._store)
        self._store = [
            r for r in self._store
            if r.get("metadata", {}).get("doc_id") != doc_id
        ]
        removed = len(self._store) < before

        if self._use_chroma and self._collection is not None and removed:
            # Chroma delete by filter nếu cần (tùy version)
            try:
                self._collection.delete(where={"doc_id": doc_id})
            except Exception:
                pass

        return removed
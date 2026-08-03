from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self.store = store
        self.llm_fn = llm_fn

    def answer(self, question: str, top_k: int = 3, metadata_filter: dict | None = None) -> str:
        results = (
            self.store.search_with_filter(question, top_k=top_k, metadata_filter=metadata_filter)
            if metadata_filter
            else self.store.search(question, top_k=top_k)
        )
        if not results:
            return "Không tìm thấy ngữ cảnh phù hợp để trả lời."

        context = "\n\n".join(
            f"[{index}] source={result['metadata'].get('source_url') or result['metadata'].get('source') or result['metadata'].get('doc_id')}\n"
            f"{result['content']}"
            for index, result in enumerate(results, start=1)
        )
        prompt = (
            "Chỉ trả lời bằng thông tin trong Context. Nếu Context không đủ, hãy nói rõ.\n\n"
            f"Context:\n{context}\n\nQuestion: {question}\nAnswer:"
        )
        return self.llm_fn(prompt)


__all__ = ["KnowledgeBaseAgent"]

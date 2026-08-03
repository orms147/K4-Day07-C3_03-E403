from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """
    An agent that answers questions using a vector knowledge base.
    """

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self.store = store
        self.llm_fn = llm_fn

    def answer(self, question: str, top_k: int = 3) -> str:
        results = self.store.search(question, top_k=top_k)

        if not results:
            return "Không tìm thấy thông tin liên quan trong knowledge base."

        # Ghép context có đánh số để truy vết nguồn
        context_parts = []
        for i, r in enumerate(results, start=1):
            doc_id = r.get("metadata", {}).get("doc_id", r.get("id", "unknown"))
            context_parts.append(f"[{i}] (doc_id={doc_id})\n{r['content']}")

        context = "\n\n".join(context_parts)

        prompt = f"""Chỉ sử dụng thông tin trong Context bên dưới để trả lời.
Nếu Context không đủ thông tin, hãy nói rõ "Không có thông tin trong nguồn".

Context:
{context}

Question: {question}

Answer:"""

        return self.llm_fn(prompt)
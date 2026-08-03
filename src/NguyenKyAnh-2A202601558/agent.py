from typing import Callable

from .store import EmbeddingStore


class KnowledgeBaseAgent:
    """
    An agent that answers questions using a vector knowledge base.

    Retrieval-augmented generation (RAG) pattern:
        1. Retrieve top-k relevant chunks from the store.
        2. Build a prompt with the chunks as context.
        3. Call the LLM to generate an answer.
    """

    def __init__(self, store: EmbeddingStore, llm_fn: Callable[[str], str]) -> None:
        self.store = store
        self.llm_fn = llm_fn

    def answer(self, question: str, top_k: int = 3) -> str:
        results = self.store.search(question, top_k=top_k)

        if not results:
            context = "(Không tìm thấy tài liệu liên quan trong cơ sở tri thức.)"
        else:
            blocks = []
            for index, result in enumerate(results, start=1):
                metadata = result.get("metadata") or {}
                # Ghi nguồn để câu trả lời truy vết được về tài liệu gốc.
                source = metadata.get("source_url") or metadata.get("doc_id") or result.get("id")
                blocks.append(f"[{index}] (nguồn: {source})\n{result['content']}")
            context = "\n\n".join(blocks)

        prompt = (
            "Bạn là trợ lý trả lời câu hỏi dựa trên tài liệu được cung cấp.\n"
            "Chỉ dùng thông tin trong phần NGỮ CẢNH dưới đây; nếu ngữ cảnh không đủ, "
            "hãy nói rõ là không tìm thấy thông tin. Trích dẫn số [n] của đoạn đã dùng.\n\n"
            f"NGỮ CẢNH:\n{context}\n\n"
            f"CÂU HỎI: {question}\n\n"
            "TRẢ LỜI:"
        )
        return self.llm_fn(prompt)

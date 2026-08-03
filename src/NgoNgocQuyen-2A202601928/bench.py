from __future__ import annotations

import sys
from functools import lru_cache

from ingest import chunk_document, load_documents
from main import _select_embedder, demo_llm

from . import EmbeddingStore, KnowledgeBaseAgent, RecursiveChunker


DATA_DIR = "data/k4_ecommerce"

BENCHMARKS = [
    {
        "query": "Thời hạn tối đa để người mua gửi yêu cầu Trả hàng/Hoàn tiền trên Shopee là bao lâu?",
        "gold": "15 ngày kể từ lúc giao hàng thành công; 24 giờ với thực phẩm tươi sống/đông lạnh; đơn tự vận chuyển có thể là 15 hoặc 20 ngày.",
        "expected": "24 giờ",
        "filter": {"customer_role": "buyer"},
    },
    {
        "query": "Người bán Shopee phải chịu phí vận chuyển trả hàng tối đa bao nhiêu từ ngày 01/04/2025?",
        "gold": "Tối đa 40.000 VND/đơn, hoặc 20.000 VND/đơn với kênh Hỏa tốc/Trong Ngày.",
        "expected": "40.000 VND/đơn",
        "filter": {"customer_role": "seller"},
    },
    {
        "query": "Quy trình giải quyết tranh chấp/khiếu nại trên Shopee gồm những bước chính nào?",
        "gold": "Bước 1: Người mua tạo khiếu nại; Bước 2: Shopee hỗ trợ; Bước 3: xử lý theo chính sách Trả hàng/Hoàn tiền; tranh chấp khác được giải quyết trong 07 ngày làm việc.",
        "expected": "Bước 1",
        "filter": None,
    },
    {
        "query": "Điều kiện để sản phẩm được bảo hành miễn phí khi mua trên Shopee là gì?",
        "gold": "Lỗi kỹ thuật do nhà sản xuất, còn hạn bảo hành, có hóa đơn hoặc mã đơn hàng và tem/phiếu cần thiết còn nguyên vẹn.",
        "expected": "lỗi kỹ thuật do nhà sản xuất",
        "filter": {"customer_role": "buyer"},
    },
    {
        "query": "Người bán có bao nhiêu ngày để phản hồi/khiếu nại quyết định hoàn tiền của Shopee?",
        "gold": "2 ngày, kể cả thứ 7 và Chủ nhật.",
        "expected": "2 ngày",
        "filter": {"customer_role": "seller"},
    },
]


def _self_check() -> None:
    chunks = RecursiveChunker(chunk_size=40).chunk("đoạn một\n\n" + "nội dung " * 20)
    assert len(chunks) > 1 and all(len(chunk) <= 40 for chunk in chunks)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    _self_check()
    embedder = _select_embedder()
    backend = getattr(embedder, "_backend_name", embedder.__class__.__name__)
    cached_embedder = lru_cache(maxsize=None)(embedder)
    chunker = RecursiveChunker(chunk_size=450)
    store = EmbeddingStore(collection_name="k4_recursive_benchmark", embedding_fn=cached_embedder)
    chunks = [chunk for doc in load_documents(DATA_DIR) for chunk in chunk_document(doc, chunker)]
    store.add_documents(chunks)
    agent = KnowledgeBaseAgent(store=store, llm_fn=demo_llm)

    print(f"Strategy: RecursiveChunker(chunk_size={chunker.chunk_size})")
    print(f"Embedding backend: {backend}")
    print(f"Loaded chunks: {store.get_collection_size()}")
    if backend == "mock embeddings fallback":
        print("LIMITATION: mock chỉ kiểm luồng; không dùng score để kết luận chất lượng ngữ nghĩa.\n")

    evidence_hits = 0
    for index, benchmark in enumerate(BENCHMARKS, start=1):
        query = benchmark["query"]
        metadata_filter = benchmark["filter"]
        results = store.search_with_filter(query, top_k=3, metadata_filter=metadata_filter)
        unfiltered = store.search(query, top_k=3)
        context = "\n".join(result["content"] for result in results)
        has_evidence = benchmark["expected"].casefold() in context.casefold()
        evidence_hits += has_evidence

        print(f"=== Query {index}: {query}")
        print(f"Filter: {metadata_filter}")
        print(f"Gold: {benchmark['gold']}")
        print(f"Expected evidence: {benchmark['expected']!r} -> {'FOUND' if has_evidence else 'MISS'}")
        print("A/B unfiltered doc_ids:", [result["metadata"].get("doc_id") for result in unfiltered])
        for rank, result in enumerate(results, start=1):
            preview = " ".join(result["content"].split())[:180]
            metadata = result["metadata"]
            print(
                f"{rank}. score={result['score']:.4f} doc_id={metadata.get('doc_id')} "
                f"chunk_index={metadata.get('chunk_index')} preview={preview}"
            )
        print("Agent:", agent.answer(query, top_k=3, metadata_filter=metadata_filter))
        print()

    print(f"Evidence in filtered top-3: {evidence_hits}/{len(BENCHMARKS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

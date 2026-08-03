"""
bench.py — Benchmark strategy của Nguyễn Hà Bách (HeadingChunker)
Chạy: python bench.py
"""

from src.chunking import HeadingChunker
from src.embeddings import _mock_embed
from src.agent import KnowledgeBaseAgent
from ingest import build_knowledge_base

# ========== 1. Chọn strategy riêng (DÒNG DUY NHẤT khác với thành viên khác) ==========
chunker = HeadingChunker(max_chunk_size=800)

# ========== 2. Nạp corpus ==========
store = build_knowledge_base(
    "data/k4_ecommerce",
    embedding_fn=_mock_embed,
    chunker=chunker,
)

print(f"✅ Đã nạp {store.get_collection_size()} chunks vào store")
print(f"Strategy: HeadingChunker(max_chunk_size=800)\n")

# ========== 3. 5 benchmark query (nhóm đã thống nhất) ==========
QUERIES = [
    {
        "id": 1,
        "question": "Thời hạn tối đa để người mua gửi yêu cầu Trả hàng/Hoàn tiền trên Shopee là bao lâu?",
        "filter": {"customer_role": "buyer"},
        "gold": "15 ngày kể từ lúc đơn hàng được cập nhật giao hàng thành công (24 giờ với thực phẩm tươi sống).",
    },
    {
        "id": 2,
        "question": "Người bán Shopee phải chịu phí vận chuyển trả hàng tối đa bao nhiêu từ ngày 01/04/2025?",
        "filter": {"customer_role": "seller"},
        "gold": "Tối đa 40.000 VND/đơn (hoặc 20.000 VND/đơn với kênh Hỏa tốc / Trong Ngày).",
    },
    {
        "id": 3,
        "question": "Quy trình giải quyết tranh chấp/khiếu nại trên Shopee gồm những bước chính nào?",
        "filter": None,
        "gold": "Bước 1: Người mua tạo khiếu nại. Bước 2: Shopee hỗ trợ. Bước 3: Xử lý theo chính sách THHT. Tranh chấp khác: 07 ngày làm việc.",
    },
    {
        "id": 4,
        "question": "Điều kiện để sản phẩm được bảo hành miễn phí khi mua trên Shopee là gì?",
        "filter": {"customer_role": "buyer"},
        "gold": "Lỗi kỹ thuật do nhà sản xuất, còn hạn bảo hành, có hóa đơn/mã đơn hàng, tem/phiếu bảo hành còn nguyên.",
    },
    {
        "id": 5,
        "question": "Người bán có bao nhiêu ngày để phản hồi/khiếu nại quyết định hoàn tiền của Shopee?",
        "filter": {"customer_role": "seller"},
        "gold": "2 ngày (kể cả thứ 7 và Chủ nhật).",
    },
]

# LLM giả (test không cần API key)
def mock_llm(prompt: str) -> str:
    return "[Mock LLM] Dựa trên context đã retrieve, đây là câu trả lời tóm tắt."

agent = KnowledgeBaseAgent(store, llm_fn=mock_llm)

# ========== 4. Chạy từng query ==========
for q in QUERIES:
    print("=" * 70)
    print(f"Query {q['id']}: {q['question']}")
    print(f"Filter : {q['filter']}")
    print(f"Gold   : {q['gold']}")
    print("-" * 70)

    if q["filter"]:
        results = store.search_with_filter(q["question"], top_k=3, metadata_filter=q["filter"])
    else:
        results = store.search(q["question"], top_k=3)

    for i, r in enumerate(results, 1):
        doc_id = r.get("metadata", {}).get("doc_id", "?")
        preview = r["content"][:120].replace("\n", " ")
        print(f"  [{i}] score={r['score']:.4f} | doc_id={doc_id}")
        print(f"      {preview}...")

    answer = agent.answer(q["question"], top_k=3)
    print(f"\nAgent answer: {answer[:200]}...")
    print()
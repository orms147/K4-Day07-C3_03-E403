# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Nguyễn Kỳ Anh (2A202601558)
**Nhóm:** K4-Ecommerce-Shopee
**Ngày:** 2026-08-03

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

> **Ghi chú môi trường:** mã nguồn cá nhân của tôi nằm ở gói `src/NguyenKyAnh-2A202601558/`. Bộ test đọc biến môi trường `LAB_SOLUTION_PACKAGE` (mặc định là `src`), nên để chạy đúng gói của tôi:
> ```
> LAB_SOLUTION_PACKAGE=src.NguyenKyAnh-2A202601558 pytest tests/ -v
> ```
> Backend nhúng dùng trong toàn bộ báo cáo này là **MockEmbedder** (`sentence-transformers`, `chromadb`, `numpy` chưa được cài trong `.venv`). Đây là điểm hạn chế quan trọng, được phân tích ở Mục 4 và Mục 5.
>
> **Tái lập số liệu:** mọi con số ở Mục 4 và Mục 5 là output thô của `reproduce_report.py` trong thư mục này — không có số nào chép tay:
> ```
> PYTHONIOENCODING=utf-8 python src/NguyenKyAnh-2A202601558/reproduce_report.py
> ```
> Script in kèm môi trường chạy và **MD5 fingerprint của từng chunk** để đối chiếu khi kết quả giữa hai máy khác nhau (xem "Ghi chú về khả năng tái lập" cuối Mục 5).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Hai vector embedding gần như cùng chỉ về một hướng trong không gian nhiều chiều, nghĩa là hai đoạn văn bản mang ý nghĩa gần nhau. Giá trị chạy từ -1 (ngược nghĩa/ngược hướng) đến 1 (trùng hướng), và điểm càng gần 1 thì hai câu càng đồng nghĩa về mặt ngữ nghĩa chứ không nhất thiết trùng từ ngữ.

**Ví dụ có độ tương tự CAO:**
- Câu A: "Người mua có 15 ngày để gửi yêu cầu Trả hàng/Hoàn tiền."
- Câu B: "Thời hạn yêu cầu trả hàng hoàn tiền là 15 ngày kể từ khi giao thành công."
- Tại sao tương đồng: cùng nói về một quy định (thời hạn 15 ngày cho yêu cầu THHT), chỉ khác cách diễn đạt và trật tự từ — cùng chủ thể, cùng con số, cùng hành động.

**Ví dụ có độ tương tự THẤP:**
- Câu A: "Người bán chịu phí vận chuyển trả hàng tối đa 40.000 VND mỗi đơn."
- Câu B: "Sản phẩm được bảo hành miễn phí nếu bị lỗi kỹ thuật do nhà sản xuất."
- Tại sao khác: khác chủ đề chính sách (phí vận chuyển vs bảo hành), khác đối tượng áp dụng (người bán vs người mua), không chia sẻ khái niệm cốt lõi nào ngoài bối cảnh chung là "Shopee".

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Cosine chỉ đo **góc** giữa hai vector nên bất biến với độ lớn (magnitude) — mà độ lớn của embedding thường tỉ lệ với độ dài văn bản. Nếu dùng Euclid, một đoạn chính sách dài và một câu hỏi ngắn cùng nội dung sẽ bị coi là "xa nhau" chỉ vì chênh lệch độ dài, trong khi cosine vẫn nhận ra chúng cùng hướng ngữ nghĩa.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> *Trình bày phép tính:*
> Công thức: `số_chunk = ceil((độ_dài - overlap) / (chunk_size - overlap))`
> Bước nhảy (step) mỗi lần trượt cửa sổ: `500 - 50 = 450` ký tự.
> `số_chunk = ceil((10000 - 50) / 450) = ceil(9950 / 450) = ceil(22.11) = 23`
> *Đáp án:* **23 chunks**

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> Step giảm còn `500 - 100 = 400`, nên `ceil((10000 - 100) / 400) = ceil(24.75) = 25` chunks — tăng thêm 2 chunk (nhiều hơn ~8,7%). Ta chấp nhận trả giá bằng số chunk và chi phí lưu trữ/nhúng lớn hơn để đổi lấy việc một ý trọn vẹn ít bị cắt đôi ở ranh giới chunk; với tài liệu chính sách Shopee điều này đặc biệt quan trọng vì các điều kiện và ngoại lệ ("trừ lý do Chưa nhận được hàng", "hoặc 20.000 VND đối với kênh Hỏa tốc") thường nằm ngay sau con số chính, nếu bị cắt rời thì chunk truy xuất được sẽ thiếu vế điều kiện.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Tôi dùng regex `(?<=[.!?])[ \n]` — một lookbehind để tách **sau** dấu kết câu nhưng vẫn **giữ lại** dấu đó trong câu, tránh việc `re.split` thông thường nuốt mất dấu chấm. Pattern này bao trùm cả 4 trường hợp docstring yêu cầu (`". "`, `"! "`, `"? "`, `".\n"`) trong một biểu thức duy nhất. Edge case đã xử lý: text rỗng hoặc chỉ có khoảng trắng trả về `[]`, mỗi câu được `strip()` và các câu rỗng bị loại bỏ trước khi gom nhóm, và `max_sentences_per_chunk` được ép tối thiểu bằng 1 ngay trong `__init__` để không bao giờ chia cho 0 hay tạo vòng lặp vô hạn.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> `_split` đệ quy theo thứ tự ưu tiên separator (`"\n\n"` → `"\n"` → `". "` → `" "` → `""`): tách text bằng separator hiện tại, gom các mảnh liền kề vào một buffer khi tổng còn ≤ `chunk_size`, mảnh nào vẫn quá dài thì gọi đệ quy với danh sách separator còn lại. Có **hai base case**: (1) đoạn đã ≤ `chunk_size` thì trả về luôn, (2) hết separator thì cắt cứng theo `chunk_size` — base case thứ hai là bắt buộc vì test truyền `separators=[]` và vẫn đòi kết quả là list không rỗng. Tôi cũng quy separator `""` về đúng nhánh cắt cứng thay vì để `split("")` ném `ValueError`.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> Store hoạt động in-memory: mỗi `Document` được `_make_record` chuẩn hoá thành dict `{id, content, embedding, metadata, index}` với `embedding` tính ngay lúc thêm (nhúng một lần, tái dùng nhiều lần khi tìm kiếm). `search` uỷ quyền cho helper `_search_records` — nhúng câu truy vấn, tính **cosine similarity** với từng record qua `compute_similarity`, sắp xếp giảm dần rồi cắt `top_k`. Tôi chọn cosine thay vì dot product thuần vì `LocalEmbedder`/`OpenAIEmbedder` không đảm bảo vector đã chuẩn hoá; với `MockEmbedder` (đã chuẩn hoá sẵn) thì hai cách cho kết quả tương đương nên không mất gì. Nhánh ChromaDB được giữ như bản sao tuỳ chọn và chỉ bật khi thực sự tạo được collection — bản in-memory luôn là nguồn dữ liệu chính.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> Tôi lọc **trước rồi mới tìm kiếm** (pre-filtering): thu hẹp `self._store` theo toàn bộ cặp key/value của `metadata_filter`, sau đó chạy `_search_records` trên đúng tập đã lọc. Lọc trước đảm bảo `top_k` được lấp đầy bằng các ứng viên hợp lệ, thay vì lọc sau vốn có thể trả về ít hơn `top_k` kết quả. Một chi tiết quan trọng: `metadata_filter=None` hoặc `{}` phải **không lọc gì cả** để kết quả trùng khớp `search()`. `delete_document` xoá mọi record có `metadata['doc_id']` trùng, kèm cơ chế dự phòng so khớp theo `id` hoặc tiền tố `"<doc_id>::"` — cần thiết vì tài liệu nạp trực tiếp (không qua `ingest.py`) có thể có metadata rỗng, không chứa `doc_id`.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> Theo đúng mẫu RAG: truy xuất `top_k` chunk → dựng prompt → gọi `llm_fn`. Context được đánh số `[1] [2] [3]` và **kèm nguồn** (`source_url`, fallback `doc_id`) cho từng đoạn, phục vụ tiêu chí "Khả năng truy vết nguồn" ở `docs/EVALUATION.md` mục 4. Prompt ràng buộc rõ "chỉ dùng thông tin trong phần NGỮ CẢNH, nếu không đủ thì nói rõ là không tìm thấy" để hạn chế bịa đặt (hallucination), và yêu cầu trích số `[n]` của đoạn đã dùng. Trường hợp không truy xuất được chunk nào, tôi vẫn dựng prompt hợp lệ với ghi chú "không tìm thấy tài liệu liên quan" thay vì ném lỗi.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

Vượt qua bộ kiểm thử là điều kiện tính điểm phần này.

### Kết Quả Kiểm Thử (Test Results)

```
$ LAB_SOLUTION_PACKAGE=src.NguyenKyAnh-2A202601558 pytest tests/ -v

============================= test session starts =============================
platform win32 -- Python 3.13.4, pytest-9.1.1, pluggy-1.6.0
rootdir: E:\VinAI\K4-Day07-C3_03-E403
collecting ... collected 42 items

tests/test_solution.py::TestProjectStructure::test_root_main_entrypoint_exists PASSED [  2%]
tests/test_solution.py::TestProjectStructure::test_src_package_exists PASSED [  4%]
tests/test_solution.py::TestClassBasedInterfaces::test_chunker_classes_exist PASSED [  7%]
tests/test_solution.py::TestClassBasedInterfaces::test_mock_embedder_exists PASSED [  9%]
tests/test_solution.py::TestFixedSizeChunker::test_chunks_respect_size PASSED [ 11%]
tests/test_solution.py::TestFixedSizeChunker::test_correct_number_of_chunks_no_overlap PASSED [ 14%]
tests/test_solution.py::TestFixedSizeChunker::test_empty_text_returns_empty_list PASSED [ 16%]
tests/test_solution.py::TestFixedSizeChunker::test_no_overlap_no_shared_content PASSED [ 19%]
tests/test_solution.py::TestFixedSizeChunker::test_overlap_creates_shared_content PASSED [ 21%]
tests/test_solution.py::TestFixedSizeChunker::test_returns_list PASSED   [ 23%]
tests/test_solution.py::TestFixedSizeChunker::test_single_chunk_if_text_shorter PASSED [ 26%]
tests/test_solution.py::TestSentenceChunker::test_chunks_are_strings PASSED [ 28%]
tests/test_solution.py::TestSentenceChunker::test_respects_max_sentences PASSED [ 30%]
tests/test_solution.py::TestSentenceChunker::test_returns_list PASSED    [ 33%]
tests/test_solution.py::TestSentenceChunker::test_single_sentence_max_gives_many_chunks PASSED [ 35%]
tests/test_solution.py::TestRecursiveChunker::test_chunks_within_size_when_possible PASSED [ 38%]
tests/test_solution.py::TestRecursiveChunker::test_empty_separators_falls_back_gracefully PASSED [ 40%]
tests/test_solution.py::TestRecursiveChunker::test_handles_double_newline_separator PASSED [ 42%]
tests/test_solution.py::TestRecursiveChunker::test_returns_list PASSED   [ 45%]
tests/test_solution.py::TestEmbeddingStore::test_add_documents_increases_size PASSED [ 47%]
tests/test_solution.py::TestEmbeddingStore::test_add_more_increases_further PASSED [ 50%]
tests/test_solution.py::TestEmbeddingStore::test_initial_size_is_zero PASSED [ 52%]
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_content_key PASSED [ 54%]
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_score_key PASSED [ 57%]
tests/test_solution.py::TestEmbeddingStore::test_search_results_sorted_by_score_descending PASSED [ 59%]
tests/test_solution.py::TestEmbeddingStore::test_search_returns_at_most_top_k PASSED [ 61%]
tests/test_solution.py::TestEmbeddingStore::test_search_returns_list PASSED [ 64%]
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_non_empty PASSED [ 66%]
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_returns_string PASSED [ 69%]
tests/test_solution.py::TestComputeSimilarity::test_identical_vectors_return_1 PASSED [ 71%]
tests/test_solution.py::TestComputeSimilarity::test_opposite_vectors_return_minus_1 PASSED [ 73%]
tests/test_solution.py::TestComputeSimilarity::test_orthogonal_vectors_return_0 PASSED [ 76%]
tests/test_solution.py::TestComputeSimilarity::test_zero_vector_returns_0 PASSED [ 78%]
tests/test_solution.py::TestCompareChunkingStrategies::test_counts_are_positive PASSED [ 80%]
tests/test_solution.py::TestCompareChunkingStrategies::test_each_strategy_has_count_and_avg_length PASSED [ 83%]
tests/test_solution.py::TestCompareChunkingStrategies::test_returns_three_strategies PASSED [ 85%]
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_filter_by_department PASSED [ 88%]
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_no_filter_returns_all_candidates PASSED [ 90%]
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_returns_at_most_top_k PASSED [ 92%]
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_reduces_collection_size PASSED [ 95%]
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_false_for_nonexistent_doc PASSED [ 97%]
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_true_for_existing_doc PASSED [100%]

============================= 42 passed in 0.07s ==============================
```

**Số lượng bài test vượt qua (pass):** **42** / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

Chạy `compute_similarity()` trên 5 cặp câu về chính sách Shopee, dùng **MockEmbedder** (dim=64). Dự đoán được ghi **trước** khi chạy.

> **Nguồn số liệu:** toàn bộ bảng dưới đây là output thô của `reproduce_report.py` (kèm trong thư mục này). Chạy lại bằng:
> ```
> PYTHONIOENCODING=utf-8 python src/NguyenKyAnh-2A202601558/reproduce_report.py
> ```

```
MỤC 4 — compute_similarity trên 5 cặp câu
  Cặp 1: dự đoán=cao   thực tế=+0.0815
  Cặp 2: dự đoán=cao   thực tế=+0.2347
  Cặp 3: dự đoán=thấp  thực tế=-0.2300
  Cặp 4: dự đoán=cao   thực tế=+0.0963
  Cặp 5: dự đoán=thấp  thực tế=-0.0603
```

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | Người mua có 15 ngày để gửi yêu cầu Trả hàng/Hoàn tiền. | Thời hạn yêu cầu trả hàng hoàn tiền là 15 ngày kể từ khi giao thành công. | cao | +0.0815 | ❌ Sai — gần như đồng nghĩa nhưng điểm gần 0 |
| 2 | Shopee chưa hỗ trợ yêu cầu đổi hàng. | Shopee hiện không cho phép Người mua đổi sản phẩm khác. | cao | +0.2347 | ⚠️ Đúng tương đối — cao nhất bảng nhưng vẫn thấp tuyệt đối |
| 3 | Người bán chịu phí vận chuyển trả hàng tối đa 40.000 VND mỗi đơn. | Sản phẩm được bảo hành miễn phí nếu bị lỗi kỹ thuật do nhà sản xuất. | thấp | −0.2300 | ✅ Đúng |
| 4 | Hàng giả, hàng nhái là lý do được chấp nhận để trả hàng. | Người bán bị cấm đăng bán hàng giả, hàng nhái, hàng không rõ nguồn gốc. | cao | +0.0963 | ❌ Sai — trùng cụm "hàng giả, hàng nhái" mà vẫn gần 0 |
| 5 | Tranh chấp không phải THHT được xử lý trong 07 ngày làm việc. | Python là ngôn ngữ lập trình bậc cao rất phổ biến. | thấp | −0.0603 | ✅ Đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Bất ngờ nhất là **cặp 4**: hai câu chia sẻ nguyên văn cụm từ "hàng giả, hàng nhái" mà chỉ đạt +0.0963 — thấp hơn cặp 2 (+0.2347) vốn không trùng một danh từ nào. Nếu embedding phản ánh ngữ nghĩa, việc trùng cụm từ khoá lẽ ra phải kéo điểm lên rõ rệt.
>
> Nguyên nhân không phải "embedding hiểu sai" mà là **MockEmbedder không phải embedding ngữ nghĩa**: nó băm MD5 toàn bộ chuỗi rồi sinh vector bằng LCG với seed cố định (`embeddings.py:22-28`). Hàm băm được thiết kế để **khuếch tán** — đổi một ký tự là toàn bộ vector đổi hoàn toàn — nên không tồn tại khái niệm "gần nghĩa". Điểm thu được phân bố quanh 0 đúng như hai vector ngẫu nhiên trong không gian 64 chiều.
>
> Đây cũng là lý do tôi phải cẩn thận khi ghi lại số: bản nháp đầu tiên của báo cáo này tôi ghi cặp 5 là 0.1378, nhưng đó là điểm của một biến thể câu văn khác ("Trả hàng/Hoàn tiền" viết đầy đủ thay vì "THHT"). Vì MockEmbedder băm nguyên chuỗi, **chỉ khác một cụm từ là ra điểm hoàn toàn khác** (+0.1378 so với −0.0603). Tôi đã đóng gói lại toàn bộ vào `reproduce_report.py` để câu văn dùng đo và câu văn ghi trong báo cáo luôn là một.
>
> Bài học: **chất lượng retrieval bị chặn trên bởi chất lượng embedder**, không phải bởi chiến lược chunking. Một embedding thật (`paraphrase-multilingual-MiniLM-L12-v2` đã cấu hình sẵn trong `embeddings.py` cho tiếng Việt) sẽ ánh xạ cặp 1 và cặp 4 về gần nhau bất kể khác từ ngữ. Đúng như cảnh báo ở `exercises.md:102` — và tôi đã kiểm chứng bằng số thật thay vì chỉ đọc lý thuyết.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Chạy **5 câu hỏi đánh giá của nhóm** trên mã nguồn cá nhân của tôi trong gói `src/NguyenKyAnh-2A202601558/`.

> ⚠️ **Lưu ý:** nhóm chưa chốt chính thức 5 câu hỏi đánh giá trong `REPORT_NHOM.md` (Mục 3 của báo cáo nhóm còn trống tại thời điểm tôi nộp). 5 câu dưới đây là **bộ tôi đề xuất** để nhóm thống nhất, đã bám sát corpus và đáp ứng yêu cầu K4 (có câu cần `metadata_filter`). Tôi sẽ đồng bộ lại nếu nhóm chốt bộ khác.

**Cấu hình:** `FixedSizeChunker(chunk_size=400, overlap=50)` theo phân công nhóm → **20 chunk** (9 chunk `seller`) từ 6 tài liệu Shopee; embedder = MockEmbedder; `top_k=3`.

> **Tái lập:** mọi số dưới đây là output thô của `reproduce_report.py` (kèm trong thư mục này), chạy trên Python 3.13.4 / Windows:
> ```
> PYTHONIOENCODING=utf-8 python src/NguyenKyAnh-2A202601558/reproduce_report.py
> ```
> Script in kèm **MD5 fingerprint của từng chunk** để đối chiếu nếu kết quả giữa hai máy khác nhau (xem ghi chú cuối mục).

### Output thô

```
--- Q1: Thời hạn tối đa để gửi yêu cầu Trả hàng/Hoàn tiền là bao lâu?
    filter=None  gold=shopee-return-refund-buyer
        1. +0.2476 shopee-warranty-buyer
        2. +0.2470 shopee-dispute-resolution
        3. +0.1807 shopee-shipping-fee-return-seller

--- Q2: Đơn hàng thực phẩm tươi sống đông lạnh phải yêu cầu hoàn tiền trong bao lâu?
    filter=None  gold=shopee-return-refund-buyer
        1. +0.1731 shopee-dispute-resolution
        2. +0.1557 shopee-product-listing-rules
        3. +0.1060 shopee-shipping-fee-return-seller

--- Q3: Người bán phải chịu phí vận chuyển trả hàng tối đa bao nhiêu tiền mỗi đơn?
    filter={'customer_role': 'seller'}  gold=shopee-shipping-fee-return-seller
    [A] search() KHÔNG lọc:
        1. +0.2642 shopee-product-listing-rules role=seller
        2. +0.1764 shopee-warranty-buyer role=buyer
        3. +0.1336 shopee-return-refund-buyer role=buyer
    [B] search_with_filter() CÓ lọc:
        1. +0.2642 shopee-product-listing-rules
        2. +0.0865 shopee-shipping-fee-return-seller <== GOLD
        3. +0.0753 shopee-product-listing-rules

--- Q4: Điều kiện để sản phẩm được bảo hành miễn phí là gì?
    filter=None  gold=shopee-warranty-buyer
        1. +0.1444 shopee-warranty-buyer <== GOLD
        2. +0.1408 shopee-dispute-resolution
        3. +0.0970 shopee-warranty-buyer <== GOLD

--- Q5: Tranh chấp không phải Trả hàng/Hoàn tiền được Shopee xử lý trong bao lâu?
    filter=None  gold=shopee-dispute-resolution
        1. +0.3090 shopee-return-process-seller
        2. +0.1822 shopee-product-listing-rules
        3. +0.1641 shopee-return-refund-buyer

KẾT QUẢ: top-3 chứa chunk gold = 2/5
```

### Bảng tổng hợp

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thời hạn tối đa để gửi yêu cầu Trả hàng/Hoàn tiền là bao lâu? | `shopee-warranty-buyer` — điều kiện bảo hành, tự ý sửa chữa | +0.2476 | ❌ Không — gold không có trong top-3 | Bám vào chunk bảo hành → sai trọng tâm, không nêu được mốc 15 ngày |
| 2 | Đơn thực phẩm tươi sống/đông lạnh phải yêu cầu hoàn tiền trong bao lâu? | `shopee-dispute-resolution` — các bước xử lý khiếu nại | +0.1731 | ❌ Không — gold không có trong top-3 | Trả lời theo quy trình khiếu nại → không nêu được mốc 24 giờ |
| 3 | Người bán chịu phí vận chuyển trả hàng tối đa bao nhiêu mỗi đơn? **[filter `customer_role=seller`]** | `shopee-product-listing-rules` — danh mục cấm/hạn chế | +0.2642 | ⚠️ Một phần — gold ở **hạng 2** (+0.0865), tính là hit top-3 | Ngữ cảnh chứa chunk phí vận chuyển ở vị trí [2] nên vẫn truy vết được |
| 4 | Điều kiện để sản phẩm được bảo hành miễn phí là gì? | `shopee-warranty-buyer` — điều kiện bảo hành miễn phí | +0.1444 | ✅ Có — **top-1 đúng gold**, hạng 3 cũng là gold | Trả lời đúng nguồn, dẫn được điều kiện bảo hành |
| 5 | Tranh chấp không phải THHT được xử lý trong bao lâu? | `shopee-return-process-seller` — thời hạn người mua yêu cầu | +0.3090 | ❌ Không — gold không có trong top-3 | Trả lời theo quy trình THHT người bán → không nêu được mốc 07 ngày làm việc |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** **2** / 5 (câu 3 và câu 4)

### Phân tích: lọc metadata có giúp không? (A/B trên câu 3)

| Hạng | `search()` — không lọc | `search_with_filter(customer_role=seller)` |
|---|---|---|
| 1 | `shopee-product-listing-rules` +0.2642 (role=seller) | `shopee-product-listing-rules` +0.2642 |
| 2 | `shopee-warranty-buyer` +0.1764 (role=**buyer**) | **`shopee-shipping-fee-return-seller` +0.0865** ← GOLD |
| 3 | `shopee-return-refund-buyer` +0.1336 (role=**buyer**) | `shopee-product-listing-rules` +0.0753 |

> **Nhận xét — nhưng cần đọc đúng mức độ.** Trên lần chạy này, lọc `customer_role=seller` loại 11/20 chunk `buyer`/`both` và đưa chunk gold từ **ngoài top-3** lên **hạng 2**. Về mặt cơ chế, `search_with_filter` hoạt động đúng thiết kế: 3/3 kết quả trả về đều mang nhãn `seller`.
>
> Tuy nhiên tôi **không kết luận** rằng "metadata filtering cứu được retrieval". Điểm của chunk gold sau khi lọc chỉ là +0.0865 — thấp hơn cả chunk nhiễu đứng đầu (+0.2642). Nó lọt vào top-3 chủ yếu vì **tập ứng viên bị thu hẹp còn 9 chunk**, chứ không phải vì hệ thống nhận ra nó liên quan. Với MockEmbedder, thứ hạng bên trong tập đã lọc vẫn là ngẫu nhiên. Kết luận trung thực: **lọc metadata thu hẹp không gian tìm kiếm một cách đúng đắn về mặt cấu trúc, nhưng không tự nó tạo ra tín hiệu ngữ nghĩa** — muốn biết nó thực sự cải thiện precision hay không thì phải chạy lại với embedder thật.

### Phân tích lỗi (Failure analysis)

Tỷ lệ 2/5 là kết quả kém, và tôi không cho rằng nó phản ánh chất lượng chiến lược chunking — bằng chứng nằm ngay trong số liệu:

1. **Điểm cao nhất lại là kết quả sai nhất.** Câu 5 có top-1 = +0.3090, cao nhất toàn bộ đánh giá, nhưng là chunk `shopee-return-process-seller` — sai chủ đề. Một hệ thống truy xuất ngữ nghĩa hoạt động đúng không thể tự tin nhất ở chính kết quả sai nhất.
2. **Khoảng cách điểm giữa hạng 1 và hạng 2 gần như bằng 0.** Câu 1: +0.2476 vs +0.2470 (chênh 0.0006). Câu 4: +0.1444 vs +0.1408. Theo `docs/EVALUATION.md` mục 1 ("Phân bố Điểm"), điểm số phải **phân biệt rõ** kết quả tốt với nhiễu; ở đây nó không phân biệt được gì cả — đúng đặc trưng của vector ngẫu nhiên.
3. **Câu 4 "thành công" nhiều khả năng là ngẫu nhiên.** Đây là câu duy nhất có top-1 đúng gold, nhưng với biên độ +0.1444 vs +0.1408 thì không thể quy cho việc hệ thống hiểu câu hỏi.

Nói thẳng: với MockEmbedder, **2/5 và 0/5 hay 4/5 đều nằm trong khoảng dao động ngẫu nhiên**. Con số này không đủ cơ sở để so sánh chiến lược của tôi với thành viên khác trong nhóm.

Ba hướng cải thiện, xếp theo mức tác động kỳ vọng:
1. **Đổi sang embedder thật** (`EMBEDDING_PROVIDER=local`, `paraphrase-multilingual-MiniLM-L12-v2`) — nút thắt cổ chai chính. Mọi so sánh chiến lược trước khi làm việc này đều không có ý nghĩa. Tôi chưa chạy được vì `sentence-transformers` chưa cài trong `.venv`.
2. **Chunk theo heading thay vì cắt cứng 400 ký tự.** Kiểm tra chunk thực tế cho thấy `shopee-return-refund-buyer::chunk_1` bắt đầu giữa chừng bằng `công" và bạn không bấm "Đã nhận được hàng"...` — tiêu đề mục "## 2. Thời gian tối đa để gửi yêu cầu" đã bị tách khỏi các mốc thời gian nằm dưới nó. Đây chính xác là lý do câu 1 và câu 2 trượt, và là điểm mà chiến lược HeadingChunker của bạn Nguyễn Hà Bách nhiều khả năng khắc phục được.
3. **Mở rộng lọc metadata sang `category`** — câu 1, 2 (`category=returns`) và câu 5 (`category=dispute`) đều có thể dùng cùng cơ chế đã áp dụng cho câu 3, nhưng cần kiểm chứng lại với embedder thật theo đúng lưu ý ở phần A/B trên.

### Ghi chú về khả năng tái lập

Thầy chạy lại cấu hình này trên máy khác và thu được số khác (Q3 không lọc: +0.1812 / +0.1735 / +0.1616; Q5 top-1: `warranty-buyer` +0.2787), trong khi tổng chunk (20) và số chunk seller (9) đều khớp. Tôi đã điều tra và xin báo cáo trung thực những gì kiểm chứng được:

- **Trên máy tôi, số liệu tái lập ổn định 100%** qua nhiều lần chạy và nhiều cách dựng store khác nhau.
- **Đã loại trừ:** khác biệt CRLF/LF (`ingest.load_documents` dùng `read_text()` nên đã chuẩn hoá newline — tôi đã chạy thử cả hai biến thể, kết quả giống hệt nhau); corpus lệch phiên bản (`git status` sạch, khớp HEAD); và `FixedSizeChunker` cắt sai (tổng độ dài chunk trừ overlap khớp chính xác độ dài gốc ở cả 6 tài liệu).
- **Đã dò 12 cấu hình khác** (Fixed 400/0, 500/50, 300/50; Recursive 400/500; Sentence 3/5; có/không giữ front matter) — **không cấu hình nào tái lập được số của thầy**. Biến thể gần nhất là "giữ front matter khi nhúng", cho Q5 top-1 = `warranty-buyer` đúng như thầy báo, nhưng ra 24 chunk chứ không phải 20.

**Tôi chưa tìm ra nguyên nhân** và không muốn đưa ra một lời giải thích mình không chứng minh được. Vì vậy tôi đóng gói `reproduce_report.py` kèm **MD5 fingerprint của từng chunk**: nếu thầy chạy script này và fingerprint khác với bảng in trong output của tôi, ta sẽ xác định được ngay khác biệt nằm ở nội dung chunk nào — đó là cách nhanh nhất để truy ra gốc rễ.

Về bài học phương pháp: bản nháp trước của báo cáo này có một lỗi thật mà tôi đã tự phát hiện khi rà lại — cặp 5 ở Mục 4 tôi ghi 0.1378 trong khi câu văn tương ứng cho −0.0603, do tôi đo bằng một biến thể câu chữ rồi ghi báo cáo bằng biến thể khác. Với MockEmbedder băm nguyên chuỗi thì sai lệch nhỏ đó đủ đổi hoàn toàn kết quả. Đó chính là lý do tôi chuyển sang quy trình **script hoá toàn bộ phép đo, dán output thô trước, viết phân tích sau** — thay vì chép số thủ công từ terminal vào báo cáo.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> *(Điền sau buổi demo.)* Điểm tôi muốn đối chiếu nhất là chiến lược **HeadingChunker** của bạn Nguyễn Hà Bách: tài liệu Shopee có cấu trúc mục rất rõ (`## 1.`, `## 2.`), nên tôi dự đoán chunk theo heading sẽ giữ trọn cặp "điều kiện + con số" mà `FixedSizeChunker` của tôi hay cắt đôi — cụ thể là mốc "24 giờ" ở câu hỏi 2 mà chiến lược của tôi trượt. Tôi cũng muốn kiểm chứng với nhóm xem khi chuyển sang embedder thật thì khoảng cách giữa ba chiến lược có thu hẹp lại không, hay cấu trúc chunk vẫn tạo khác biệt đáng kể.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 9 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 3 / 10 |
| **Tổng phần cá nhân** | **52 / 60** |

**Ghi chú tự đánh giá:**
- *Code (30/30):* toàn bộ 42/42 test pass, không còn `NotImplementedError`.
- *Dự đoán similarity (5/5):* mục này chấm chất lượng ghi nhận và phản ngẫm, không chấm độ chính xác dự đoán — tôi đã ghi đủ 5 cặp, đối chiếu số thật và truy ra đúng nguyên nhân gốc (mock hash-based).
- *Kết quả truy xuất (3/10):* áp đúng thang cứng `docs/SCORING.md:34-38` — 2đ/câu, **không có điều khoản cộng thêm**. Câu 3 và câu 4 có chunk gold trong top-3 nhưng câu trả lời của agent không dẫn được con số chuẩn, nên tôi chấm 1đ mỗi câu theo mức "top-3 có đoạn liên quan nhưng câu trả lời thiếu chi tiết hoặc đoạn liên quan không ở top-1" → 2 điểm. Ba câu còn lại 0 điểm. Tôi giữ nguyên mức 3/10 thầy đã cho vì số liệu vẫn chưa được đối chiếu xong giữa hai máy; điểm cuối cùng do giảng viên quyết định.
- *Hướng tiếp cận (9/10):* đã giải thích đủ mọi thành phần kèm edge case thật, trừ điểm vì chưa thử nghiệm chiến lược chunking tuỳ chỉnh của riêng mình.

> **Đính chính so với bản nộp trước:** bản trước tôi tự chấm 6/10 cho Mục 5 bằng cách lấy 4 điểm thô rồi **tự cộng 2 điểm** cho phần phân tích. Thầy đã chỉ ra điều này sai: `docs/SCORING.md:34-38` quy định thang cứng 2đ/câu và không có cơ chế cộng thêm; câu "Chiến lược > Hiệu suất" chỉ giải thích vì sao mục Strategy Design (15đ) nặng hơn Retrieval Quality (10đ), chứ không cho phép chuyển điểm giữa hai mục. Tôi đã bỏ phần tự cộng điểm.

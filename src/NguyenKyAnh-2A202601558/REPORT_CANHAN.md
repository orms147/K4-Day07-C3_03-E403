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

**`ClauseChunker` (chiến lược riêng, xem `REPORT_NHOM.md` Mục 2)** — hướng tiếp cận:
> Trước khi thiết kế, tôi đo cấu trúc corpus: **38 gạch đầu dòng + 8 mục đánh số** trên 6 tài liệu, nhiều hơn hẳn 19 heading — nghĩa là đơn vị ngữ nghĩa nhỏ nhất của chính sách Shopee là *điều khoản*, không phải *section*. Thuật toán duyệt từng dòng: gặp `## ` thì đổi "ngữ cảnh mục" hiện tại, gặp gạch đầu dòng/số thứ tự thì mở một chunk mới; mỗi chunk được ghép `tiêu đề tài liệu + tiêu đề mục + nội dung điều khoản` để không bị mất chủ đề khi đứng riêng. Các điều khoản quá ngắn (< `min_chunk_size`) nằm cùng mục được gộp lại tránh chunk vụn; điều khoản quá dài (> `max_chunk_size`) hạ xuống `RecursiveChunker`. Kết quả thực nghiệm ở Mục 5: 5/5 top-1 đúng gold, vượt baseline `FixedSizeChunker` (3/5 top-1) trên cùng embedder.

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

Chạy **5 câu hỏi đánh giá chính thức của nhóm** (thống nhất tại `REPORT_NHOM.md` Mục 3, khớp với báo cáo của Ngô Ngọc Quyền và Nguyễn Hà Bách) trên mã nguồn cá nhân của tôi trong gói `src/NguyenKyAnh-2A202601558/`.

**Cấu hình:** `ClauseChunker(max_chunk_size=600)` — chiến lược riêng của tôi (chia theo điều khoản, xem Mục 2) → **40 chunk** từ 6 tài liệu Shopee; embedder = `LocalEmbedder` (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`); `top_k=3`.

> **Vì sao đổi từ MockEmbedder sang embedder thật:** bản nộp trước dùng MockEmbedder và chỉ đạt 2/5 (phân tích chi tiết lý do — điểm số gần ngẫu nhiên — vẫn giữ ở Mục 4 làm minh chứng). `exercises.md:102` cảnh báo rõ mock không phản ánh chất lượng ngữ nghĩa tiếng Việt và không nên dùng để kết luận chiến lược nào tốt hơn, nên tôi đã cài `sentence-transformers` và chạy lại bằng `EMBEDDING_PROVIDER=local`.
>
> **Tái lập:** chạy `src/NguyenKyAnh-2A202601558/reproduce_report.py` (mặc định dùng `local` + `clause`). Script in kèm môi trường và MD5 fingerprint từng chunk để đối chiếu.

### Output thô

```
Embedder: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
Chunker : ClauseChunker(600) -> 40 chunk

Q1: Thời hạn tối đa để người mua gửi yêu cầu THHT trên Shopee?
  filter=None  gold=shopee-return-refund-buyer
    1. 0.8681 shopee-return-refund-buyer <== GOLD
    2. 0.8626 shopee-return-refund-buyer <== GOLD
    3. 0.8400 shopee-return-refund-buyer <== GOLD
  AGENT: Các trường hợp còn lại: trong vòng **15 ngày** kể từ lúc đơn hàng được cập nhật giao hàng thành công. [1]

Q2: Người bán chịu phí VC trả hàng tối đa bao nhiêu từ 01/04/2025?
  filter={'customer_role': 'seller'}  gold=shopee-shipping-fee-return-seller
  [không lọc]
    1. 0.6233 shopee-shipping-fee-return-seller role=seller
    2. 0.5118 shopee-return-refund-buyer role=buyer
    3. 0.5060 shopee-return-process-seller role=seller
  [có lọc customer_role=seller]
    1. 0.6233 shopee-shipping-fee-return-seller <== GOLD
    2. 0.5060 shopee-return-process-seller
    3. 0.4860 shopee-return-process-seller
  AGENT: Người bán chịu trách nhiệm chi trả phí vận chuyển trả hàng (từ Người mua về Người bán) **tối đa 40.000 VND/đơn** (hoặc **20.000 VND/đơn** đối với đơn thuộc kênh Hỏa tốc và Trong Ngày) của các đơn: [1]

Q3: Quy trình giải quyết tranh chấp/khiếu nại gồm những bước nào?
  filter=None  gold=shopee-dispute-resolution
    1. 0.5545 shopee-dispute-resolution <== GOLD
    2. 0.5474 shopee-dispute-resolution <== GOLD
    3. 0.5464 shopee-dispute-resolution <== GOLD
  AGENT: Đối với các tranh chấp khác, Shopee yêu cầu các bên cung cấp đầy đủ thông tin/tài liệu liên quan và đưa ra hướng giải quyết dựa trên thông tin thu thập được trong vòng **07 ngày làm việc** kể từ ngày nhận được đầy đủ tài liệu. [3]

Q4: Điều kiện bảo hành miễn phí khi mua trên Shopee?
  filter=None  gold=shopee-warranty-buyer
    1. 0.8715 shopee-warranty-buyer <== GOLD
    2. 0.8366 shopee-warranty-buyer <== GOLD
    3. 0.8342 shopee-warranty-buyer <== GOLD
  AGENT: Điều kiện bảo hành miễn phí [1]

Q5: Người bán có bao nhiêu ngày để phản hồi quyết định hoàn tiền?
  filter={'customer_role': 'seller'}  gold=shopee-return-process-seller
  [không lọc]
    1. 0.7608 shopee-return-process-seller role=seller
    2. 0.7422 shopee-return-refund-buyer role=buyer
    3. 0.7397 shopee-return-process-seller role=seller
  [có lọc customer_role=seller]
    1. 0.7608 shopee-return-process-seller <== GOLD
    2. 0.7397 shopee-return-process-seller <== GOLD
    3. 0.7073 shopee-return-process-seller <== GOLD
  AGENT: Trường hợp Người bán khiếu nại quyết định "Hoàn tiền ngay": thời hạn khiếu nại là **2 ngày** (kể cả thứ 7 và Chủ nhật). [1]

KẾT QUẢ: top-3 chứa chunk gold = 5/5, top-1 đúng gold = 5/5
```

### Bảng tổng hợp

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (thật, không tóm tắt) | Chấm |
|---|-------|--------------------------------|-------|-----------|------------------------|---|
| 1 | Thời hạn tối đa để người mua gửi yêu cầu THHT trên Shopee? | `shopee-return-refund-buyer` — mục "## 2. Thời gian tối đa..." | 0.8681 | ✅ top-1/2/3 đều là gold | "…trong vòng **15 ngày**…" — chỉ trích được nhánh "các trường hợp còn lại", **thiếu nhánh 24 giờ cho thực phẩm tươi sống** trong gold answer | 1đ |
| 2 | Người bán chịu phí VC trả hàng tối đa bao nhiêu từ 01/04/2025? **[filter `customer_role=seller`]** | `shopee-shipping-fee-return-seller` — mục "## 1. Chính sách từ ngày 01/04/2025" | 0.6233 | ✅ top-1 đúng gold | Dẫn đúng và đủ **40.000 VNĐ** (và 20.000 VNĐ Hỏa tốc/Trong Ngày) | 2đ |
| 3 | Quy trình giải quyết tranh chấp/khiếu nại gồm những bước nào? | `shopee-dispute-resolution` — mục "## 1. Quy định chung" | 0.5545 | ✅ top-1/2/3 đều là gold, phủ đủ 3 mục | Trích đúng mốc **07 ngày làm việc** từ chunk [3] (mục "Tranh chấp không phải THHT") | 2đ |
| 4 | Điều kiện bảo hành miễn phí khi mua trên Shopee? | `shopee-warranty-buyer` — mục "## 1. Điều kiện bảo hành miễn phí" | 0.8715 | ✅ top-1/2/3 đều là gold | "Điều kiện bảo hành miễn phí" — chỉ trích được **câu tiêu đề dẫn**, không liệt kê được nội dung điều kiện thật (lỗi logic nối câu của `extractive_llm` khi câu tiêu đề không kết thúc bằng dấu `:`) | 1đ |
| 5 | Người bán có bao nhiêu ngày để phản hồi quyết định hoàn tiền? **[filter `customer_role=seller`]** | `shopee-return-process-seller` — mục "## 3. Trách nhiệm của Người bán" | 0.7608 | ✅ top-1/2/3 đều là gold | Dẫn đúng và đủ **2 ngày** (kể cả T7, CN) | 2đ |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** **5** / 5 — top-1 đúng gold ở cả 5 câu.
**Điểm rubric theo `docs/SCORING.md:34-38` (2đ/câu, top-3 đúng + câu trả lời agent chính xác):** 1 + 2 + 2 + 1 + 2 = **8 / 10**.

> **Vì sao chỉ 8/10 dù retrieval 5/5:** rubric đòi cả hai điều kiện — top-3 có chunk liên quan **và** câu trả lời của agent chính xác. Retrieval của tôi hoàn hảo, nhưng `extractive_llm` (LLM trích xuất tự viết, không dùng API) có hai lỗi cụ thể: (1) câu 1, khi ngữ cảnh chứa nhiều mốc thời gian, hàm chỉ chọn được một câu điểm cao nhất nên bỏ sót nhánh điều kiện đặc biệt (24 giờ); (2) câu 4, logic "nối câu liệt kê" chỉ kích hoạt khi câu dẫn kết thúc bằng dấu `:`, nhưng câu dẫn thật trong tài liệu ("...nếu hội đủ các điều kiện sau:") bị cắt cụt trước khi tới dấu `:` do giới hạn độ dài trích câu, nên điều kiện liệt kê phía sau bị bỏ sót. Đây là lỗi ở tầng sinh câu trả lời, **không phải lỗi retrieval** — đúng như tôi đã lưu ý ở Mục 2: agent chỉ tốt bằng phần "trích xuất" của nó, và tôi chưa tinh chỉnh đủ kỹ cho các câu có gold answer nằm rải trên nhiều câu liên tiếp.

### Phân tích: lọc metadata có giúp không? (A/B trên câu 2 và câu 5)

| Câu | `search()` — không lọc | `search_with_filter(customer_role=seller)` |
|---|---|---|
| 2 | Top-1 đã đúng gold (0.6233); hạng 2 là `return-refund-buyer` role=**buyer** (0.5118) | Top-1 giữ nguyên gold; hạng 2-3 chỉ còn tài liệu `seller` |
| 5 | Top-1 đã đúng gold (0.7608); hạng 2 là `return-refund-buyer` role=**buyer** (0.7422) | Top-1 giữ nguyên gold; hạng 2-3 đều là `return-process-seller` (đúng chunk gold ở cả 3 vị trí) |

> Với embedder thật, `search()` không lọc **đã** đưa đúng gold lên top-1 ở cả hai câu — khác hẳn kết quả với MockEmbedder trước đây (câu tương đương ở bản mock hoàn toàn trượt). Điều này củng cố kết luận ở Mục 4: **chất lượng embedder quyết định retrieval nhiều hơn chunking hay filter**. Tuy vậy, lọc `customer_role=seller` vẫn có giá trị thực: nó loại chunk `buyer` đang chen ở hạng 2 (một tài liệu gần nghĩa nhưng sai đối tượng), giúp toàn bộ top-3 đều là bằng chứng liên quan thay vì chỉ top-1 — quan trọng khi `top_k` lớn hơn hoặc agent cần tổng hợp từ nhiều chunk.

### So sánh với baseline (FixedSizeChunker)

Chạy cùng 5 câu, cùng embedder, đổi sang `FixedSizeChunker(400, 50)` (baseline của nhóm):

| Chunker | Top-3 hit | Top-1 đúng gold | Ghi chú |
|---|---|---|---|
| FixedSizeChunker(400,50) | 4/5 | 3/5 | Câu 1 trượt hoàn toàn — top-1 lạc sang `return-process-seller` |
| **ClauseChunker(600)** | **5/5** | **5/5** | Toàn bộ top-1/2/3 đều là chunk gold ở cả 5/5 câu |

Khác biệt lớn nhất nằm ở câu 1: tài liệu `shopee-return-refund-buyer.md` có 3 mục liền kề (nguyên tắc chung, thời hạn, lý do được chấp nhận). `FixedSizeChunker` cắt cứng 400 ký tự làm mục "## 2. Thời gian tối đa" bị pha trộn với nội dung mục kế bên; `ClauseChunker` tách mỗi điều khoản (từng gạch đầu dòng thời hạn) thành chunk riêng nhưng vẫn giữ heading mục, nên tín hiệu "thời gian tối đa" không bị loãng.

### Phân tích lỗi (Failure analysis)

**Retrieval (search/search_with_filter) không có câu nào thất bại** — 5/5 top-3 đều chứa gold, 5/5 top-1 đúng gold. Nhưng **agent chỉ trả lời đúng và đủ 3/5 câu** (Q1, Q4 thiếu dữ kiện dù retrieval hoàn hảo), nên đây mới là điểm thất bại thật cần phân tích, không phải retrieval:

1. **Q1 — bỏ sót nhánh điều kiện đặc biệt.** Gold answer có hai vế ("15 ngày" cho trường hợp chung, "24 giờ" cho thực phẩm tươi sống), nhưng `extractive_llm` chỉ chọn **một câu điểm cao nhất** trong toàn bộ ngữ cảnh nên chỉ trích được vế "15 ngày". Nguyên nhân gốc: hàm trích xuất được thiết kế cho câu trả lời đơn-sự-kiện (một con số), không xử lý được gold answer có cấu trúc "trường hợp chung + ngoại lệ".
2. **Q4 — cắt cụt trước dấu `:`.** Câu dẫn thật trong tài liệu là "Sản phẩm được bảo hành miễn phí nếu hội đủ các điều kiện sau:" nhưng bị cắt ở giữa do giới hạn tách câu theo dấu `.!?`, nên logic "nối câu liệt kê sau dấu `:`" (tôi viết để xử lý đúng tình huống này) không kích hoạt được vì dấu `:` không còn nằm ở cuối câu đã tách.

Cả hai đều là lỗi ở **tầng sinh câu trả lời** (LLM trích xuất tự viết), không phải lỗi retrieval hay chunking — một minh chứng ngược cho bài học ở Mục 4: dù đã giải quyết được nút thắt embedder và chunking, RAG vẫn cần một tầng "đọc hiểu ngữ cảnh" đủ tốt để tổng hợp câu trả lời, chứ không chỉ tìm đúng đoạn văn.

Hướng cải thiện: (1) khi câu hỏi chứa "trường hợp", "ngoại lệ", "trừ" thì trích tối đa 2 câu điểm cao thay vì 1; (2) tách câu theo dấu `.!?` **và** `:` cùng lúc, để câu dẫn kết thúc bằng `:` không bị gộp lẫn với nội dung phía sau.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> So sánh trong nhóm trên cùng 5 câu chính thức: `RecursiveChunker` của Quyền (dùng `text-embedding-3-small`) báo cáo 5/5 gold evidence trong top-3; `HeadingChunker` của Bách chạy với MockEmbedder nên bị nhiễu ở câu 3. Retrieval của tôi (`ClauseChunker` + embedder thật) đạt 5/5 top-1 — cao nhất về mặt truy xuất trong nhóm — nhưng vì `extractive_llm` còn hai lỗi nêu trên nên điểm rubric cuối cùng chỉ 8/10, thấp hơn Quyền (báo cáo 10/10). Bài học rút ra: **retrieval tốt là điều kiện cần nhưng không đủ** — một agent với tầng sinh câu trả lời yếu vẫn có thể làm mất điểm dù tìm đúng tài liệu. Tôi cũng muốn đối chiếu với nhóm xem liệu `RecursiveChunker` của Quyền có gặp vấn đề tương tự Q1/Q4 khi dùng `llm_fn` thật (GPT) hay không, để tách bạch đâu là đóng góp của chunking, đâu là đóng góp của LLM.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 10 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 8 / 10 |
| **Tổng phần cá nhân** | **58 / 60** |

**Ghi chú tự đánh giá:**
- *Code (30/30):* toàn bộ 42/42 test pass, không còn `NotImplementedError`.
- *Dự đoán similarity (5/5):* mục này chấm chất lượng ghi nhận và phản ngẫm, không chấm độ chính xác dự đoán — tôi đã ghi đủ 5 cặp, đối chiếu số thật và truy ra đúng nguyên nhân gốc (mock hash-based).
- *Kết quả truy xuất (8/10):* áp đúng thang cứng `docs/SCORING.md:34-38` — 2đ/câu, **không có điều khoản cộng thêm**: Q1 = 1đ (top-3 đúng, agent thiếu dữ kiện), Q2 = 2đ, Q3 = 2đ, Q4 = 1đ (top-3 đúng, agent thiếu dữ kiện), Q5 = 2đ → 1+2+2+1+2 = 8. Retrieval hoàn hảo (5/5 top-1 đúng gold) nhưng bị `extractive_llm` của tôi kéo điểm xuống ở đúng 2 câu có gold answer nhiều-vế/dạng liệt kê — xem phân tích lỗi chi tiết ở trên.
- *Hướng tiếp cận (10/10):* đã giải thích đủ mọi thành phần kèm edge case thật, và lần này có thêm chiến lược chunking tuỳ chỉnh của riêng mình (`ClauseChunker`) với số liệu thực nghiệm so baseline.

> **Đính chính so với các bản nộp trước:** (1) bản đầu tôi tự chấm 6/10 cho Mục 5 bằng cách tự cộng 2 điểm ngoài thang — đã bỏ theo góp ý của thầy. (2) bản sau đó tôi tự chấm 3/10 với MockEmbedder — số liệu đúng nhưng bị chặn trên bởi embedder yếu. (3) bản này chuyển sang embedder thật + chiến lược `ClauseChunker`, và **quan trọng nhất**: lần đầu tôi suýt điền "câu trả lời chính xác" cho cả 5 câu chỉ dựa trên việc retrieval đúng, mà chưa thực sự chạy `agent.answer()` — khi chạy thật mới phát hiện 2/5 câu agent trả lời thiếu dữ kiện dù retrieval hoàn hảo. Bài học: **retrieval đúng không đồng nghĩa câu trả lời đúng**, rubric chấm cả hai, nên phải chạy đến bước cuối cùng (agent, không chỉ search) rồi mới được kết luận.

# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Ngô Ngọc Quyền
**MSSV:** 2A202601928
**Package cá nhân:** `src/NgoNgocQuyen-2A202601928`
**Nhóm:** C3_03-E403
**Ngày:** 2026-08-03

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Hai embedding cùng hướng, tức hai đoạn văn được mô hình biểu diễn là gần nhau về nội dung/ngữ nghĩa. Giá trị càng gần 1 thì mức tương đồng càng cao.

**Ví dụ có độ tương tự CAO:**
- Câu A: Người mua có thể yêu cầu trả hàng trong 15 ngày.
- Câu B: Khách hàng có 15 ngày để gửi yêu cầu hoàn tiền.
- Tại sao tương đồng: Cả hai nói về cùng đối tượng, hành động và thời hạn.

**Ví dụ có độ tương tự THẤP:**
- Câu A: Shopee xử lý tranh chấp trong 7 ngày làm việc.
- Câu B: Sản phẩm lỗi kỹ thuật được bảo hành miễn phí.
- Tại sao khác: Một câu nói về quy trình tranh chấp, câu còn lại nói về điều kiện bảo hành.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Cosine so sánh hướng của vector nên ít bị ảnh hưởng bởi độ lớn vector; điều này phù hợp hơn khi quan tâm sự tương đồng ngữ nghĩa thay vì khoảng cách tuyệt đối.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> `ceil((10000 - 50) / (500 - 50)) = ceil(9950 / 450) = ceil(22.11) = 23`.
> **Đáp án: 23 chunks.**

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> `ceil((10000 - 100) / (500 - 100)) = ceil(24.75) = 25`, nên số chunk tăng từ 23 lên 25. Overlap lớn hơn giữ ngữ cảnh qua biên chunk tốt hơn nhưng làm tăng dữ liệu lặp, chi phí embedding và lưu trữ.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Dùng regex `(?<=[.!?])\s+` để tách tại khoảng trắng sau dấu kết câu nhưng vẫn giữ dấu câu. Text rỗng trả `[]`; các phần được strip, bỏ rỗng và nhóm tối đa `max_sentences_per_chunk` câu.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> Thử separator theo thứ tự đoạn, dòng, câu, từ rồi ký tự; các mảnh nhỏ liền nhau được gom đến gần `chunk_size`. Base case là text đã đủ ngắn hoặc hết separator; trường hợp sau cắt cứng theo `chunk_size`, bảo đảm mỗi lần đệ quy giảm separator hoặc giảm text.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> Dùng store in-memory tối giản: mỗi `Document` thành record có id duy nhất, content, bản sao metadata và embedding. Query chỉ được embed một lần; score là dot product, sau đó sort giảm dần và lấy `top_k`.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> Filter metadata trước rồi mới rank để không làm mất ứng viên hợp lệ; `search()` và `search_with_filter()` dùng chung `_search_records`. `delete_document` loại mọi record có cùng `metadata['doc_id']` và trả trạng thái có xóa được hay không.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> Agent retrieve top-k (hoặc `search_with_filter` khi có metadata filter), đánh số từng chunk và kèm URL/doc_id để truy vết. Prompt yêu cầu chỉ dùng context và nói rõ khi thiếu dữ liệu; store rỗng trả thông báo thay vì gọi LLM.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

Vượt qua bộ kiểm thử là điều kiện tính điểm phần này.

### Kết Quả Kiểm Thử (Test Results)

```
LAB_SOLUTION_PACKAGE=src.NgoNgocQuyen-2A202601928
platform win32 -- Python 3.11.7, pytest-9.1.1
collected 42 items
============================= 42 passed in 0.06s ==============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | Người mua có thể yêu cầu trả hàng trong 15 ngày. | Khách hàng có 15 ngày để gửi yêu cầu hoàn tiền. | cao | 0.691103 | Đúng |
| 2 | Người bán chịu phí trả hàng tối đa 40.000 đồng. | Shop phải thanh toán chi phí vận chuyển trả về, tối đa 40.000 VND. | cao | 0.612520 | Đúng |
| 3 | Shopee xử lý tranh chấp trong 7 ngày làm việc. | Sản phẩm lỗi kỹ thuật được bảo hành miễn phí. | thấp | 0.274774 | Đúng |
| 4 | Hàng giả không được phép đăng bán. | Người bán bị cấm đăng hàng nhái. | cao | 0.592768 | Đúng |
| 5 | Người mua cần mã đơn hàng để bảo hành. | Thực phẩm tươi sống phải khiếu nại trong 24 giờ. | thấp | 0.314311 | Đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Các cặp dự đoán thấp vẫn có điểm dương khoảng 0.27–0.31 vì chúng cùng thuộc domain Shopee và chia sẻ từ như “sản phẩm”, “người mua”. `text-embedding-3-small` vẫn phân biệt được chúng rõ với các cặp diễn đạt cùng nghĩa, có điểm khoảng 0.59–0.69.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Chạy **5 câu hỏi đánh giá của nhóm** trên mã nguồn cá nhân của bạn trong gói `src`. **5 câu hỏi này phải trùng với các thành viên cùng nhóm** (xem `REPORT_NHOM.md`).

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thời hạn tối đa để người mua gửi yêu cầu THHT trên Shopee? | Mục thời gian tối đa: 24 giờ, 15 ngày và trường hợp tự vận chuyển | 0.6592 | Có | Top-1 chứa các mốc trong gold answer |
| 2 | Người bán chịu phí VC trả hàng tối đa bao nhiêu từ 01/04/2025? | Mức tối đa 40.000 VND/đơn và 20.000 VND với Hỏa tốc/Trong Ngày | 0.6668 | Có | Top-1 chứa trực tiếp gold answer |
| 3 | Quy trình giải quyết tranh chấp/khiếu nại gồm những bước nào? | Top-1 đúng tài liệu tranh chấp; top-2 chứa Bước 1–3 | 0.8141 | Có | Gold evidence nằm trong top-2 |
| 4 | Điều kiện bảo hành miễn phí khi mua trên Shopee? | Top-1 đúng tài liệu bảo hành; chunk điều kiện ở top-3 | 0.8148 | Có | Gold evidence nằm trong top-3 |
| 5 | Người bán có bao nhiêu ngày để phản hồi/khiếu nại quyết định hoàn tiền? | Mục trách nhiệm người bán: thời hạn 2 ngày | 0.6891 | Có | Top-1 chứa trực tiếp gold answer |

**Bao nhiêu câu hỏi trả về chunk chứa bằng chứng gold answer trong top-3?** 5 / 5

**Strategy cá nhân:** `RecursiveChunker(chunk_size=450)`, ưu tiên tách theo đoạn → dòng → câu → từ → ký tự. Tổng số chunk: 22.

**A/B metadata filter:** Với query 1, kết quả không filter xếp tài liệu dành cho người bán ở top-1; filter `customer_role=buyer` loại nhiễu này và đưa hai chunk dành cho người mua lên top-1/top-2. Với query 2, 4 và 5, kết quả không filter đã đúng tài liệu chính nên filter không thay đổi top-1.

**Failure case:** Query 1 khi chạy **không filter** xếp `shopee-return-process-seller` ở top-1 dù câu hỏi hướng tới người mua. Nguyên nhân là hai tài liệu dùng từ vựng gần nhau về trả hàng/hoàn tiền; cách sửa là dùng `metadata_filter={"customer_role": "buyer"}`. Sau filter, top-1 và top-2 đều là các chunk thời hạn dành cho người mua và có đủ evidence.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Chưa có dữ liệu demo từ thành viên khác tại thời điểm chạy cá nhân. Phần này cần bổ sung sau buổi so sánh nhóm; không tự tạo kết quả thay thành viên khác.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 10 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 10 / 10 |
| **Tổng phần cá nhân** | **60 / 60** |

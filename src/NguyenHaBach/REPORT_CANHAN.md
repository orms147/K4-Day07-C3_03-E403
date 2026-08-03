# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Nguyễn Hà Bách  
**MSSV:** 2A202601592  
**Nhóm:** K4-Ecommerce-Shopee  
**Ngày:** 2026-08-03

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**  
Hai vector gần cùng hướng trong không gian embedding → nội dung hai đoạn text có ngữ nghĩa gần nhau, dù từ ngữ có thể khác.

**Ví dụ có độ tương tự CAO:**
- Câu A: “Người mua có 15 ngày để gửi yêu cầu trả hàng hoàn tiền.”
- Câu B: “Thời hạn tối đa để yêu cầu Trả hàng/Hoàn tiền là mười lăm ngày kể từ khi giao thành công.”
- Tại sao tương đồng: Cùng nói về thời hạn 15 ngày của chính sách trả hàng, chỉ khác cách diễn đạt.

**Ví dụ có độ tương tự THẤP:**
- Câu A: “Người mua có 15 ngày để gửi yêu cầu trả hàng hoàn tiền.”
- Câu B: “Thời tiết hôm nay nắng đẹp, nhiệt độ khoảng 30 độ C.”
- Tại sao khác: Một bên là chính sách e-commerce, một bên là thời tiết — chủ đề hoàn toàn khác nhau.

**Tại sao độ tương tự cosine được ưu tiên hơn khoảng cách Euclid cho text embeddings?**  
Cosine chỉ quan tâm đến **hướng** (ngữ nghĩa), không bị ảnh hưởng bởi độ dài vector. Khoảng cách Euclid phụ thuộc cả độ lớn, nên hai câu cùng nghĩa nhưng khác độ dài có thể bị đánh giá xa nhau.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**  
Công thức: `ceil((length - overlap) / (chunk_size - overlap))`  
= `ceil((10000 - 50) / (500 - 50))` = `ceil(9950 / 450)` = `ceil(22.11)` = **23 chunks**.

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**  
Số chunk **tăng** (vì bước nhảy `chunk_size - overlap` nhỏ lại). Overlap lớn hơn giúp giữ ngữ cảnh ở biên chunk, giảm việc cắt mất điều kiện/ngoại lệ quan trọng giữa hai chunk liên tiếp.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:  
Dùng regex `r'(?<=[.!?])\s+'` để tách câu tại khoảng trắng sau dấu câu, giữ nguyên dấu câu ở cuối câu trước. Strip từng câu, bỏ phần rỗng, rồi gộp theo nhóm `max_sentences_per_chunk`. Text rỗng trả về `[]`.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:  
Ưu tiên tách theo separator từ thô đến mịn (`\n\n` → `\n` → `. ` → ` ` → `""`). Base case: text đã ngắn hơn `chunk_size` hoặc hết separator thì cắt fixed-size. Nếu separator không xuất hiện thì đệ quy với separator còn lại; nếu vẫn dài thì đệ quy tiếp trên từng phần.

**`HeadingChunker` (strategy riêng)** — hướng tiếp cận:  
Tách theo heading Markdown (`#`, `##`) hoặc mục số (`1.`, `2)`). Mỗi section trở thành một chunk. Nếu section vượt `max_chunk_size` thì hạ xuống `RecursiveChunker`. Phù hợp với văn bản chính sách Shopee có cấu trúc mục rõ ràng.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:  
Mỗi Document được embed một lần, lưu thành record `{id, content, metadata, embedding}` trong list in-memory. `search` embed query một lần, tính dot product với mọi record, sort giảm dần theo score, cắt `top_k`.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:  
Filter **trước**, rank **sau**: chỉ giữ record thỏa mọi cặp key/value trong `metadata_filter`, rồi mới gọi `_search_records`. `delete_document` lọc bỏ mọi record có `metadata['doc_id'] == doc_id`, trả `True` nếu có ít nhất một record bị xóa.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:  
Gọi `store.search` lấy top-k chunk → đánh số `[1]`, `[2]` kèm `doc_id` để truy vết nguồn → ghép thành Context → tạo prompt yêu cầu chỉ dùng Context, nếu thiếu thì nói rõ → gọi `llm_fn(prompt)`.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

### Kết Quả Kiểm Thử (Test Results)
42 passed in 0.06s

**Số lượng bài test vượt qua (pass):** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế (ước lượng với mock) | Đúng? |
|------|-----------|-----------|---------|-----------------------------------|-------|
| 1 | “Chính sách hoàn tiền trong 7 ngày” | “Quy định đổi trả trong vòng một tuần” | cao | cao | ✓ |
| 2 | “Người bán chịu phí vận chuyển trả hàng” | “Seller pays return shipping fee” | cao | trung bình–cao | ✓ |
| 3 | “Thời hạn bảo hành 12 tháng” | “Thời tiết hôm nay mưa” | thấp | thấp | ✓ |
| 4 | “Yêu cầu trả hàng trong 15 ngày” | “Gửi khiếu nại trả hàng sau 15 ngày” | cao | cao | ✓ |
| 5 | “Điều kiện bảo hành miễn phí” | “Phí vận chuyển hỏa tốc 20.000đ” | thấp | thấp | ✓ |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**  
Với MockEmbedder, điểm số gần như chỉ phụ thuộc vào độ trùng từ khóa, không phản ánh ngữ nghĩa sâu. Embedding thật sẽ nhóm các câu cùng ý dù từ vựng khác nhau (ví dụ “7 ngày” ↔ “một tuần”). Điều này cho thấy embedding chất lượng là yếu tố then chốt của retrieval, không chỉ chunking.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

**Strategy:** `HeadingChunker(max_chunk_size=800)`  
**Embedding:** MockEmbedder  
**Số chunk nạp:** 33

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? | Câu trả lời của Agent (tóm tắt) |
|---|-----------------|--------------------------------------|------------|---------------------|--------------------------------|
| 1 | Thời hạn tối đa để người mua gửi yêu cầu THHT trên Shopee? | ## 2. Thời gian tối đa… 15 ngày / 24 giờ thực phẩm | 0.230 | Có (top-1 đúng section) | [Mock] Dựa trên context… |
| 2 | Người bán chịu phí VC trả hàng tối đa bao nhiêu từ 01/04/2025? | # Chính sách phí vận chuyển… (shipping-fee) | 0.163 | Có (đúng file) | [Mock] Dựa trên context… |
| 3 | Quy trình giải quyết tranh chấp/khiếu nại gồm những bước nào? | ## 3. Các lý do được chấp nhận (return-refund) | 0.177 | Không | [Mock] Dựa trên context… |
| 4 | Điều kiện bảo hành miễn phí khi mua trên Shopee? | ## 3. Thời hạn bảo hành (warranty) | 0.300 | Có (đúng file, sai section) | [Mock] Dựa trên context… |
| 5 | Người bán có bao nhiêu ngày để phản hồi quyết định hoàn tiền? | 1. Đơn THHT với lý do “Chưa nhận được hàng” | 0.190 | Có (top-2 đúng) | [Mock] Dựa trên context… |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** 4 / 5

**Tự chấm theo rubric:** 2 + 1 + 0 + 1 + 1 = **5 / 10**

### Failure Case

**Query 3** không retrieve được `shopee-dispute-resolution`.  
Top-3 toàn bộ thuộc return/shipping vì MockEmbedder chỉ bắt từ khóa chung (“khiếu nại”, “trả hàng”) và HeadingChunker tạo nhiều section ngắn có điểm cao hơn.  
**Đề xuất:** dùng embedding multilingual thật; thêm filter `category=dispute`; hoặc tăng ưu tiên giữ nguyên section heading dài.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**  
Cùng một corpus và cùng 5 query, chỉ khác strategy chunking đã cho top-3 khác nhau rõ rệt. HeadingChunker giữ được cấu trúc mục nhưng dễ lệch section; FixedSize đơn giản nhưng hay cắt giữa điều kiện; Recursive cân bằng hơn. Metadata filter (`customer_role`) thực sự giúp giảm nhiễu khi corpus có cả buyer và seller.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 9 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 4 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 5 / 10 |
| **Tổng phần cá nhân** | **53 / 60** |
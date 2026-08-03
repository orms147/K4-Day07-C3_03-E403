# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** C3_03 
**Thành viên:**  
- Nguyễn Kỳ Anh – 2A202601558  
- Ngô Ngọc Quyền – 2A202601928  
- Nguyễn Hà Bách – 2A202601592  

**Ngày:** 2026-08-03

> **Nộp 1 bản / nhóm.** Phần cá nhân (hướng tiếp cận, kết quả riêng, dự đoán…) mỗi thành viên nộp riêng trong `REPORT_CANHAN.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần nhóm: 40** = Lựa chọn tài liệu (10) + Thiết kế chiến lược (15) + Chất lượng truy xuất (10) + Thuyết trình (5).

---

## 1. Lựa chọn tài liệu (Document Set Quality) — Nhóm (10 điểm)

### Phạm vi bộ tài liệu (Scope)

**Chủ đề (cố định theo lớp K4):** Chính sách thương mại điện tử / hỗ trợ khách hàng.

**Phạm vi cụ thể nhóm tập trung:**  
Chính sách Trả hàng/Hoàn tiền, phí vận chuyển trả hàng, bảo hành và quy trình giải quyết tranh chấp trên sàn **Shopee** (phân biệt rõ đối tượng người mua / người bán).

### Danh sách tài liệu (Data Inventory)

| # | Tên tài liệu | Nguồn (Source URL) | Ngày lấy / Phiên bản | Số ký tự (ước tính) | Metadata đã gán |
|---|--------------|--------------------|----------------------|---------------------|-----------------|
| 1 | Chính sách Trả hàng và Hoàn tiền Shopee (Người mua) | https://help.shopee.vn/portal/4/article/79427 | 2026-08-03 / not-stated | ~1.200 | customer_role=buyer, category=returns |
| 2 | Quy trình Trả hàng/Hoàn tiền dành cho Người bán | https://banhang.shopee.vn/edu/article/563 | 2026-08-03 / not-stated | ~1.000 | customer_role=seller, category=returns |
| 3 | Chính sách phí vận chuyển đơn Trả hàng/Hoàn tiền (Người bán) | https://banhang.shopee.vn/edu/article/3648 | 2026-08-03 / not-stated | ~900 | customer_role=seller, category=shipping |
| 4 | Quy trình giải quyết tranh chấp và xử lý khiếu nại | https://help.shopee.vn/portal/article/77265 | 2026-08-03 / not-stated | ~1.100 | customer_role=both, category=dispute |
| 5 | Chính sách bảo hành sản phẩm mua tại Shopee (Người mua) | https://help.shopee.vn/4/article/79046 | 2026-08-03 / not-stated | ~800 | customer_role=buyer, category=warranty |

**Danh sách kiểm tra quản trị dữ liệu (Data governance checklist):**
- [x] Tập tài liệu (Corpus) chỉ chứa nguồn công khai/được phép dùng và không chứa dữ liệu cá nhân, thông tin đăng nhập hoặc tài liệu nội bộ.
- [x] Mỗi tài liệu có `source_url`, `retrieved_at`, `document_version` (hoặc ngày hiệu lực) trong metadata.
- [x] `sources.csv` khớp một–một với 5 file trong `data/k4_ecommerce/`.
- [x] Field bắt buộc K4 `customer_role` có ít nhất 2 giá trị khác nhau (`buyer`, `seller`, `both`).

### Cấu trúc Metadata (Metadata Schema)

| Trường metadata | Kiểu | Ví dụ giá trị | Tại sao hữu ích cho truy xuất (retrieval)? |
|----------------|------|---------------|--------------------------------------------|
| `doc_id` | string | `shopee-return-refund-buyer` | Định danh ổn định, dùng để xóa / truy vết nguồn |
| `customer_role` | string | `buyer` / `seller` / `both` | **Bắt buộc K4** – cho phép `search_with_filter` loại nhiễu theo đối tượng |
| `category` | string | `returns`, `shipping`, `warranty`, `dispute` | Lọc theo chủ đề chính sách |
| `platform` | string | `shopee` | Dễ mở rộng nếu sau này thêm Lazada/Tiki |
| `language` | string | `vi` | Dự phòng lọc ngôn ngữ |
| `source_url` | string | URL gốc | Minh bạch nguồn, phục vụ báo cáo |
| `retrieved_at` | date | `2026-08-03` | Kiểm soát phiên bản dữ liệu |
| `document_version` | string | `not-stated` | Ghi nhận phiên bản nguồn |

---

## 2. Thiết kế chiến lược (Strategy Design) — Nhóm (15 điểm)

> Mỗi thành viên thử **một chiến lược khác nhau** trên cùng bộ tài liệu; nhóm tổng hợp và so sánh ở đây.

### Phân tích đường cơ sở (Baseline Analysis)

Chạy `ChunkingStrategyComparator().compare()` trên 2-3 tài liệu (sau khi bỏ front matter):

| Tài liệu | Chiến lược (Strategy) | Số lượng Chunk | Độ dài trung bình | Giữ được ngữ cảnh không? |
|-----------|----------|-------------|------------|-------------------|
| return-refund-buyer | FixedSizeChunker | 7 | 190.4 ký tự | Có thể cắt giữa câu / từ do cắt theo độ dài |
| return-refund-buyer | SentenceChunker | 3 | 343.0 ký tự | Giữ trọn vẹn câu, không bị ngắt câu |
| return-refund-buyer | RecursiveChunker | 10 | 101.8 ký tự | Ưu tiên ranh giới đoạn/câu, giữ cấu trúc tự nhiên |
| shipping-fee-return-seller | FixedSizeChunker | 5 | 183.0 ký tự | Kích thước đều nhưng dễ ngắt ngang điều khoản |
| shipping-fee-return-seller | SentenceChunker | 3 | 237.7 ký tự | Đảm bảo tính toàn vẹn của câu |
| shipping-fee-return-seller | RecursiveChunker | 6 | 118.0 ký tự | Phân tách mạch lạc theo mục và danh sách |

> *(Đã chạy `ChunkingStrategyComparator().compare()` thực tế trên 2 tài liệu mẫu sau khi loại bỏ front matter)*

### Chiến lược của từng thành viên

**Thành viên 1 — Nguyễn Kỳ Anh (2A202601558)**  
- **Loại chiến lược:** `ClauseChunker` — chia theo **điều khoản** (custom), so sánh với đường cơ sở `FixedSizeChunker(400, 50)`  
- **Mô tả & lý do chọn cho chủ đề này:**  
  Khảo sát cấu trúc 6 tài liệu Shopee cho thấy **38 gạch đầu dòng + 8 mục đánh số**, trong khi chỉ có 19 heading — đơn vị ngữ nghĩa nhỏ nhất của tài liệu chính sách là *điều khoản* (mỗi điều kiện/ngoại lệ/mốc thời hạn), không phải *section*. `ClauseChunker` tách tới từng điều khoản nhưng vẫn đính kèm tiêu đề tài liệu + tiêu đề mục làm ngữ cảnh, tránh chunk "trơ trọi" mất chủ đề. Khác với `FixedSizeChunker` (cắt cứng theo ký tự, dễ tách rời điều kiện khỏi con số) và `HeadingChunker` của Bách (giữ trọn section, dễ loãng tín hiệu khi câu hỏi chỉ nhắm một điều khoản).
- **Tham số:** `max_chunk_size=600`, `min_chunk_size=80`
- **Kết quả thực tế:** 40 chunks; `paraphrase-multilingual-MiniLM-L12-v2` (local); top-1 đúng gold ở **5/5 query** — vượt baseline `FixedSizeChunker` cùng embedder (4/5 top-3, 3/5 top-1). Chi tiết: `src/NguyenKyAnh-2A202601558/REPORT_CANHAN.md` (Mục 5).

**Thành viên 2 — Ngô Ngọc Quyền (2A202601928)**  
- **Loại chiến lược:** RecursiveChunker  
- **Mô tả & lý do chọn:**  
  Ưu tiên tách theo đoạn (`\n\n`) → dòng → câu, nên giữ được cấu trúc tự nhiên của văn bản chính sách (các mục 1., 2., 3.). Phù hợp với tài liệu Shopee có nhiều tiêu đề và danh sách.  
- **Tham số thực tế:** `chunk_size=450`
- **Kết quả thực tế:** 22 chunks; `text-embedding-3-small`; filtered top-3 chứa gold evidence ở 5/5 query.

**Thành viên 3 — Nguyễn Hà Bách (2A202601592)**  
- **Loại chiến lược:** Heading / Section Chunker (custom)  
- **Mô tả & lý do chọn:**  
  Văn bản chính sách Shopee được viết theo mục rõ ràng (`## 1.`, `## 2.`…). Tách theo heading giúp mỗi chunk chứa trọn một đơn vị ngữ nghĩa (điều kiện, thời hạn, ngoại lệ). Nếu section quá dài thì hạ xuống Recursive. Đây cũng là yêu cầu “ít nhất một thành viên chunk theo heading”.  
- **Tham số thực tế:** `max_chunk_size=800`
- **Code snippet (custom):**
```python
class HeadingChunker:
    def __init__(self, max_chunk_size: int = 600) -> None:
        self.max_chunk_size = max_chunk_size
        self._fallback = RecursiveChunker(chunk_size=max_chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        sections = re.split(r'(?=\n#{1,6}\s|\n\d+[\.\)]\s)', text)
        chunks: list[str] = []
        for section in sections:
            section = section.strip()
            if not section:
                continue
            if len(section) <= self.max_chunk_size:
                chunks.append(section)
            else:
                sub_chunks = self._fallback.chunk(section)
                chunks.extend(sub_chunks)
        return chunks if chunks else [text]
```

---

## 3. Câu hỏi đánh giá & Chất lượng truy xuất (Retrieval Quality) — Nhóm (10 điểm)

### Bộ câu hỏi đánh giá (Benchmark Queries)

Nhóm thống nhất 5 câu hỏi đánh giá trên bộ 5 tài liệu chính sách Shopee:

| # | Câu hỏi (Query) | Câu trả lời chuẩn (Gold Answer) | Document / Chunk chứa thông tin |
|---|-----------------|---------------------------------|---------------------------------|
| 1 | Thời hạn tối đa để người mua gửi yêu cầu THHT trên Shopee? | 15 ngày kể từ khi đơn hàng được cập nhật trạng thái "Giao hàng thành công" (hoặc 24 giờ đối với sản phẩm Hàng tươi sống/Thực phẩm). | `shopee-return-refund-buyer.md` (Mục 2) |
| 2 | Người bán chịu phí VC trả hàng tối đa bao nhiêu từ 01/04/2025? | Tối đa 40.000 VNĐ / đơn hàng hoàn trả thành công theo chính sách điều chỉnh phí từ 01/04/2025. | `shopee-shipping-fee-return-seller.md` (Mục 1 & 2) |
| 3 | Quy trình giải quyết tranh chấp/khiếu nại gồm những bước nào? | Gồm 4 bước chính: (1) Tiếp nhận khiếu nại, (2) Yêu cầu bổ sung bằng chứng (24h), (3) Shopee xem xét & ra quyết định (3-5 ngày), (4) Hoàn tiền hoặc trả hàng. | `shopee-dispute-resolution.md` (Mục 2 & 3) |
| 4 | Điều kiện bảo hành miễn phí khi mua trên Shopee? | Sản phẩm còn thời hạn bảo hành, có tem/phiếu bảo hành hợp lệ, lỗi do nhà sản xuất và không thuộc các trường hợp từ chối (rơi vỡ, vào nước). | `shopee-warranty-buyer.md` (Mục 1-2) |
| 5 | Người bán có bao nhiêu ngày để phản hồi quyết định hoàn tiền? | Người bán có 2 ngày (kể cả thứ 7, CN) để khiếu nại quyết định "Hoàn tiền ngay". | `shopee-return-process-seller.md` (Mục 3) |

### Bảng so sánh kết quả giữa các chiến lược trong nhóm

| # | Câu hỏi | Nguyễn Kỳ Anh (ClauseChunker) | Ngô Ngọc Quyền (Recursive) | Nguyễn Hà Bách (HeadingChunker) | Chiến lược tốt nhất |
|---|---------|---------------------------|----------------------------|---------------------------------|---------------------|
| 1 | Thời hạn tối đa THHT? | Top-1 `shopee-return-refund-buyer` — Score 0.8681 | Top-1 `shopee-return-refund-buyer::chunk_1` — Score 0.6592; evidence top-3 | Top-1 đúng section (`## 2. Thời gian...`) — Score 0.230 | **HeadingChunker** |
| 2 | Phí VC trả hàng từ 01/04/2025? | Top-1 `shopee-shipping-fee-return-seller` — Score 0.6233 | Top-1 `shopee-shipping-fee-return-seller::chunk_0` — Score 0.6668; evidence top-3 | Top-1 đúng file (`# Chính sách phí...`) — Score 0.163 | **Recursive / Heading** |
| 3 | Quy trình giải quyết tranh chấp? | Top-1 `shopee-dispute-resolution` — Score 0.5545 | Top-1 `shopee-dispute-resolution::chunk_0` — Score 0.8141; gold evidence ở top-2 | Top-3 lệch sang file return/shipping — Score 0.177 | **Recursive** |
| 4 | Điều kiện bảo hành miễn phí? | Top-1 `shopee-warranty-buyer` — Score 0.8715 | Top-1 `shopee-warranty-buyer::chunk_0` — Score 0.8148; gold evidence ở top-3 | Top-1 đúng file, lệch section — Score 0.300 | **FixedSize / Recursive** |
| 5 | Thời hạn phản hồi của Người bán? | Top-1 `shopee-return-process-seller` — Score 0.7608 | Top-1 `shopee-return-process-seller::chunk_2` — Score 0.6891; evidence top-3 | Top-2 đúng section — Score 0.190 | **Recursive** |

**Kết quả tổng hợp (Nguyễn Kỳ Anh):** `ClauseChunker` — top-1 đúng gold ở **cả 5/5 câu**, dùng embedder thật `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. So sánh trực tiếp với baseline `FixedSizeChunker(400,50)` trên cùng 5 câu, cùng embedder: baseline chỉ đạt top-3 hit 4/5 (câu 1 trượt hoàn toàn — top-1 lạc sang `shopee-return-process-seller`), còn `ClauseChunker` 5/5 với top-1 đúng ở tất cả. Chi tiết và cách tái lập: `src/NguyenKyAnh-2A202601558/REPORT_CANHAN.md` (Mục 5).

> Điểm của Ngô Ngọc Quyền dùng `text-embedding-3-small`; kết quả HeadingChunker hiện dùng `MockEmbedder`; kết quả Nguyễn Kỳ Anh dùng `paraphrase-multilingual-MiniLM-L12-v2` (local). Cột “tốt nhất” là kết luận tạm thời và chỉ nên chốt sau khi cả ba strategy chạy cùng embedder.

**Tổng quan đánh giá:**
- **HeadingChunker (Nguyễn Hà Bách):** Giữ trọn ngữ cảnh theo mục/tiêu đề Markdown (`## 1.`, `## 2.`), giúp chunk hoàn toàn độc lập và không bị đứt đoạn điều kiện.
- **RecursiveChunker (Ngô Ngọc Quyền):** Đạt điểm tổng hợp ổn định nhất trên cả 5 query nhờ tính linh hoạt theo phân cấp separator (`\n\n` -> `\n` -> `. `).
- **ClauseChunker (Nguyễn Kỳ Anh):** Chia theo từng điều khoản (bullet/mục đánh số), đính kèm tiêu đề tài liệu + tiêu đề mục làm ngữ cảnh; đạt top-1 đúng gold ở cả 5/5 câu, vượt baseline `FixedSizeChunker` cùng embedder (4/5, câu 1 trượt hoàn toàn) — cho thấy tách nhỏ tới cấp điều khoản giúp tín hiệu tập trung hơn khi câu hỏi chỉ nhắm vào một điều kiện/mốc cụ thể.

---

## 4. Phân tích lỗi & Bài học nhóm (Demo & Group Reflection) — Nhóm (5 điểm)

### Phân tích trường hợp thất bại (Failure Case Analysis)

- **Trường hợp thất bại:** Query 3 (*"Quy trình giải quyết tranh chấp/khiếu nại gồm những bước nào?"*) ở chiến lược HeadingChunker không trả về đúng file `shopee-dispute-resolution.md` trong Top-1.
- **Nguyên nhân chính (Root Cause):**
  1. **Đặc điểm Embedder:** `MockEmbedder` chỉ dựa trên độ trùng ký tự/từ khóa giả lập, các từ phổ biến như *"khiếu nại"*, *"trả hàng"* xuất hiện ở nhiều file chính sách khác nhau gây nhiễu.
  2. **Kích thước chunk:** HeadingChunker tạo các chunk trọn vẹn theo mục, khiến một số chunk dài bị rải rác mật độ từ khóa hơn các chunk nhỏ.
- **Giải pháp khắc phục:**
  - Chuyển sang mô hình nhúng ngữ nghĩa thực tế (`EMBEDDING_PROVIDER=local` sử dụng `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`).
  - Áp dụng lọc siêu dữ liệu trước khi truy xuất: `search_with_filter(query, metadata_filter={"category": "dispute"})`.

### Bài học rút ra (Key Takeaways)

1. **Heading Chunking tối ưu cho tài liệu cấu trúc:** Với các văn bản chính sách/FAQ có tiêu đề rõ ràng, chunking theo Heading giúp giữ nguyên vẹn nội dung điều khoản.
2. **Metadata filtering tăng cường độ chính xác:** Sử dụng bộ lọc `customer_role` (buyer/seller) và `category` giúp loại bỏ triệt để các tài liệu không liên quan trước khi tính độ tương đồng.
3. **Mô hình nhúng là yếu tố quyết định:** Tách chunk hợp lý chỉ phát huy tác dụng tốt nhất khi đi kèm mô hình Embedding đa ngôn ngữ có khả năng hiểu ngữ nghĩa thực sự.
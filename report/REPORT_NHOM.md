# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** K4-Ecommerce-Shopee  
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
| return-refund-buyer | FixedSizeChunker | *điền sau khi chạy* | *điền* | Có thể cắt giữa câu |
| return-refund-buyer | SentenceChunker | *điền* | *điền* | Giữ trọn câu |
| return-refund-buyer | RecursiveChunker | *điền* | *điền* | Ưu tiên đoạn/câu |
| shipping-fee-return-seller | FixedSizeChunker | *điền* | *điền* | |
| shipping-fee-return-seller | SentenceChunker | *điền* | *điền* | |
| shipping-fee-return-seller | RecursiveChunker | *điền* | *điền* | |

> *(Nhóm chạy baseline trước khi chọn strategy cá nhân và điền số liệu thật vào bảng trên.)*

### Chiến lược của từng thành viên

**Thành viên 1 — Nguyễn Kỳ Anh (2A202601558)**  
- **Loại chiến lược:** FixedSizeChunker (có overlap)  
- **Mô tả & lý do chọn cho chủ đề này:**  
  Chiến lược đơn giản, kích thước chunk đều, dễ kiểm soát. Phù hợp để làm baseline so sánh. Overlap giúp giảm việc cắt mất điều kiện/ngoại lệ quan trọng trong chính sách đổi trả.  
- **Tham số dự kiến:** `chunk_size=400`, `overlap=50`

**Thành viên 2 — Ngô Ngọc Quyền (2A202601928)**  
- **Loại chiến lược:** RecursiveChunker  
- **Mô tả & lý do chọn:**  
  Ưu tiên tách theo đoạn (`\n\n`) → dòng → câu, nên giữ được cấu trúc tự nhiên của văn bản chính sách (các mục 1., 2., 3.). Phù hợp với tài liệu Shopee có nhiều tiêu đề và danh sách.  
- **Tham số dự kiến:** `chunk_size=450` (hoặc mặc định của class)

**Thành viên 3 — Nguyễn Hà Bách (2A202601592)**  
- **Loại chiến lược:** Heading / Section Chunker (custom)  
- **Mô tả & lý do chọn:**  
  Văn bản chính sách Shopee được viết theo mục rõ ràng (`## 1.`, `## 2.`…). Tách theo heading giúp mỗi chunk chứa trọn một đơn vị ngữ nghĩa (điều kiện, thời hạn, ngoại lệ). Nếu section quá dài thì hạ xuống Recursive. Đây cũng là yêu cầu “ít nhất một thành viên chunk theo heading”.  
- **Code snippet (custom):**
```python
class HeadingChunker:
    def __init__(self, max_chunk_size=600):
        self.max_chunk_size = max_chunk_size

    def chunk(self, text: str) -> list[str]:
        # Tách theo dòng bắt đầu bằng # hoặc ## hoặc số thứ tự 1. 2. 3.
        # Nếu section > max_chunk_size thì gọi RecursiveChunker
        ...
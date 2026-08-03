from __future__ import annotations

import math
import re


class FixedSizeChunker:
    """
    Split text into fixed-size chunks with optional overlap.

    Rules:
        - Each chunk is at most chunk_size characters long.
        - Consecutive chunks share overlap characters.
        - The last chunk contains whatever remains.
        - If text is shorter than chunk_size, return [text].
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        step = self.chunk_size - self.overlap
        chunks: list[str] = []
        for start in range(0, len(text), step):
            chunk = text[start : start + self.chunk_size]
            chunks.append(chunk)
            if start + self.chunk_size >= len(text):
                break
        return chunks


class SentenceChunker:
    """
    Split text into chunks of at most max_sentences_per_chunk sentences.

    Sentence detection: split on ". ", "! ", "? " or ".\n".
    Strip extra whitespace from each chunk.
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    # Tách sau ". ", "! ", "? " hoặc ".\n" nhưng GIỮ LẠI dấu câu ở cuối mỗi câu.
    _SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])[ \n]")

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []

        sentences = [s.strip() for s in self._SENTENCE_BOUNDARY.split(text)]
        sentences = [s for s in sentences if s]
        if not sentences:
            return []

        step = self.max_sentences_per_chunk
        return [" ".join(sentences[i : i + step]) for i in range(0, len(sentences), step)]


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.

    Default separator priority:
        ["\n\n", "\n", ". ", " ", ""]
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []
        return self._split(text, self.separators)

    def _split(self, current_text: str, remaining_separators: list[str]) -> list[str]:
        # Base case 1: đoạn đã đủ nhỏ.
        if len(current_text) <= self.chunk_size:
            return [current_text] if current_text.strip() else []

        # Base case 2: hết separator (hoặc separators rỗng ngay từ đầu) -> cắt cứng.
        if not remaining_separators:
            return [
                current_text[i : i + self.chunk_size]
                for i in range(0, len(current_text), self.chunk_size)
            ]

        separator, rest = remaining_separators[0], remaining_separators[1:]
        # Separator "" nghĩa là cắt theo từng ký tự -> dùng luôn cơ chế cắt cứng.
        if separator == "":
            return self._split(current_text, [])

        pieces = current_text.split(separator)
        if len(pieces) == 1:
            # Separator không xuất hiện: thử separator ưu tiên thấp hơn.
            return self._split(current_text, rest)

        # Gộp các mảnh liền kề khi còn vừa chunk_size, mảnh nào vẫn quá dài thì đệ quy.
        chunks: list[str] = []
        buffer = ""
        for piece in pieces:
            candidate = f"{buffer}{separator}{piece}" if buffer else piece
            if len(candidate) <= self.chunk_size:
                buffer = candidate
                continue

            if buffer:
                chunks.append(buffer)
                buffer = ""
            if len(piece) <= self.chunk_size:
                buffer = piece
            else:
                chunks.extend(self._split(piece, rest))

        if buffer:
            chunks.append(buffer)
        return [c for c in chunks if c.strip()]


class HeadingChunker:
    """
    Chiến lược chia nhỏ TUỲ CHỈNH cho tài liệu chính sách TMĐT (biến thể K4).

    Lý do thiết kế: tài liệu chính sách Shopee được viết theo mục đánh số rõ ràng
    (`## 1. Nguyên tắc chung`, `## 2. Thời gian tối đa...`), và mỗi mục là một đơn
    vị ngữ nghĩa trọn vẹn — điều kiện, thời hạn và ngoại lệ luôn đi cùng nhau.
    Cắt cứng theo số ký tự tách tiêu đề mục khỏi con số nằm dưới nó, khiến chunk
    truy xuất được mất đi chính từ khoá mô tả nội dung.

    Cách hoạt động:
        - Tách văn bản tại mỗi dòng bắt đầu bằng "## ", GIỮ heading trong chunk.
        - Chèn tiêu đề tài liệu ("# ...") vào đầu mỗi chunk để không mất ngữ cảnh
          tài liệu khi chunk bị tách rời khỏi nguồn.
        - Mục nào dài hơn max_chunk_size thì hạ xuống RecursiveChunker.
    """

    _HEADING = re.compile(r"^##\s+.*$", re.MULTILINE)
    _DOC_TITLE = re.compile(r"^#\s+(.+)$", re.MULTILINE)

    def __init__(self, max_chunk_size: int = 600, include_doc_title: bool = True) -> None:
        self.max_chunk_size = max_chunk_size
        self.include_doc_title = include_doc_title

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []

        doc_title = ""
        if self.include_doc_title:
            match = self._DOC_TITLE.search(text)
            if match:
                doc_title = match.group(1).strip()

        # Vị trí bắt đầu của từng heading "## " -> cắt văn bản thành các section.
        starts = [m.start() for m in self._HEADING.finditer(text)]
        if not starts:
            # Không có heading (ví dụ file .txt thuần): quay về chiến lược đệ quy.
            sections = RecursiveChunker(chunk_size=self.max_chunk_size).chunk(text)
        else:
            bounds = starts + [len(text)]
            sections = [text[bounds[i] : bounds[i + 1]].strip() for i in range(len(starts))]
            preamble = text[: starts[0]].strip()
            # Phần mở đầu trước heading đầu tiên (thường chỉ là "# Tiêu đề") chỉ giữ
            # lại khi nó thực sự mang nội dung, tránh tạo chunk rác.
            if preamble and len(preamble.splitlines()) > 1:
                sections.insert(0, preamble)

        chunks: list[str] = []
        for section in sections:
            if not section.strip():
                continue
            for piece in self._fit(section):
                chunks.append(self._with_title(piece, doc_title))
        return chunks

    def _fit(self, section: str) -> list[str]:
        """Giữ nguyên section nếu vừa; nếu quá dài thì tái dùng RecursiveChunker."""
        if len(section) <= self.max_chunk_size:
            return [section]
        return RecursiveChunker(chunk_size=self.max_chunk_size).chunk(section)

    def _with_title(self, piece: str, doc_title: str) -> str:
        """Gắn tiêu đề tài liệu vào chunk (nếu chunk chưa tự chứa tiêu đề đó)."""
        if not doc_title or piece.lstrip().startswith("# "):
            return piece
        return f"{doc_title}\n{piece}"


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    cosine_similarity = dot(a, b) / (||a|| * ||b||)

    Returns 0.0 if either vector has zero magnitude.
    """
    norm_a = math.sqrt(_dot(vec_a, vec_a))
    norm_b = math.sqrt(_dot(vec_b, vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return _dot(vec_a, vec_b) / (norm_a * norm_b)


class ChunkingStrategyComparator:
    """Run all built-in chunking strategies and compare their results."""

    def compare(self, text: str, chunk_size: int = 200) -> dict:
        strategies = {
            "fixed_size": FixedSizeChunker(chunk_size=chunk_size, overlap=50).chunk(text),
            "by_sentences": SentenceChunker(max_sentences_per_chunk=3).chunk(text),
            "recursive": RecursiveChunker(chunk_size=chunk_size).chunk(text),
        }

        comparison: dict = {}
        for name, chunks in strategies.items():
            total = sum(len(c) for c in chunks)
            comparison[name] = {
                "count": len(chunks),
                "avg_length": round(total / len(chunks), 2) if chunks else 0.0,
                "chunks": chunks,
            }
        return comparison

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


class ClauseChunker:
    """
    Chiến lược chia nhỏ TUỲ CHỈNH theo ĐIỀU KHOẢN — Nguyễn Kỳ Anh (2A202601558).

    Lý do thiết kế cho chủ đề chính sách TMĐT (biến thể K4): khảo sát bộ tài liệu
    Shopee của nhóm cho thấy mỗi *điều kiện, ngoại lệ hoặc mốc thời hạn* được viết
    thành MỘT gạch đầu dòng hoặc MỘT mục đánh số riêng (đo được: 38 bullet + 8 mục
    đánh số trên 6 tài liệu). Đây mới là đơn vị ngữ nghĩa nhỏ nhất mà người dùng
    hỏi tới ("phí tối đa bao nhiêu", "trường hợp nào không phải chịu phí"), chứ
    không phải cả section.

    Khác biệt so với hai chiến lược còn lại của nhóm:
        - FixedSizeChunker cắt cứng theo ký tự -> tách rời điều kiện khỏi con số.
        - Chunk theo heading giữ trọn section -> một chunk gộp nhiều điều khoản
          khác nhau, làm loãng tín hiệu khi câu hỏi chỉ nhắm vào một điều khoản.
        - ClauseChunker gom từng điều khoản thành chunk riêng, nhưng vẫn ĐÍNH KÈM
          tiêu đề mục ("## 2. Thời gian tối đa...") vào mỗi chunk để không mất ngữ
          cảnh — đây là điểm mấu chốt: điều khoản đứng một mình thường thiếu chủ đề.

    Tham số:
        max_chunk_size: trần độ dài; điều khoản dài hơn sẽ hạ xuống RecursiveChunker.
        min_chunk_size: các điều khoản quá ngắn được gộp với nhau để tránh chunk vụn.
    """

    _HEADING = re.compile(r"^##+\s+.*$")
    _CLAUSE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+")

    def __init__(self, max_chunk_size: int = 600, min_chunk_size: int = 80) -> None:
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []

        doc_title = ""
        title_match = re.search(r"^#\s+(.+)$", text, flags=re.MULTILINE)
        if title_match:
            doc_title = title_match.group(1).strip()

        groups: list[list[str]] = []   # mỗi group = [heading ngữ cảnh, nội dung]
        heading = ""
        buffer: list[str] = []

        def flush() -> None:
            if buffer:
                groups.append([heading, "\n".join(buffer)])
                buffer.clear()

        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("# "):
                continue
            if self._HEADING.match(stripped):
                flush()
                heading = stripped          # đổi mục -> đổi ngữ cảnh
                continue
            if self._CLAUSE.match(line):
                flush()                     # mỗi điều khoản mở một chunk mới
            buffer.append(stripped)
        flush()

        # Gộp các điều khoản quá ngắn NẰM CÙNG một mục để tránh chunk vụn.
        merged: list[list[str]] = []
        for head, body in groups:
            if merged and merged[-1][0] == head and len(merged[-1][1]) < self.min_chunk_size:
                merged[-1][1] = f"{merged[-1][1]}\n{body}"
            else:
                merged.append([head, body])

        chunks: list[str] = []
        for head, body in merged:
            context = "\n".join(part for part in (doc_title, head) if part)
            for piece in self._fit(body):
                chunks.append(f"{context}\n{piece}" if context else piece)
        return [c for c in chunks if c.strip()]

    def _fit(self, body: str) -> list[str]:
        """Giữ nguyên điều khoản nếu vừa; quá dài thì tái dùng RecursiveChunker."""
        if len(body) <= self.max_chunk_size:
            return [body]
        return RecursiveChunker(chunk_size=self.max_chunk_size).chunk(body)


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

from __future__ import annotations

import math
import re


class FixedSizeChunker:
    """
    Split text into fixed-size chunks with optional overlap.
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
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        pattern = r'(?<=[.!?])\s+'
        sentences = [s.strip() for s in re.split(pattern, text) if s.strip()]
        limit = self.max_sentences_per_chunk
        return [
            " ".join(sentences[i : i + limit])
            for i in range(0, len(sentences), limit)
        ]


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        parts = self._split(text, self.separators)
        return [p.strip() for p in parts if p.strip()]

    def _split(self, current_text: str, remaining_separators: list[str]) -> list[str]:
        if len(current_text) <= self.chunk_size:
            return [current_text]

        if not remaining_separators or remaining_separators[0] == "":
            step = self.chunk_size
            return [
                current_text[i : i + step]
                for i in range(0, len(current_text), step)
            ]

        sep = remaining_separators[0]
        rest_seps = remaining_separators[1:]

        if sep not in current_text:
            return self._split(current_text, rest_seps)

        pieces = current_text.split(sep)
        chunks: list[str] = []
        current = ""

        for piece in pieces:
            candidate = (current + sep + piece) if current else piece
            if len(candidate) <= self.chunk_size:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                if len(piece) > self.chunk_size:
                    chunks.extend(self._split(piece, rest_seps))
                    current = ""
                else:
                    current = piece

        if current:
            chunks.append(current)

        return chunks


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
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
            "fixed_size": FixedSizeChunker(chunk_size=chunk_size, overlap=50),
            "by_sentences": SentenceChunker(max_sentences_per_chunk=3),
            "recursive": RecursiveChunker(chunk_size=chunk_size),
        }
        result = {}
        for name, chunker in strategies.items():
            chunks = chunker.chunk(text)
            count = len(chunks)
            avg_length = (sum(len(c) for c in chunks) / count) if count > 0 else 0.0
            result[name] = {
                "count": count,
                "avg_length": avg_length,
                "chunks": chunks,
            }
        return result

class HeadingChunker:
    """
    Tách văn bản theo heading (Markdown # / ## hoặc mục số 1. 2. 3.).
    Nếu một section dài hơn max_chunk_size thì hạ xuống RecursiveChunker.
    Đây là strategy riêng của Nguyễn Hà Bách.
    """

    def __init__(self, max_chunk_size: int = 600) -> None:
        self.max_chunk_size = max_chunk_size
        self._fallback = RecursiveChunker(chunk_size=max_chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []

        # Tách theo dòng bắt đầu bằng #, ##, ### hoặc số thứ tự (1. 2. 3. / 1) 2) ...)
        pattern = r'(?=^#{1,6}\s|\n(?=\d+[\.\)]\s)|(?<=\n)(?=[A-ZÀ-Ỹ][^\n]{0,40}\n={3,})|(?<=\n)(?=[A-ZÀ-Ỹ][^\n]{0,40}\n-{3,}))'
        # Cách đơn giản và ổn định hơn cho chính sách Shopee:
        sections = re.split(r'(?=\n#{1,6}\s|\n\d+[\.\)]\s)', text)

        chunks: list[str] = []
        for section in sections:
            section = section.strip()
            if not section:
                continue
            if len(section) <= self.max_chunk_size:
                chunks.append(section)
            else:
                # Section quá dài → cắt bằng Recursive, gắn lại tiêu đề nếu có
                sub_chunks = self._fallback.chunk(section)
                chunks.extend(sub_chunks)

        return chunks if chunks else [text]
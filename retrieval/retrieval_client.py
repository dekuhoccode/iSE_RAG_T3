import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np

from ai_client import BaseAIClient, VertexAIClient
from schema import Chunk, RetrievedChunk, format_chunk_text_with_title

DEFAULT_BM25_K1: float = 1.5
DEFAULT_BM25_B: float = 0.75
DEFAULT_RRF_ALPHA: float = 0.5
DEFAULT_RRF_K: int = 60
SCORE_SCALE_NORMALIZED: str = "normalized_0_1"


def normalize_bm25_scores(
    raw_scores: list[float],
    max_theoretical_score: float,
) -> list[float]:
    """Chuẩn hóa điểm BM25 về ``[0.0, 1.0]`` theo cận trên lý thuyết của chính câu truy vấn."""
    if max_theoretical_score <= 0.0:
        return [0.0] * len(raw_scores)
    return [max(0.0, min(1.0, float(s) / max_theoretical_score)) for s in raw_scores]


def normalize_dense_scores(raw_scores: list[float]) -> list[float]:
    """Chuẩn hóa điểm Cosine Similarity về ``[0.0, 1.0]`` (giữ nguyên miền dương, clip âm về 0)."""
    return [max(0.0, min(1.0, float(s))) for s in raw_scores]


def normalize_rrf_scores(
    raw_scores: list[float],
    rrf_k: int = DEFAULT_RRF_K,
) -> list[float]:
    """Chuẩn hóa điểm Hybrid RRF về ``[0.0, 1.0]`` theo điểm trần lý thuyết ``1 / (rrf_k + 1)``."""
    scale = rrf_k + 1.0
    if scale <= 0.0:
        return [0.0] * len(raw_scores)
    return [max(0.0, min(1.0, float(s) * scale)) for s in raw_scores]


def normalize_legacy_retrieved_chunks(
    method: str,
    retrieved_chunks: list[dict],
    rrf_k: int = DEFAULT_RRF_K,
) -> tuple[list[RetrievedChunk], bool]:
    """Chuyển đổi bản ghi chunk từ checkpoint cũ (chưa chuẩn hóa) về thang ``[0.0, 1.0]``.

    - Với ``dense`` và ``hybrid`` (RRF mặc định): quy đổi chính xác 100% không cần gọi API.
    - Với ``bm25``: trả về ``([], False)`` để caller tính lại cục bộ (không tốn API) với cận trên IDF.
    """
    if method == "bm25":
        return [], False

    converted: list[RetrievedChunk] = []
    for chunk in retrieved_chunks:
        raw = float(chunk.get("raw_score", chunk["score"]))
        if method == "dense":
            norm = normalize_dense_scores([raw])[0]
        elif method == "hybrid":
            norm = normalize_rrf_scores([raw], rrf_k=rrf_k)[0]
        else:
            return [], False
        updated: RetrievedChunk = {
            "chunk_id": str(chunk["chunk_id"]),
            "doc_id": str(chunk["doc_id"]),
            "title": str(chunk.get("title", "")),
            "text": str(chunk["text"]),
            "score": float(norm),
            "raw_score": float(raw),
        }
        converted.append(updated)
    return converted, True


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def _load_chunks(documents: str | Path | list[str | Path | Chunk]) -> list[Chunk]:
    """Đọc danh sách Chunk từ file .jsonl, danh sách file tài liệu, hoặc danh sách chuỗi/Chunk."""
    if isinstance(documents, (str, Path)):
        lines = Path(documents).read_text(encoding="utf-8").splitlines()
        return [Chunk.from_dict(json.loads(line)) for line in lines if line.strip()]

    chunks: list[Chunk] = []
    for i, item in enumerate(documents):
        if isinstance(item, Chunk):
            chunks.append(item)
        elif isinstance(item, Path) or (
            isinstance(item, str) and "\n" not in item and len(item) < 260 and Path(item).is_file()
        ):
            path = Path(item)
            text = path.read_text(encoding="utf-8")
            chunks.append(Chunk(path.stem, path.stem, path.stem, text, 0, len(text)))
        else:
            text = str(item)
            chunks.append(Chunk(f"doc_{i}", f"doc_{i}", "", text, 0, len(text)))
    return chunks


def _format_top_k(
    chunks: list[Chunk],
    scores: list[float],
    top_k: int,
    raw_scores: list[float] | None = None,
) -> list[RetrievedChunk]:
    rank_by = raw_scores if raw_scores is not None else scores
    ranked_indices = sorted(range(len(chunks)), key=lambda i: rank_by[i], reverse=True)[:top_k]
    return [
        {
            "chunk_id": chunks[i].chunk_id,
            "doc_id": chunks[i].doc_id,
            "title": chunks[i].title,
            "text": chunks[i].text,
            "score": float(scores[i]),
            "raw_score": float(rank_by[i]),
        }
        for i in ranked_indices
    ]


class RetrievalClient:
    """Client tối giản cho các bước embed và retrieval (BM25, Dense, Hybrid RRF)."""

    def __init__(
        self,
        ai_client: BaseAIClient | None = None,
        embedding_model: str = "gemini-embedding-001",
    ) -> None:
        self.ai_client = ai_client or VertexAIClient(role="embed")
        self.embedding_model = embedding_model

    def embed_text(self, text: str) -> list[float]:
        """Tạo vector embedding cho một đoạn văn bản."""
        return self.ai_client.embed(text, model=self.embedding_model)[0]

    def _load_vectors(
        self,
        chunks: list[Chunk],
        vectors: np.ndarray | list[list[float]] | str | Path | None,
    ) -> np.ndarray:
        """Đọc ma trận vector từ file .npz/.npy, mảng truyền vào, hoặc tự embed nếu chưa có."""
        if vectors is None:
            raw = self.ai_client.embed(
                [format_chunk_text_with_title(c.title, c.text) for c in chunks],
                model=self.embedding_model,
            )
            return np.asarray(raw, dtype=np.float32)

        if isinstance(vectors, (str, Path)):
            path = Path(vectors)
            if path.suffix == ".npz":
                data = np.load(path)
                for key in ("vectors", "embeddings"):
                    if key in data:
                        return np.asarray(data[key], dtype=np.float32)
                return np.asarray(data[data.files[0]], dtype=np.float32)
            return np.asarray(np.load(path), dtype=np.float32)

        return np.asarray(vectors, dtype=np.float32)

    def _bm25_scores_with_bound(
        self,
        query: str,
        chunks: list[Chunk],
        k1: float = DEFAULT_BM25_K1,
        b: float = DEFAULT_BM25_B,
    ) -> tuple[list[float], float]:
        """Tính điểm Okapi BM25 gốc và cận trên lý thuyết của câu truy vấn để chuẩn hóa về [0, 1]."""
        n = len(chunks)
        if n == 0:
            return [], 0.0

        tokenized_docs = [
            _tokenize(format_chunk_text_with_title(c.title, c.text)) for c in chunks
        ]
        doc_lens = [len(tokens) for tokens in tokenized_docs]
        avgdl = sum(doc_lens) / n or 1.0

        # Đếm số tài liệu chứa mỗi từ (document frequency)
        df: Counter[str] = Counter()
        term_freqs: list[Counter[str]] = []
        for tokens in tokenized_docs:
            tf = Counter(tokens)
            term_freqs.append(tf)
            df.update(tf.keys())

        query_terms = _tokenize(query)
        max_idf = math.log((n + 0.5) / 0.5 + 1.0)
        max_theoretical_score = 0.0
        scores = [0.0] * n
        for term in query_terms:
            if term not in df:
                max_theoretical_score += max_idf * (k1 + 1.0)
                continue
            idf = math.log((n - df[term] + 0.5) / (df[term] + 0.5) + 1.0)
            max_theoretical_score += idf * (k1 + 1.0)
            for i, tf in enumerate(term_freqs):
                f = tf[term]
                if f == 0:
                    continue
                denom = f + k1 * (1.0 - b + b * doc_lens[i] / avgdl)
                scores[i] += idf * (f * (k1 + 1.0)) / denom

        return scores, max_theoretical_score

    def _bm25_scores(
        self,
        query: str,
        chunks: list[Chunk],
        k1: float = DEFAULT_BM25_K1,
        b: float = DEFAULT_BM25_B,
    ) -> list[float]:
        """Tính điểm Okapi BM25 gốc cho toàn bộ chunks."""
        scores, _ = self._bm25_scores_with_bound(query=query, chunks=chunks, k1=k1, b=b)
        return scores

    def _dense_scores(self, query: str, doc_vectors: np.ndarray) -> list[float]:
        """Tính điểm Cosine Similarity giữa vector truy vấn và ma trận vector tài liệu."""
        if len(doc_vectors) == 0:
            return []

        query_vec = np.asarray(self.embed_text(query), dtype=np.float32)
        norms = np.linalg.norm(doc_vectors, axis=1) * np.linalg.norm(query_vec)
        dots = doc_vectors @ query_vec
        scores = np.divide(
            dots,
            norms,
            out=np.zeros(len(doc_vectors), dtype=np.float32),
            where=norms > 0,
        )
        return scores.tolist()

    def bm25_retrieve(
        self,
        query: str,
        documents: str | Path | list[str | Path | Chunk],
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        """Truy xuất top-k đoạn văn bản bằng Okapi BM25 (điểm ``score`` chuẩn hóa về ``[0, 1]``)."""
        chunks = _load_chunks(documents)
        raw_scores, max_score = self._bm25_scores_with_bound(query, chunks)
        norm_scores = normalize_bm25_scores(raw_scores, max_score)
        return _format_top_k(chunks, norm_scores, top_k, raw_scores=raw_scores)

    def dense_retrieve(
        self,
        query: str,
        documents: str | Path | list[str | Path | Chunk],
        vectors: np.ndarray | list[list[float]] | str | Path | None = None,
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        """Truy xuất top-k đoạn văn bản bằng Dense Retrieval (điểm ``score`` chuẩn hóa về ``[0, 1]``)."""
        chunks = _load_chunks(documents)
        doc_vectors = self._load_vectors(chunks, vectors)
        raw_scores = self._dense_scores(query, doc_vectors)
        norm_scores = normalize_dense_scores(raw_scores)
        return _format_top_k(chunks, norm_scores, top_k, raw_scores=raw_scores)

    def hybrid_retrieve(
        self,
        query: str,
        documents: str | Path | list[str | Path | Chunk],
        vectors: np.ndarray | list[list[float]] | str | Path | None = None,
        top_k: int = 5,
        alpha: float = DEFAULT_RRF_ALPHA,
        rrf_k: int = DEFAULT_RRF_K,
    ) -> list[RetrievedChunk]:
        """Hybrid Retrieval 50:50 bằng Reciprocal Rank Fusion (Cormack et al., SIGIR 2009).

        Công thức gốc:
            raw_score(d) = (1 - alpha) / (rrf_k + rank_bm25(d)) + alpha / (rrf_k + rank_dense(d))
        Điểm chuẩn hóa về ``[0, 1]``:
            score(d) = clip(raw_score(d) * (rrf_k + 1), 0.0, 1.0)
        Mặc định alpha = 0.5 (50% BM25, 50% Dense), rrf_k = 60.
        """
        chunks = _load_chunks(documents)
        doc_vectors = self._load_vectors(chunks, vectors)

        bm25_scores = self._bm25_scores(query, chunks)
        dense_scores = self._dense_scores(query, doc_vectors)

        # Chuyển điểm số thành thứ hạng 1-based (rank 1 là cao nhất)
        bm25_order = sorted(range(len(chunks)), key=lambda i: bm25_scores[i], reverse=True)
        dense_order = sorted(range(len(chunks)), key=lambda i: dense_scores[i], reverse=True)

        bm25_ranks = {idx: rank for rank, idx in enumerate(bm25_order, start=1)}
        dense_ranks = {idx: rank for rank, idx in enumerate(dense_order, start=1)}

        raw_hybrid_scores = [
            (1.0 - alpha) / (rrf_k + bm25_ranks[i]) + alpha / (rrf_k + dense_ranks[i])
            for i in range(len(chunks))
        ]
        norm_hybrid_scores = normalize_rrf_scores(raw_hybrid_scores, rrf_k=rrf_k)
        return _format_top_k(chunks, norm_hybrid_scores, top_k, raw_scores=raw_hybrid_scores)

from __future__ import annotations

import argparse
import json
import math
import random
import re
import signal
import threading
import time
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, TypeVar

import numpy as np

from ai_client import (
    FatalAPIError,
    QwenAIClient,
    RateLimitConfig,
    VertexAIClient,
    VertexRateLimiter,
    configure_global_vertex_limiter,
    get_configured_model,
)
from eval.analyze_results import run_offline_analysis
from eval.loader import (
    BENCHMARK_SUITES,
    get_dataset_config,
    list_supported_datasets,
    load_chunks,
    load_test_samples,
)
from eval.metrics import (
    calc_chunk_contains_answer,
    calc_exact_match,
    calc_retrieval_metrics,
    extract_answer,
)
from eval.reporter import GENERATION_MODE_LABELS, export_evaluation_outputs
from generation import GenerationClient
from indexing import IndexStore
from retrieval.retrieval_client import (
    DEFAULT_BM25_B,
    DEFAULT_BM25_K1,
    DEFAULT_RRF_ALPHA,
    DEFAULT_RRF_K,
    SCORE_SCALE_NORMALIZED,
    normalize_bm25_scores,
    normalize_dense_scores,
    normalize_rrf_scores,
)
from schema import Chunk, EvalSample, RetrievedChunk, format_chunk_text_with_title

DEFAULT_SUITE = "wiki18"
DEFAULT_DATASETS = ["nq", "triviaqa", "bioasq", "popqa"]
RETRIEVERS = ("bm25", "dense", "hybrid")
GENERATION_MODES = ("no_rag", "standard_rag", "answer_refinement", "astute_rag")

DEFAULT_QWEN_OUTPUT_DIR = "outputs_wiki18/qwen"
DEFAULT_GEMINI_OUTPUT_DIR = "outputs_wiki18/gemini"
DEFAULT_INDEX_ROOT = "storage_wiki18"

DEFAULT_GEMINI_MODEL = get_configured_model("GEMINI_GEN_MODEL", "gemini-2.5-flash-lite")
DEFAULT_VERTEX_JUDGE_MODEL = get_configured_model("GEMINI_JUDGE_MODEL", "gemini-3.8-flash")
DEFAULT_EMBEDDING_MODEL = get_configured_model("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")

# Ngưỡng mặc định bảo vệ GCP project khỏi bị flag/suspend do bắn burst quá nhanh
DEFAULT_VERTEX_RPM = 15.0
DEFAULT_VERTEX_MAX_CONCURRENCY = 2
DEFAULT_VERTEX_MIN_INTERVAL = 2.5
DEFAULT_VERTEX_JITTER_MIN = 0.3
DEFAULT_VERTEX_JITTER_MAX = 1.0
DEFAULT_VERTEX_COOLDOWN_429 = 30.0
DEFAULT_VERTEX_MAX_CONSECUTIVE_429 = 5

T = TypeVar("T")

_PRINT_LOCK = threading.Lock()


def log(message: str) -> None:
    """In log an toàn đa luồng, tự flush ngay lập tức."""
    with _PRINT_LOCK:
        print(message, flush=True)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Đọc tham số dòng lệnh cho pipeline đánh giá chuẩn best-practice trên wiki18_benchmarks."""
    parser = argparse.ArgumentParser(
        description=(
            "Pipeline đánh giá Retrieval + Generation song song đa nhánh (Qwen / Gemini) "
            "cho bộ wiki18_benchmarks với chuẩn hóa tiêu đề (# Title), IndexStore tích hợp, "
            "và bộ giới hạn lưu lượng toàn cục (RPM + Concurrency + Jitter + Circuit Breaker) "
            "bảo vệ project Google Cloud Vertex AI."
        )
    )
    # --- Cấu hình bộ dữ liệu ---
    parser.add_argument(
        "--suite",
        default=DEFAULT_SUITE,
        choices=sorted(BENCHMARK_SUITES.keys()),
        help=f"Bộ benchmark sử dụng: 'wiki18' hoặc 'astute' (mặc định: {DEFAULT_SUITE}).",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=DEFAULT_DATASETS,
        help="Danh sách dataset cần đánh giá (mặc định: nq triviaqa bioasq popqa).",
    )
    parser.add_argument(
        "--branches",
        nargs="+",
        default=["qwen", "gemini"],
        choices=["qwen", "gemini"],
        help="Các nhánh model cần chạy song song (mặc định: qwen gemini).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số câu hỏi mỗi dataset (ví dụ: --limit 5 để chạy smoke test).",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Số lượng chunk truy xuất top-K (mặc định: 5).",
    )
    parser.add_argument(
        "--rag-retriever",
        default="auto",
        choices=["auto", "bm25", "dense", "hybrid"],
        help="Phương pháp retrieval làm ngữ cảnh cho Generation (mặc định: auto theo Overall).",
    )
    parser.add_argument(
        "--selection-metric",
        default="all",
        choices=["all", "labeled"],
        help=(
            "Tiêu chí chọn retriever Overall khi --rag-retriever=auto: 'all' (tính trên mọi câu) "
            "hoặc 'labeled' (chỉ tính trên nhóm câu có TargetDocIds). Mặc định: all."
        ),
    )
    parser.add_argument(
        "--astute-t",
        type=int,
        default=1,
        help="Số vòng lặp hợp nhất t của ASTUTE RAG (mặc định: 1).",
    )

    # --- Thư mục Index & Output tách biệt hoàn toàn khỏi bộ cũ ---
    parser.add_argument(
        "--index-root",
        default=DEFAULT_INDEX_ROOT,
        help=f"Thư mục gốc lưu IndexStore (chunk.jsonl + embed.npz) cho mỗi dataset (mặc định: '{DEFAULT_INDEX_ROOT}').",
    )
    parser.add_argument(
        "--qwen-output-dir",
        default=DEFAULT_QWEN_OUTPUT_DIR,
        help=f"Thư mục output + checkpoint cho nhánh Qwen (mặc định: '{DEFAULT_QWEN_OUTPUT_DIR}').",
    )
    parser.add_argument(
        "--gemini-output-dir",
        default=DEFAULT_GEMINI_OUTPUT_DIR,
        help=f"Thư mục output + checkpoint cho nhánh Gemini (mặc định: '{DEFAULT_GEMINI_OUTPUT_DIR}').",
    )

    # --- Cấu hình Model & Chính sách Judge ---
    parser.add_argument(
        "--qwen-model",
        default=QwenAIClient.DEFAULT_MODEL,
        help=f"Tên model nhánh Qwen (mặc định: {QwenAIClient.DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--gemini-model",
        default=DEFAULT_GEMINI_MODEL,
        help=f"Tên model nhánh Gemini (mặc định: {DEFAULT_GEMINI_MODEL}).",
    )
    parser.add_argument(
        "--embedding-model",
        default=DEFAULT_EMBEDDING_MODEL,
        help=f"Tên model embedding cho Dense/Hybrid retrieval (mặc định: {DEFAULT_EMBEDDING_MODEL}).",
    )
    parser.add_argument(
        "--judge-policy",
        default="same",
        choices=["same", "gemini", "vertex", "qwen"],
        help=(
            "Chính sách chọn backend cho LLM Judge (mặc định: 'same'): "
            "'same' = Gemini dùng Gemini/Vertex Judge (key GEMINI_JUDGE_API_KEY), Qwen dùng Qwen Judge; "
            "'gemini' / 'vertex' = dùng chung Gemini Judge (Google AI Studio / Vertex AI) cho mọi nhánh; "
            "'qwen' = dùng Qwen Judge cho mọi nhánh."
        ),
    )
    parser.add_argument(
        "--vertex-judge-model",
        "--judge-model",
        dest="vertex_judge_model",
        default=DEFAULT_VERTEX_JUDGE_MODEL,
        help=f"Tên model Judge trên Google AI Studio / Vertex AI (mặc định: {DEFAULT_VERTEX_JUDGE_MODEL}).",
    )
    parser.add_argument(
        "--qwen-judge-model",
        default=QwenAIClient.DEFAULT_MODEL,
        help=f"Tên model Judge trên Qwen self-hosted (mặc định: {QwenAIClient.DEFAULT_MODEL}).",
    )

    # --- Kiểm soát lưu lượng bảo vệ Google Cloud Vertex AI ---
    parser.add_argument(
        "--vertex-rpm",
        type=float,
        default=DEFAULT_VERTEX_RPM,
        help=(
            f"Trần tổng số request/phút tới Vertex AI trên toàn tiến trình "
            f"(Embed + Gen + Judge dùng chung). Mặc định: {DEFAULT_VERTEX_RPM}."
        ),
    )
    parser.add_argument(
        "--vertex-max-concurrency",
        type=int,
        default=DEFAULT_VERTEX_MAX_CONCURRENCY,
        help=(
            f"Số request Vertex AI tối đa được phép bay đồng thời trên toàn tiến trình "
            f"(mặc định: {DEFAULT_VERTEX_MAX_CONCURRENCY})."
        ),
    )
    parser.add_argument(
        "--vertex-min-interval",
        type=float,
        default=DEFAULT_VERTEX_MIN_INTERVAL,
        help=(
            f"Khoảng giãn cách tối thiểu (giây) giữa 2 request Vertex AI liên tiếp "
            f"(mặc định: {DEFAULT_VERTEX_MIN_INTERVAL}s)."
        ),
    )
    parser.add_argument(
        "--vertex-jitter-min",
        type=float,
        default=DEFAULT_VERTEX_JITTER_MIN,
        help=f"Jitter ngẫu nhiên tối thiểu cộng thêm vào khoảng nghỉ Vertex AI (mặc định: {DEFAULT_VERTEX_JITTER_MIN}s).",
    )
    parser.add_argument(
        "--vertex-jitter-max",
        type=float,
        default=DEFAULT_VERTEX_JITTER_MAX,
        help=f"Jitter ngẫu nhiên tối đa cộng thêm vào khoảng nghỉ Vertex AI (mặc định: {DEFAULT_VERTEX_JITTER_MAX}s).",
    )
    parser.add_argument(
        "--vertex-cooldown-429",
        type=float,
        default=DEFAULT_VERTEX_COOLDOWN_429,
        help=(
            f"Thời gian hạ nhiệt toàn cục cơ sở (giây) khi gặp 429 RESOURCE_EXHAUSTED "
            f"(mặc định: {DEFAULT_VERTEX_COOLDOWN_429}s)."
        ),
    )
    parser.add_argument(
        "--vertex-max-consecutive-429",
        type=int,
        default=DEFAULT_VERTEX_MAX_CONSECUTIVE_429,
        help=(
            f"Số lần 429 liên tiếp sẽ tự kích hoạt circuit breaker dừng toàn bộ Vertex calls "
            f"(mặc định: {DEFAULT_VERTEX_MAX_CONSECUTIVE_429})."
        ),
    )
    parser.add_argument(
        "--max-vertex-calls",
        type=int,
        default=None,
        help="Giới hạn cứng tổng số Vertex AI calls trong 1 phiên chạy (tùy chọn để chia nhiều đợt an toàn).",
    )
    parser.add_argument(
        "--vertex-timeout",
        type=float,
        default=120.0,
        help="HTTP timeout (giây) cho mỗi request Vertex AI (mặc định: 120s).",
    )

    # --- Cấu hình Worker song song & Batch ---
    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="Kích thước batch embedding (mặc định: 50 để giảm ~2.5x số request Vertex so với 20).",
    )
    parser.add_argument(
        "--embed-workers",
        type=int,
        default=1,
        help="Số luồng gọi batch embedding (mặc định: 1 để bám nhịp RPM và lưu checkpoint từng batch).",
    )
    parser.add_argument(
        "--qwen-workers",
        type=int,
        default=1,
        help="Số luồng gọi Generation cho Qwen self-hosted (mặc định: 1).",
    )
    parser.add_argument(
        "--gemini-workers",
        type=int,
        default=2,
        help="Số luồng gọi Generation cho nhánh Gemini (mặc định: 2, chịu kiểm soát bởi --vertex-max-concurrency).",
    )
    parser.add_argument(
        "--judge-workers",
        type=int,
        default=2,
        help="Số luồng gọi LLM Judge cho mỗi nhánh (mặc định: 2).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Số lần thử lại tối đa khi gặp lỗi tạm thời/429 (không retry với 401/403).",
    )

    # --- Cờ điều khiển luồng chạy ---
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ kiểm tra dữ liệu + chạy BM25 cục bộ + in dự toán số Vertex calls, KHÔNG gọi bất kỳ API nào.",
    )
    parser.add_argument(
        "--retrieval-only",
        action="store_true",
        help="Chỉ chạy Giai đoạn 1 (IndexStore + Embedding + Retrieval BM25/Dense/Hybrid), chưa chạy Generation.",
    )
    parser.add_argument(
        "--skip-judge",
        action="store_true",
        help="Bỏ qua bước LLM Judge (chỉ tính Exact Match), hữu ích khi muốn tiết kiệm tối đa Vertex calls.",
    )
    parser.add_argument(
        "--run-analysis",
        action="store_true",
        help="Tự động chạy eval/analyze_results.py sau khi hoàn tất mỗi nhánh để xuất 3 file Excel phân tích lỗi.",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Bỏ qua checkpoint cũ của tất cả nhánh và chạy lại từ đầu.",
    )
    parser.add_argument(
        "--fresh-branches",
        nargs="*",
        default=[],
        choices=["qwen", "gemini"],
        help="Xóa checkpoint RAG cũ của các nhánh chỉ định (vẫn tái sử dụng IndexStore & Retrieval chung).",
    )
    return parser.parse_args(argv)


@dataclass(frozen=True)
class ModelBranch:
    """Cấu hình độc lập cho một nhánh model benchmark."""

    name: str
    backend: str
    model: str
    judge_backend: str
    judge_model: str
    output_dir: Path
    gen_workers: int
    judge_workers: int


@dataclass
class PreparedDataset:
    """Dữ liệu Retrieval dùng chung (bảo đảm công bằng 100% giữa mọi nhánh model)."""

    name: str
    display_name: str
    samples: list[EvalSample]
    labeled_count: int
    ret_summary: dict[str, dict[str, float | int]]
    retrieved_cache: dict[str, dict[str, list[RetrievedChunk]]]
    retrieval_per_question: dict[str, dict[str, dict]]
    rag_method: str = ""
    retrieved_for_rag: dict[str, list[RetrievedChunk]] = field(default_factory=dict)


@dataclass
class _QuestionTracker:
    """Trạng thái gom kết quả 4 chế độ Generation + Judge cho từng câu hỏi."""

    sample: EvalSample
    formatted_chunks: list[dict]
    has_gold_chunk: bool
    ret_info: dict
    standard_context: str
    astute_context: list[str]
    retrieval_source: str
    judge_gt: str
    predictions: dict[str, dict] = field(default_factory=dict)
    had_api_error: bool = False
    completed_modes: int = 0


class _ThreadLocalClients:
    """Khởi tạo AI client theo từng thread (an toàn đa luồng, dùng chung VertexRateLimiter)."""

    def __init__(
        self,
        vertex_limiter: VertexRateLimiter | None = None,
        vertex_timeout: float = 120.0,
    ) -> None:
        self._local = threading.local()
        self._vertex_limiter = vertex_limiter
        self._vertex_timeout = vertex_timeout

    def get_vertex(self, role: str = "gen") -> VertexAIClient:
        clients: dict[str, VertexAIClient] | None = getattr(
            self._local, "vertex_clients", None
        )
        if clients is None:
            clients = {}
            self._local.vertex_clients = clients
        if role not in clients:
            clients[role] = VertexAIClient(
                role=role,
                rate_limiter=self._vertex_limiter,
                timeout_seconds=self._vertex_timeout,
            )
        return clients[role]

    def get_qwen(self) -> QwenAIClient:
        client = getattr(self._local, "qwen", None)
        if client is None:
            client = QwenAIClient()
            self._local.qwen = client
        return client

    def get_generation_client(
        self,
        backend: str,
        model: str,
        judge_model: str,
        role: str = "gen",
    ) -> GenerationClient:
        cache: dict[tuple[str, str, str, str], GenerationClient] | None = getattr(
            self._local, "gen_clients", None
        )
        if cache is None:
            cache = {}
            self._local.gen_clients = cache

        key = (backend, model, judge_model, role)
        if key not in cache:
            ai_client = self.get_qwen() if backend == "qwen" else self.get_vertex(role=role)
            cache[key] = GenerationClient(
                ai_client=ai_client,
                model=model,
                judge_model=judge_model,
            )
        return cache[key]


def _call_backend_with_retry(
    fn: Callable[[], T],
    backend: str,
    vertex_limiter: VertexRateLimiter | None,
    kind: str,
    max_retries: int = 3,
    label: str = "",
) -> T:
    """Điều phối retry thông minh: Vertex dùng limiter + circuit breaker; Qwen dùng exponential backoff."""
    if backend == "vertex" and vertex_limiter is not None:
        return vertex_limiter.execute(
            fn,
            kind=kind,
            max_retries=max_retries,
            base_delay=3.0,
            label=label,
        )

    last_exc: Exception | None = None
    attempts = max(1, max_retries + 1)
    for attempt in range(attempts):
        try:
            return fn()
        except (ValueError, TypeError, KeyError, FileNotFoundError, FatalAPIError):
            raise
        except Exception as exc:
            last_exc = exc
            if attempt + 1 >= attempts:
                break
            wait_s = 2.0 * (2**attempt) + random.uniform(0.0, 0.75)
            log(
                f"  [Retry {attempt + 1}/{max_retries}] {label}: "
                f"{type(exc).__name__}: {str(exc)[:140]} (chờ {wait_s:.1f}s)"
            )
            time.sleep(wait_s)
    assert last_exc is not None
    raise last_exc


def load_jsonl_checkpoint(path: Path) -> list[dict]:
    """Đọc các dòng JSON hợp lệ từ file checkpoint (bỏ qua dòng lỗi nếu bị ngắt đột ngột)."""
    if not path.is_file():
        return []
    records: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def append_jsonl_checkpoint(
    path: Path,
    record: dict,
    lock: threading.Lock | None = None,
) -> None:
    """Ghi nối 1 bản ghi JSON vào checkpoint an toàn đa luồng và flush ngay xuống đĩa."""
    line = json.dumps(record, ensure_ascii=False) + "\n"
    if lock is not None:
        with lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(line)
            f.flush()


def _bm25_tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


class TitleAwareFastRetriever:
    """Bộ truy xuất BM25 / Dense / Hybrid chuẩn title-aware, cache index trên RAM.

    Khớp công thức Okapi BM25, Cosine Similarity và Hybrid RRF chuẩn hóa [0, 1] với
    ``RetrievalClient``, đồng thời giữ và truyền đầy đủ trường ``title`` trong ``RetrievedChunk``.
    """

    def __init__(
        self,
        chunks: list[Chunk],
        vectors: np.ndarray | None = None,
        k1: float = DEFAULT_BM25_K1,
        b: float = DEFAULT_BM25_B,
    ) -> None:
        self.chunks = chunks
        self.vectors = (
            np.asarray(vectors, dtype=np.float32)
            if vectors is not None and len(vectors) > 0
            else np.empty((0, 0), dtype=np.float32)
        )
        self.doc_norms = (
            np.linalg.norm(self.vectors, axis=1)
            if len(self.vectors) > 0
            else np.asarray([], dtype=np.float32)
        )
        self.k1 = k1
        self.b = b

        n = len(chunks)
        self.postings: dict[str, list[tuple[int, int]]] = {}
        self.idf: dict[str, float] = {}
        self.doc_norm_factors: list[float] = []

        if n > 0:
            tokenized_docs = [
                _bm25_tokenize(format_chunk_text_with_title(c.title, c.text)) for c in chunks
            ]
            doc_lens = [len(toks) for toks in tokenized_docs]
            avgdl = sum(doc_lens) / n or 1.0
            self.doc_norm_factors = [k1 * (1.0 - b + b * dl / avgdl) for dl in doc_lens]
            for doc_idx, toks in enumerate(tokenized_docs):
                tf = Counter(toks)
                for term, freq in tf.items():
                    self.postings.setdefault(term, []).append((doc_idx, freq))
            for term, plist in self.postings.items():
                df = len(plist)
                self.idf[term] = math.log((n - df + 0.5) / (df + 0.5) + 1.0)

    def _format_top_k(
        self,
        scores: list[float],
        top_k: int,
        raw_scores: list[float] | None = None,
    ) -> list[RetrievedChunk]:
        rank_by = raw_scores if raw_scores is not None else scores
        ranked = sorted(range(len(self.chunks)), key=lambda i: rank_by[i], reverse=True)[:top_k]
        return [
            {
                "chunk_id": self.chunks[i].chunk_id,
                "doc_id": self.chunks[i].doc_id,
                "title": self.chunks[i].title,
                "text": self.chunks[i].text,
                "score": float(scores[i]),
                "raw_score": float(rank_by[i]),
            }
            for i in ranked
        ]

    def bm25_scores_with_bound(self, query: str) -> tuple[list[float], float]:
        n = len(self.chunks)
        if n == 0:
            return [], 0.0
        query_terms = _bm25_tokenize(query)
        max_idf = math.log((n + 0.5) / 0.5 + 1.0)
        max_theoretical_score = 0.0
        scores = [0.0] * n
        for term in query_terms:
            plist = self.postings.get(term)
            if not plist:
                max_theoretical_score += max_idf * (self.k1 + 1.0)
                continue
            idf = self.idf[term]
            max_theoretical_score += idf * (self.k1 + 1.0)
            for i, f in plist:
                scores[i] += idf * (f * (self.k1 + 1.0)) / (f + self.doc_norm_factors[i])
        return scores, max_theoretical_score

    def bm25_retrieve_top_k(self, query: str, top_k: int = 5) -> list[RetrievedChunk]:
        raw_b, max_b = self.bm25_scores_with_bound(query)
        norm_b = normalize_bm25_scores(raw_b, max_b)
        return self._format_top_k(norm_b, top_k, raw_scores=raw_b)

    def dense_scores(self, query_vec: np.ndarray) -> list[float]:
        if len(self.vectors) == 0:
            return []
        q = np.asarray(query_vec, dtype=np.float32)
        norms = self.doc_norms * np.linalg.norm(q)
        dots = self.vectors @ q
        scores = np.divide(
            dots,
            norms,
            out=np.zeros(len(self.vectors), dtype=np.float32),
            where=norms > 0,
        )
        return scores.tolist()

    def retrieve_all(
        self,
        query: str,
        query_vec: np.ndarray,
        top_k: int = 5,
        alpha: float = DEFAULT_RRF_ALPHA,
        rrf_k: int = DEFAULT_RRF_K,
    ) -> dict[str, list[RetrievedChunk]]:
        n = len(self.chunks)
        raw_b_scores, max_b_score = self.bm25_scores_with_bound(query)
        raw_d_scores = self.dense_scores(query_vec)

        bm25_order = sorted(range(n), key=lambda i: raw_b_scores[i], reverse=True)
        dense_order = sorted(range(n), key=lambda i: raw_d_scores[i], reverse=True)
        bm25_ranks = {idx: rank for rank, idx in enumerate(bm25_order, start=1)}
        dense_ranks = {idx: rank for rank, idx in enumerate(dense_order, start=1)}
        raw_h_scores = [
            (1.0 - alpha) / (rrf_k + bm25_ranks[i]) + alpha / (rrf_k + dense_ranks[i])
            for i in range(n)
        ]

        norm_b_scores = normalize_bm25_scores(raw_b_scores, max_b_score)
        norm_d_scores = normalize_dense_scores(raw_d_scores)
        norm_h_scores = normalize_rrf_scores(raw_h_scores, rrf_k=rrf_k)
        return {
            "bm25": self._format_top_k(norm_b_scores, top_k, raw_scores=raw_b_scores),
            "dense": self._format_top_k(norm_d_scores, top_k, raw_scores=raw_d_scores),
            "hybrid": self._format_top_k(norm_h_scores, top_k, raw_scores=raw_h_scores),
        }


def compute_overall_retrieval_summary(
    retrieval_summary: dict[str, dict[str, dict[str, float | int]]],
    datasets: list[str],
    retrievers: tuple[str, ...] = RETRIEVERS,
) -> dict[str, dict[str, float]]:
    """Tính trung bình Overall (macro-average) cho cả All và Labeled trên toàn bộ datasets."""
    n_ds = len(datasets) or 1
    overall: dict[str, dict[str, float]] = {}
    for method in retrievers:
        entry: dict[str, float] = {}
        for metric in (
            "hit_rate",
            "precision",
            "recall",
            "hit_rate_labeled",
            "precision_labeled",
            "recall_labeled",
        ):
            entry[metric] = (
                sum(
                    float(retrieval_summary.get(ds, {}).get(method, {}).get(metric, 0.0))
                    for ds in datasets
                )
                / n_ds
            )
        overall[method] = entry
    return overall


def pick_best_overall_retrieval_method(
    retrieval_summary: dict[str, dict[str, dict[str, float | int]]],
    datasets: list[str],
    selection_metric: str = "all",
    retrievers: tuple[str, ...] = RETRIEVERS,
) -> tuple[str, dict[str, dict[str, float]]]:
    """Chọn 1 phương thức retrieval tốt nhất toàn cục (ưu tiên hit_rate -> recall -> precision)."""
    overall = compute_overall_retrieval_summary(retrieval_summary, datasets, retrievers)
    tie_priority = {"hybrid": 2, "dense": 1, "bm25": 0}
    suffix = "_labeled" if selection_metric == "labeled" else ""
    best = max(
        overall.keys(),
        key=lambda m: (
            overall[m][f"hit_rate{suffix}"],
            overall[m][f"recall{suffix}"],
            overall[m][f"precision{suffix}"],
            tie_priority.get(m, 0),
        ),
    )
    return best, overall


def format_ground_truth_with_aliases(ground_truth: str, aliases: list[str]) -> str:
    """Gộp ground_truth và toàn bộ aliases thành 1 chuỗi để LLM Judge tự đối chiếu."""
    extra_aliases = [a.strip() for a in aliases if a and a.strip() != ground_truth.strip()]
    if not extra_aliases:
        return ground_truth
    return f"{ground_truth} (Aliases: {', '.join(extra_aliases)})"


def parse_generation_output(raw_result: str | dict) -> tuple[str, dict]:
    """Chuẩn hóa đầu ra từ các hàm sinh câu trả lời và trích các trường trung gian nếu có."""
    if isinstance(raw_result, dict):
        raw_text = str(raw_result.get("raw_output") or raw_result.get("answer") or "")
        answer = extract_answer(str(raw_result.get("answer") or raw_text))
        extras = {
            k: raw_result[k]
            for k in ("internal_passage", "consolidated_context", "confidence", "raw_output")
            if k in raw_result
        }
        if "raw_output" not in extras and raw_text:
            extras["raw_output"] = raw_text
        return answer, extras

    raw_text = str(raw_result or "")
    answer = extract_answer(raw_text)
    return answer, {"raw_output": raw_text}


def _embed_batches_with_checkpoints(
    texts: list[str],
    tl_clients: _ThreadLocalClients,
    vertex_limiter: VertexRateLimiter | None,
    embedding_model: str,
    batch_size: int,
    embed_workers: int,
    max_retries: int,
    label: str,
    existing_vectors: np.ndarray | None = None,
    ckpt_vec_path: Path | None = None,
    ckpt_ids_path: Path | None = None,
    all_chunk_ids: list[str] | None = None,
) -> np.ndarray:
    """Embed danh sách văn bản theo batch qua VertexRateLimiter, tự lưu checkpoint liên tục mỗi prefix hoàn tất."""
    if not texts:
        return (
            existing_vectors
            if existing_vectors is not None
            else np.empty((0, 0), dtype=np.float32)
        )

    if ckpt_ids_path is not None and all_chunk_ids is not None:
        ckpt_ids_path.parent.mkdir(parents=True, exist_ok=True)
        ckpt_ids_path.write_text("\n".join(all_chunk_ids), encoding="utf-8")

    batches = [
        (idx, texts[start : start + batch_size])
        for idx, start in enumerate(range(0, len(texts), batch_size))
    ]
    results: list[list[list[float]] | None] = [None] * len(batches)
    persisted_prefix_batches = 0
    prefix_vectors: list[list[float]] = (
        existing_vectors.tolist()
        if existing_vectors is not None and len(existing_vectors) > 0
        else []
    )
    save_lock = threading.Lock()

    def _flush_contiguous_prefix() -> None:
        nonlocal persisted_prefix_batches
        if ckpt_vec_path is None:
            return
        updated = False
        while (
            persisted_prefix_batches < len(results)
            and results[persisted_prefix_batches] is not None
        ):
            batch_vecs = results[persisted_prefix_batches]
            assert batch_vecs is not None
            prefix_vectors.extend(batch_vecs)
            persisted_prefix_batches += 1
            updated = True
        if updated and prefix_vectors:
            ckpt_vec_path.parent.mkdir(parents=True, exist_ok=True)
            np.save(ckpt_vec_path, np.asarray(prefix_vectors, dtype=np.float32))

    def _run_batch(batch_idx: int, batch_texts: list[str]) -> tuple[int, list[list[float]]]:
        embs = _call_backend_with_retry(
            fn=lambda: tl_clients.get_vertex(role="embed").embed(batch_texts, model=embedding_model),
            backend="vertex",
            vertex_limiter=vertex_limiter,
            kind="embed",
            max_retries=max_retries,
            label=f"{label} batch {batch_idx + 1}/{len(batches)}",
        )
        return batch_idx, embs

    done_texts = len(prefix_vectors)
    total_target = done_texts + len(texts)

    with ThreadPoolExecutor(
        max_workers=max(1, embed_workers), thread_name_prefix="embed"
    ) as pool:
        futures = [pool.submit(_run_batch, idx, b_texts) for idx, b_texts in batches]
        try:
            for fut in as_completed(futures):
                b_idx, embs = fut.result()
                with save_lock:
                    results[b_idx] = embs
                    done_texts += len(embs)
                    _flush_contiguous_prefix()
                    if done_texts % 250 < batch_size or done_texts >= total_target:
                        rpm_note = ""
                        if vertex_limiter is not None:
                            st = vertex_limiter.stats()
                            rpm_note = f" | vertex_calls={st['total_calls']} (60s={st['calls_last_60s']})"
                        log(f"    [{label}] Đã embed {done_texts}/{total_target}{rpm_note}")
        except BaseException:
            for pending in futures:
                pending.cancel()
            raise

    if ckpt_vec_path is not None and persisted_prefix_batches == len(batches):
        return np.asarray(prefix_vectors, dtype=np.float32)

    flat: list[list[float]] = (
        existing_vectors.tolist()
        if existing_vectors is not None and len(existing_vectors) > 0
        else []
    )
    for chunk_embs in results:
        assert chunk_embs is not None
        flat.extend(chunk_embs)
    return np.asarray(flat, dtype=np.float32)


def _load_or_build_index(
    dataset_name: str,
    corpus_dir: str,
    index_dir: str,
    branch_ckpt_dirs: list[Path],
    tl_clients: _ThreadLocalClients,
    vertex_limiter: VertexRateLimiter | None,
    args: argparse.Namespace,
) -> tuple[list[Chunk], np.ndarray]:
    """Nạp hoặc dựng mới IndexStore (title-aware chunks + embeddings) với checkpoint an toàn từng batch."""
    resume = not args.no_resume
    store = IndexStore(index_dir=index_dir)

    if resume and store.chunk_path.is_file() and store.embed_path.is_file():
        log(f"  [IndexStore] Tái sử dụng 100% chunks & embeddings từ '{index_dir}' (0 Vertex calls).")
        return store.load_all()

    chunks = load_chunks(index_dir=index_dir, corpus_dir=corpus_dir)
    chunk_ids = [c.chunk_id for c in chunks]
    if not store.chunk_path.is_file() or not resume:
        store.save_chunks(chunks)

    # Tìm checkpoint embedding dài nhất còn dở từ các lần chạy trước
    best_vectors: np.ndarray | None = None
    best_source: Path | None = None
    shared_ckpt_dir = Path(index_dir) / "_embed_ckpt"
    candidate_dirs = [shared_ckpt_dir, *branch_ckpt_dirs]

    if resume:
        for ckpt_dir in candidate_dirs:
            vec_path = ckpt_dir / "checkpoint_embeddings.npy"
            ids_path = ckpt_dir / "checkpoint_chunk_ids.txt"
            if vec_path.is_file() and ids_path.is_file():
                saved_ids = ids_path.read_text(encoding="utf-8").splitlines()
                if saved_ids == chunk_ids:
                    arr = np.load(vec_path)
                    if arr.ndim == 2 and len(arr) <= len(chunks):
                        if best_vectors is None or len(arr) > len(best_vectors):
                            best_vectors = np.asarray(arr, dtype=np.float32)
                            best_source = vec_path

    if best_vectors is not None and len(best_vectors) == len(chunks):
        log(f"  [IndexStore] Tái sử dụng đủ {len(chunks)} embeddings từ '{best_source}'.")
        vectors = best_vectors
    else:
        start_idx = len(best_vectors) if best_vectors is not None else 0
        remaining_chunks = chunks[start_idx:]
        remaining_texts = [
            format_chunk_text_with_title(c.title, c.text) for c in remaining_chunks
        ]
        n_batches = math.ceil(len(remaining_texts) / max(1, args.batch_size))
        log(
            f"  [IndexStore] Embed {len(remaining_texts)}/{len(chunks)} chunks (title-aware) "
            f"trong {n_batches} batches (batch_size={args.batch_size}, workers={args.embed_workers})..."
        )
        vectors = _embed_batches_with_checkpoints(
            texts=remaining_texts,
            tl_clients=tl_clients,
            vertex_limiter=vertex_limiter,
            embedding_model=args.embedding_model,
            batch_size=args.batch_size,
            embed_workers=args.embed_workers,
            max_retries=args.max_retries,
            label=f"{dataset_name.upper()} chunks",
            existing_vectors=best_vectors,
            ckpt_vec_path=shared_ckpt_dir / "checkpoint_embeddings.npy",
            ckpt_ids_path=shared_ckpt_dir / "checkpoint_chunk_ids.txt",
            all_chunk_ids=chunk_ids,
        )

    # Lưu chính thức vào IndexStore để các lần chạy sau không bao giờ phải embed lại
    store.save_embeddings(chunk_ids=chunk_ids, vectors=vectors)
    log(f"  [IndexStore] Đã lưu chính thức '{store.chunk_path}' và '{store.embed_path}'.")
    return store.load_all()


def run_preflight_and_estimate(
    datasets: list[str],
    branches: list[ModelBranch],
    args: argparse.Namespace,
) -> None:
    """Stage 0 (0 API calls): kiểm tra sức khỏe dữ liệu, chạy BM25 dry-run và dự toán Vertex AI calls."""
    log(f"\n==================== [PRE-FLIGHT CHECK | suite={args.suite}] ====================")
    total_embed_calls = 0
    total_gen_vertex_calls = 0
    total_judge_vertex_calls = 0

    for ds in datasets:
        cfg = get_dataset_config(ds, suite=args.suite)
        samples = load_test_samples(cfg["eval_path"], max_samples=args.limit)
        labeled = sum(1 for s in samples if s.relevant_doc_ids)
        empty_t = len(samples) - labeled

        index_dir = Path(args.index_root) / ds
        store = IndexStore(index_dir=str(index_dir))
        chunks = load_chunks(index_dir=str(index_dir), corpus_dir=cfg["corpus_dir"])

        has_index_embed = (not args.no_resume) and store.chunk_path.is_file() and store.embed_path.is_file()
        chunk_embed_calls = 0 if has_index_embed else math.ceil(len(chunks) / max(1, args.batch_size))
        query_embed_calls = math.ceil(len(samples) / max(1, args.batch_size))
        ds_embed_calls = chunk_embed_calls + query_embed_calls
        total_embed_calls += ds_embed_calls

        # Dự toán Generation + Judge calls tới Vertex AI (tính cận trên khi chưa có checkpoint RAG)
        # 4 modes: no_rag(1) + standard_rag(1) + answer_refinement(2) + astute_rag(1 + t) = 5 + t calls/câu
        gen_calls_per_q = 5 + max(1, args.astute_t)
        judge_calls_per_q = 0 if args.skip_judge else len(GENERATION_MODES)

        if not args.retrieval_only:
            for b in branches:
                if b.backend == "vertex":
                    total_gen_vertex_calls += len(samples) * gen_calls_per_q
                if b.judge_backend == "vertex":
                    total_judge_vertex_calls += len(samples) * judge_calls_per_q

        note = ""
        if empty_t > 0:
            note += f" | CẢNH BÁO: {empty_t}/{len(samples)} câu rỗng TargetDocIds (trần Hit All={labeled}/{len(samples)})"
        if ds == "bioasq":
            note += " | LƯU Ý: đáp án dạng đoạn dài -> nên ưu tiên Correctness hơn EM"

        log(
            f"  - {cfg['display_name']:<8} | Q={len(samples)} (labeled={labeled}) | "
            f"Chunks={len(chunks)} | EmbedCalls≈{ds_embed_calls} "
            f"({'cached' if has_index_embed else 'new'}){note}"
        )

        if args.dry_run:
            bm25 = TitleAwareFastRetriever(chunks=chunks, vectors=None)
            hits_all = 0
            hits_lbl = 0
            for s in samples:
                top = bm25.bm25_retrieve_top_k(s.question, top_k=args.top_k)
                m = calc_retrieval_metrics([c["doc_id"] for c in top], s.relevant_doc_ids)
                hits_all += int(m["hit_rate"])
                if s.relevant_doc_ids:
                    hits_lbl += int(m["hit_rate"])
            hr_all = hits_all / (len(samples) or 1)
            hr_lbl = hits_lbl / (labeled or 1)
            log(
                f"    [Dry-Run BM25+Title@{args.top_k}] Hit(All)={hr_all:.3f} | "
                f"Hit(Labeled {labeled}q)={hr_lbl:.3f}"
            )

    total_vertex_calls = total_embed_calls + total_gen_vertex_calls + total_judge_vertex_calls
    eff_rpm = min(
        args.vertex_rpm,
        60.0 / max(0.01, args.vertex_min_interval + (args.vertex_jitter_min + args.vertex_jitter_max) / 2.0),
    )
    est_minutes = total_vertex_calls / max(0.1, eff_rpm)
    log("\n--- DỰ TOÁN LƯU LƯỢNG VERTEX AI (CẬN TRÊN CHƯA TRỪ CHECKPOINT) ---")
    log(
        f"  Embed calls      : {total_embed_calls}\n"
        f"  Generation calls : {total_gen_vertex_calls}\n"
        f"  Judge calls      : {total_judge_vertex_calls}\n"
        f"  TỔNG Vertex calls: {total_vertex_calls}\n"
        f"  Tốc độ hiệu dụng : ~{eff_rpm:.1f} RPM (trần --vertex-rpm={args.vertex_rpm}, "
        f"max_concurrency={args.vertex_max_concurrency}, min_interval={args.vertex_min_interval}s)\n"
        f"  Thời gian ước tính (tối thiểu): ~{est_minutes:.1f} phút (~{est_minutes / 60.0:.2f} giờ)"
    )
    if args.max_vertex_calls is not None:
        log(f"  Ngân sách phiên  : Dừng an toàn sau tối đa {args.max_vertex_calls} Vertex calls (tự lưu checkpoint).")


def prepare_shared_dataset(
    dataset_name: str,
    branches: list[ModelBranch],
    tl_clients: _ThreadLocalClients,
    vertex_limiter: VertexRateLimiter | None,
    args: argparse.Namespace,
) -> PreparedDataset:
    """Stage 1: Chuẩn bị dùng chung IndexStore & Retrieval (BM25 / Dense / Hybrid) title-aware."""
    cfg = get_dataset_config(dataset_name, suite=args.suite)
    resume = not args.no_resume

    branch_ckpt_dirs = [b.output_dir / "checkpoints" / dataset_name for b in branches]
    fresh_set = set(args.fresh_branches)
    for b, ckpt_dir in zip(branches, branch_ckpt_dirs):
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        if not resume:
            (ckpt_dir / "checkpoint_retrieval.jsonl").unlink(missing_ok=True)
            (ckpt_dir / "checkpoint_rag.jsonl").unlink(missing_ok=True)
        elif b.name in fresh_set:
            (ckpt_dir / "checkpoint_rag.jsonl").unlink(missing_ok=True)

    log(f"\n==================== [STAGE 1: RETRIEVAL] {cfg['display_name']} ====================")
    samples = load_test_samples(cfg["eval_path"], max_samples=args.limit)
    labeled_count = sum(1 for s in samples if s.relevant_doc_ids)
    log(f"[1/2] Nạp {len(samples)} câu hỏi ({labeled_count} câu có TargetDocIds) từ '{cfg['eval_path']}'.")

    # Chỉ tái sử dụng checkpoint retrieval đã gắn cờ title_aware=True & score_scale chuẩn hóa
    retrieval_ckpt: dict[tuple[str, str], dict] = {}
    if resume:
        for ckpt_dir in branch_ckpt_dirs:
            ret_path = ckpt_dir / "checkpoint_retrieval.jsonl"
            for row in load_jsonl_checkpoint(ret_path):
                if (
                    row.get("top_k") == args.top_k
                    and row.get("score_scale") == SCORE_SCALE_NORMALIZED
                    and row.get("title_aware") is True
                    and row.get("method")
                    and row.get("question_id")
                ):
                    retrieval_ckpt[(row["method"], row["question_id"])] = row

    missing_samples = [
        s for s in samples if any((m, s.question_id) not in retrieval_ckpt for m in RETRIEVERS)
    ]

    if missing_samples:
        index_dir = str(Path(args.index_root) / dataset_name)
        chunks, vectors = _load_or_build_index(
            dataset_name=dataset_name,
            corpus_dir=cfg["corpus_dir"],
            index_dir=index_dir,
            branch_ckpt_dirs=branch_ckpt_dirs,
            tl_clients=tl_clients,
            vertex_limiter=vertex_limiter,
            args=args,
        )
        log(
            f"[2/2] Tính Retrieval (BM25/Dense/Hybrid, top_k={args.top_k}, title-aware) "
            f"cho {len(missing_samples)}/{len(samples)} câu chưa có checkpoint..."
        )
        retriever = TitleAwareFastRetriever(chunks=chunks, vectors=vectors)
        query_vecs = _embed_batches_with_checkpoints(
            texts=[s.question for s in missing_samples],
            tl_clients=tl_clients,
            vertex_limiter=vertex_limiter,
            embedding_model=args.embedding_model,
            batch_size=args.batch_size,
            embed_workers=args.embed_workers,
            max_retries=args.max_retries,
            label=f"{dataset_name.upper()} queries",
        )

        for sample, q_vec in zip(missing_samples, query_vecs):
            all_res = retriever.retrieve_all(
                query=sample.question,
                query_vec=q_vec,
                top_k=args.top_k,
            )
            for method in RETRIEVERS:
                key = (method, sample.question_id)
                if key in retrieval_ckpt:
                    continue
                retrieved = all_res[method]
                retrieved_doc_ids = [c["doc_id"] for c in retrieved]
                metrics = calc_retrieval_metrics(retrieved_doc_ids, sample.relevant_doc_ids)
                retrieval_ckpt[key] = {
                    "method": method,
                    "question_id": sample.question_id,
                    "top_k": args.top_k,
                    "score_scale": SCORE_SCALE_NORMALIZED,
                    "title_aware": True,
                    "retrieved_chunks": retrieved,
                    "retrieved_doc_ids": retrieved_doc_ids,
                    "metrics": metrics,
                }
    else:
        log(
            f"[2/2] Tái sử dụng 100% checkpoint Retrieval ({len(samples) * len(RETRIEVERS)} bản ghi) "
            f"cho {cfg['display_name']} (0 Vertex calls)."
        )

    # Đồng bộ checkpoint_retrieval.jsonl đầy đủ về từng nhánh
    for ckpt_dir in branch_ckpt_dirs:
        ret_path = ckpt_dir / "checkpoint_retrieval.jsonl"
        existing_keys: set[tuple[str, str]] = set()
        if resume:
            for row in load_jsonl_checkpoint(ret_path):
                if (
                    row.get("top_k") == args.top_k
                    and row.get("score_scale") == SCORE_SCALE_NORMALIZED
                    and row.get("title_aware") is True
                ):
                    existing_keys.add((row["method"], row["question_id"]))
        for method in RETRIEVERS:
            for sample in samples:
                key = (method, sample.question_id)
                if key not in existing_keys:
                    append_jsonl_checkpoint(ret_path, retrieval_ckpt[key])

    # Tổng hợp chỉ số All và Labeled
    retrieved_cache: dict[str, dict[str, list[RetrievedChunk]]] = {m: {} for m in RETRIEVERS}
    retrieval_per_question: dict[str, dict[str, dict]] = {s.question_id: {} for s in samples}
    dataset_ret_summary: dict[str, dict[str, float | int]] = {}

    n_all = len(samples) or 1
    n_lbl = labeled_count or 1
    for method in RETRIEVERS:
        hits_all: list[float] = []
        precs_all: list[float] = []
        recs_all: list[float] = []
        hits_lbl: list[float] = []
        precs_lbl: list[float] = []
        recs_lbl: list[float] = []

        for sample in samples:
            saved = retrieval_ckpt[(method, sample.question_id)]
            retrieved = saved["retrieved_chunks"]
            metrics = saved["metrics"]
            retrieved_doc_ids = saved["retrieved_doc_ids"]

            retrieved_cache[method][sample.question_id] = retrieved
            h = float(metrics["hit_rate"])
            p = float(metrics["precision"])
            r = float(metrics["recall"])
            hits_all.append(h)
            precs_all.append(p)
            recs_all.append(r)
            if sample.relevant_doc_ids:
                hits_lbl.append(h)
                precs_lbl.append(p)
                recs_lbl.append(r)

            retrieval_per_question[sample.question_id][method] = {
                "hit": bool(metrics["hit_rate"]),
                "precision": p,
                "recall": r,
                "retrieved_doc_ids": retrieved_doc_ids,
            }

        dataset_ret_summary[method] = {
            "hit_rate": sum(hits_all) / n_all,
            "precision": sum(precs_all) / n_all,
            "recall": sum(recs_all) / n_all,
            "hit_rate_labeled": (sum(hits_lbl) / n_lbl) if labeled_count else 0.0,
            "precision_labeled": (sum(precs_lbl) / n_lbl) if labeled_count else 0.0,
            "recall_labeled": (sum(recs_lbl) / n_lbl) if labeled_count else 0.0,
            "labeled_count": labeled_count,
        }

    log(
        f"  [Xong Retrieval - {cfg['display_name']}] "
        + " | ".join(
            f"{m.upper()} All(H={dataset_ret_summary[m]['hit_rate']:.2f},P={dataset_ret_summary[m]['precision']:.2f},R={dataset_ret_summary[m]['recall']:.2f}) "
            f"Lbl(H={dataset_ret_summary[m]['hit_rate_labeled']:.2f})"
            for m in RETRIEVERS
        )
    )

    return PreparedDataset(
        name=dataset_name,
        display_name=cfg["display_name"],
        samples=samples,
        labeled_count=labeled_count,
        ret_summary=dataset_ret_summary,
        retrieved_cache=retrieved_cache,
        retrieval_per_question=retrieval_per_question,
    )


def judge_answer_safely(
    question: str,
    judge_client: GenerationClient,
    judge_backend: str,
    vertex_limiter: VertexRateLimiter | None,
    prediction: str,
    ground_truth: str,
    retrieval_source: str,
    is_no_rag: bool = False,
    max_retries: int = 3,
    label: str = "",
) -> tuple[dict[str, float | str | None], bool]:
    """Gọi llm_judge có kiểm soát rate limiter + circuit breaker; trả về (result, failed)."""
    try:
        res = _call_backend_with_retry(
            fn=lambda: judge_client.llm_judge(
                question=question,
                prediction=prediction,
                ground_truth=ground_truth,
                retrieval_source=retrieval_source,
            ),
            backend=judge_backend,
            vertex_limiter=vertex_limiter,
            kind="judge",
            max_retries=max_retries,
            label=label or "llm_judge",
        )
        faithfulness = (
            None
            if is_no_rag
            else max(0.0, min(1.0, float(res.get("faithfulness", 0.0))))
        )
        correctness = max(0.0, min(1.0, float(res.get("correctness", 0.0))))
        reasons = str(res.get("reasons", "")).strip()
        return {
            "faithfulness": faithfulness,
            "correctness": correctness,
            "reasons": reasons,
        }, False
    except FatalAPIError:
        raise
    except Exception as exc:
        return {
            "faithfulness": None if is_no_rag else 0.0,
            "correctness": 0.0,
            "reasons": f"Lỗi khi gọi LLM Judge: {exc}",
        }, True


def evaluate_branch_on_dataset(
    branch: ModelBranch,
    prepared: PreparedDataset,
    tl_clients: _ThreadLocalClients,
    vertex_limiter: VertexRateLimiter | None,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> tuple[dict[str, dict[str, float | None]], list[dict], bool]:
    """Stage 2: Chạy Generation tách luồng Judge song song cho 1 nhánh trên 1 dataset.

    Trả về ``(dataset_gen_summary, dataset_results, interrupted)``.
    """
    resume = not args.no_resume
    ds_ckpt_dir = branch.output_dir / "checkpoints" / prepared.name
    ds_ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_rag_path = ds_ckpt_dir / "checkpoint_rag.jsonl"
    ckpt_lock = threading.Lock()

    tag = f"{branch.name.upper():<6} | {prepared.display_name:<8}"
    samples = prepared.samples
    rag_method = prepared.rag_method

    rag_ckpt: dict[str, dict] = {}
    if resume:
        for row in load_jsonl_checkpoint(ckpt_rag_path):
            if (
                row.get("retrieval", {}).get("retriever_name") == rag_method
                and row.get("top_k") == args.top_k
                and row.get("astute_t") == args.astute_t
                and row.get("title_aware") is True
                and set(GENERATION_MODES).issubset(row.get("predictions", {}).keys())
            ):
                rag_ckpt[row["question_id"]] = row

    results_by_qid: dict[str, dict] = {}
    pending_trackers: list[_QuestionTracker] = []

    for sample in samples:
        if sample.question_id in rag_ckpt:
            record = rag_ckpt[sample.question_id]
            record["retrieval"]["all_methods"] = prepared.retrieval_per_question[sample.question_id]
            results_by_qid[sample.question_id] = record
            continue

        retrieved_chunks = prepared.retrieved_for_rag[sample.question_id]
        formatted_chunks: list[dict] = []
        titled_passages: list[str] = []
        judge_sources: list[str] = []

        for rank, c in enumerate(retrieved_chunks, start=1):
            c_title = str(c.get("title") or "")
            c_text = str(c["text"])
            titled_text = format_chunk_text_with_title(c_title, c_text)
            titled_passages.append(titled_text)
            judge_sources.append(f"[{c['doc_id']}] {titled_text}")

            contains_ans = bool(
                calc_chunk_contains_answer(
                    text=c_text,
                    ground_truth=sample.ground_truth,
                    aliases=sample.aliases,
                    title=c_title,
                )
            )
            formatted_chunks.append(
                {
                    "rank": rank,
                    "chunk_id": c.get("chunk_id", ""),
                    "doc_id": c["doc_id"],
                    "title": c_title,
                    "score": float(c["score"]),
                    "raw_score": float(c.get("raw_score", c["score"])),
                    "contains_answer": contains_ans,
                    "text": c_text,
                }
            )

        pending_trackers.append(
            _QuestionTracker(
                sample=sample,
                formatted_chunks=formatted_chunks,
                has_gold_chunk=any(ch["contains_answer"] for ch in formatted_chunks),
                ret_info=prepared.retrieval_per_question[sample.question_id][rag_method],
                standard_context="\n\n".join(titled_passages),
                astute_context=titled_passages,
                retrieval_source="\n\n".join(judge_sources),
                judge_gt=format_ground_truth_with_aliases(sample.ground_truth, sample.aliases),
            )
        )

    resumed_count = len(results_by_qid)
    log(
        f"[{tag}] Bắt đầu Generation (model={branch.model}, gen_w={branch.gen_workers}, "
        f"judge={branch.judge_backend}/{branch.judge_model}, judge_w={branch.judge_workers}) "
        f"| resume={resumed_count}/{len(samples)}, cần chạy={len(pending_trackers)}"
    )

    interrupted = False
    if pending_trackers:
        state_lock = threading.Lock()
        futures_lock = threading.Lock()
        judge_futures: list[Future] = []
        done_count = resumed_count
        pending_judge_count = 0
        t_start = time.perf_counter()

        def _should_abort_for_backend(backend: str) -> bool:
            if stop_event.is_set():
                return True
            if backend == "vertex" and vertex_limiter is not None and vertex_limiter.is_stopped():
                return True
            return False

        def _finalize_mode(
            tracker: _QuestionTracker,
            mode_key: str,
            pred_entry: dict,
            failed: bool,
            was_judged: bool,
        ) -> None:
            nonlocal done_count, pending_judge_count
            finished_record: dict | None = None
            had_error = False
            local_done = 0
            local_pending_judge = 0

            with state_lock:
                if was_judged:
                    pending_judge_count -= 1
                tracker.predictions[mode_key] = pred_entry
                if failed:
                    tracker.had_api_error = True
                tracker.completed_modes += 1

                if tracker.completed_modes == len(GENERATION_MODES):
                    ordered_preds = {m: tracker.predictions[m] for m in GENERATION_MODES}
                    finished_record = {
                        "dataset": prepared.name,
                        "suite": args.suite,
                        "question_id": tracker.sample.question_id,
                        "question": tracker.sample.question,
                        "top_k": args.top_k,
                        "astute_t": args.astute_t,
                        "title_aware": True,
                        "ground_truth": {
                            "value": tracker.sample.ground_truth,
                            "aliases": tracker.sample.aliases,
                            "target_doc_ids": tracker.sample.relevant_doc_ids,
                        },
                        "retrieval": {
                            "retriever_name": rag_method,
                            "score_scale": SCORE_SCALE_NORMALIZED,
                            "hit": tracker.ret_info["hit"],
                            "precision": tracker.ret_info["precision"],
                            "recall": tracker.ret_info["recall"],
                            "has_gold_chunk": tracker.has_gold_chunk,
                            "chunks": tracker.formatted_chunks,
                            "all_methods": prepared.retrieval_per_question[
                                tracker.sample.question_id
                            ],
                        },
                        "predictions": ordered_preds,
                    }
                    results_by_qid[tracker.sample.question_id] = finished_record
                    had_error = tracker.had_api_error
                    done_count += 1
                    local_done = done_count
                    local_pending_judge = pending_judge_count

            if finished_record is not None:
                if not had_error:
                    append_jsonl_checkpoint(ckpt_rag_path, finished_record, lock=ckpt_lock)
                elapsed = time.perf_counter() - t_start
                newly_done = max(1, local_done - resumed_count)
                sec_per_q = elapsed / newly_done
                err_suffix = " [API_ERROR - không ghi ckpt]" if had_error else ""
                v_note = ""
                if vertex_limiter is not None:
                    st = vertex_limiter.stats()
                    v_note = f" | vertex={st['total_calls']}(60s:{st['calls_last_60s']})"
                log(
                    f"  [{tag}] {local_done}/{len(samples)} ({tracker.sample.question_id}) "
                    f"| ~{sec_per_q:.1f}s/câu | judge_q={local_pending_judge}{v_note}{err_suffix}"
                )

        def _run_judge_task(
            tracker: _QuestionTracker,
            mode_key: str,
            answer: str,
            extras: dict,
            em_score: int,
        ) -> None:
            nonlocal interrupted
            is_no_rag = mode_key == "no_rag"
            if _should_abort_for_backend(branch.judge_backend):
                interrupted = True
                with state_lock:
                    pending_judge_count -= 1
                return

            judge_client = tl_clients.get_generation_client(
                backend=branch.judge_backend,
                model=branch.judge_model,
                judge_model=branch.judge_model,
                role="judge",
            )
            try:
                judge_res, judge_failed = judge_answer_safely(
                    question=tracker.sample.question,
                    judge_client=judge_client,
                    judge_backend=branch.judge_backend,
                    vertex_limiter=vertex_limiter,
                    prediction=answer,
                    ground_truth=tracker.judge_gt,
                    retrieval_source="" if is_no_rag else tracker.retrieval_source,
                    is_no_rag=is_no_rag,
                    max_retries=args.max_retries,
                    label=f"{branch.name}:{prepared.name}:{tracker.sample.question_id}:{mode_key}:judge",
                )
            except FatalAPIError:
                interrupted = True
                with state_lock:
                    pending_judge_count -= 1
                return

            pred_entry: dict = {
                "answer": answer,
                "metrics": {
                    "em": float(em_score),
                    "faithfulness": judge_res["faithfulness"],
                    "correctness": float(judge_res["correctness"]),
                },
                "judge_reasons": judge_res["reasons"],
            }
            if mode_key == "astute_rag":
                pred_entry.update(extras)
            elif "raw_output" in extras:
                pred_entry["raw_output"] = extras["raw_output"]

            _finalize_mode(
                tracker=tracker,
                mode_key=mode_key,
                pred_entry=pred_entry,
                failed=judge_failed,
                was_judged=True,
            )

        def _run_gen_task(
            tracker: _QuestionTracker,
            mode_key: str,
            judge_pool: ThreadPoolExecutor | None,
        ) -> None:
            nonlocal pending_judge_count, interrupted
            is_no_rag = mode_key == "no_rag"
            if _should_abort_for_backend(branch.backend):
                interrupted = True
                return

            gen_client = tl_clients.get_generation_client(
                backend=branch.backend,
                model=branch.model,
                judge_model=branch.judge_model,
                role="gen",
            )

            def _invoke() -> str | dict:
                if mode_key == "no_rag":
                    return gen_client.no_rag_generation(query=tracker.sample.question)
                if mode_key == "standard_rag":
                    return gen_client.naive_rag_generation(
                        prompt=tracker.sample.question,
                        context=tracker.standard_context,
                    )
                if mode_key == "answer_refinement":
                    return gen_client.answer_refinement_generation(
                        prompt=tracker.sample.question,
                        context=tracker.astute_context,
                    )
                if mode_key == "astute_rag":
                    return gen_client.astute_generation(
                        prompt=tracker.sample.question,
                        context=tracker.astute_context,
                        t=args.astute_t,
                    )
                raise ValueError(f"Chế độ generation không hợp lệ: {mode_key}")

            try:
                raw_out = _call_backend_with_retry(
                    fn=_invoke,
                    backend=branch.backend,
                    vertex_limiter=vertex_limiter,
                    kind="generate",
                    max_retries=args.max_retries,
                    label=f"{branch.name}:{prepared.name}:{tracker.sample.question_id}:{mode_key}:gen",
                )
                answer, extras = parse_generation_output(raw_out)
                em_score = calc_exact_match(
                    answer, tracker.sample.ground_truth, tracker.sample.aliases
                )
            except FatalAPIError:
                interrupted = True
                return
            except Exception as exc:
                pred_entry = {
                    "answer": "",
                    "metrics": {
                        "em": 0.0,
                        "faithfulness": None if is_no_rag else 0.0,
                        "correctness": 0.0,
                    },
                    "judge_reasons": f"Lỗi khi gọi Generation ({mode_key}): {exc}",
                    "raw_output": "",
                }
                _finalize_mode(
                    tracker=tracker,
                    mode_key=mode_key,
                    pred_entry=pred_entry,
                    failed=True,
                    was_judged=False,
                )
                return

            if args.skip_judge or judge_pool is None:
                pred_entry = {
                    "answer": answer,
                    "metrics": {
                        "em": float(em_score),
                        "faithfulness": None,
                        "correctness": None,
                    },
                    "judge_reasons": "Skipped (--skip-judge)",
                }
                if mode_key == "astute_rag":
                    pred_entry.update(extras)
                elif "raw_output" in extras:
                    pred_entry["raw_output"] = extras["raw_output"]
                _finalize_mode(
                    tracker=tracker,
                    mode_key=mode_key,
                    pred_entry=pred_entry,
                    failed=False,
                    was_judged=False,
                )
                return

            with state_lock:
                pending_judge_count += 1
            jfut = judge_pool.submit(_run_judge_task, tracker, mode_key, answer, extras, em_score)
            with futures_lock:
                judge_futures.append(jfut)

        if args.skip_judge:
            with ThreadPoolExecutor(
                max_workers=max(1, branch.gen_workers),
                thread_name_prefix=f"{branch.name}-gen",
            ) as gen_pool:
                gen_futures = [
                    gen_pool.submit(_run_gen_task, tracker, mode_key, None)
                    for tracker in pending_trackers
                    for mode_key in GENERATION_MODES
                ]
                for fut in gen_futures:
                    fut.result()
        else:
            with ThreadPoolExecutor(
                max_workers=max(1, branch.judge_workers),
                thread_name_prefix=f"{branch.name}-judge",
            ) as judge_pool:
                with ThreadPoolExecutor(
                    max_workers=max(1, branch.gen_workers),
                    thread_name_prefix=f"{branch.name}-gen",
                ) as gen_pool:
                    gen_futures = [
                        gen_pool.submit(_run_gen_task, tracker, mode_key, judge_pool)
                        for tracker in pending_trackers
                        for mode_key in GENERATION_MODES
                    ]
                    for fut in gen_futures:
                        fut.result()

                for jfut in judge_futures:
                    jfut.result()

    # Tổng hợp chỉ trên các câu đã hoàn tất (bảo toàn thứ tự gốc)
    dataset_results = [
        results_by_qid[s.question_id] for s in samples if s.question_id in results_by_qid
    ]
    gen_totals: dict[str, dict[str, list[float]]] = {
        mode: {"em": [], "faithfulness": [], "correctness": []} for mode in GENERATION_MODES
    }
    for record in dataset_results:
        preds = record["predictions"]
        for mode in GENERATION_MODES:
            m_scores = preds[mode]["metrics"]
            if m_scores.get("em") is not None:
                gen_totals[mode]["em"].append(float(m_scores["em"]))
            if m_scores.get("correctness") is not None:
                gen_totals[mode]["correctness"].append(float(m_scores["correctness"]))
            if m_scores.get("faithfulness") is not None:
                gen_totals[mode]["faithfulness"].append(float(m_scores["faithfulness"]))

    dataset_gen_summary: dict[str, dict[str, float | None]] = {}
    for mode in GENERATION_MODES:
        em_l = gen_totals[mode]["em"]
        f_l = gen_totals[mode]["faithfulness"]
        c_l = gen_totals[mode]["correctness"]
        dataset_gen_summary[mode] = {
            "em": (sum(em_l) / len(em_l)) if em_l else None,
            "faithfulness": (sum(f_l) / len(f_l)) if f_l else None,
            "correctness": (sum(c_l) / len(c_l)) if c_l else None,
        }

    status = "TẠM DỪNG AN TOÀN (đã lưu checkpoint)" if interrupted else "Hoàn tất"
    log(f"[{tag}] {status} ({len(dataset_results)}/{len(samples)} câu).")
    return dataset_gen_summary, dataset_results, interrupted


def run_branch_pipeline(
    branch: ModelBranch,
    prepared_datasets: list[PreparedDataset],
    tl_clients: _ThreadLocalClients,
    vertex_limiter: VertexRateLimiter | None,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> dict:
    """Chạy toàn bộ các dataset cho 1 nhánh model, xuất fullresult.json + basic_metrics.xlsx (+ phân tích lỗi nếu bật)."""
    t_branch = time.perf_counter()
    datasets = [p.name for p in prepared_datasets]
    retrieval_summary = {p.name: p.ret_summary for p in prepared_datasets}
    overall_ret_summary = compute_overall_retrieval_summary(retrieval_summary, datasets)
    rag_selection = {p.name: p.rag_method for p in prepared_datasets}
    selected_overall_retriever = (
        prepared_datasets[0].rag_method if prepared_datasets else args.rag_retriever
    )

    generation_summary: dict[str, dict[str, dict[str, float | None]]] = {}
    all_results: list[dict] = []
    any_interrupted = False

    for prepared in prepared_datasets:
        ds_gen, ds_results, interrupted = evaluate_branch_on_dataset(
            branch=branch,
            prepared=prepared,
            tl_clients=tl_clients,
            vertex_limiter=vertex_limiter,
            stop_event=stop_event,
            args=args,
        )
        generation_summary[prepared.name] = ds_gen
        all_results.extend(ds_results)
        if interrupted:
            any_interrupted = True
            break

    # Điền khung rỗng cho dataset chưa kịp chạy nếu bị dừng giữa chừng để không lỗi export
    for ds in datasets:
        if ds not in generation_summary:
            generation_summary[ds] = {
                m: {"em": None, "faithfulness": None, "correctness": None}
                for m in GENERATION_MODES
            }

    full_result = {
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "pipeline": "run_wiki18_pipeline.py",
            "suite": args.suite,
            "branch": branch.name,
            "backend": branch.backend,
            "model": branch.model,
            "judge_policy": args.judge_policy,
            "judge_backend": branch.judge_backend,
            "judge_model": branch.judge_model,
            "skip_judge": args.skip_judge,
            "embedding_model": args.embedding_model,
            "title_aware": True,
            "retrievers": list(RETRIEVERS),
            "top_k": args.top_k,
            "datasets": datasets,
            "labeled_counts": {p.name: p.labeled_count for p in prepared_datasets},
            "limit_per_dataset": args.limit,
            "rag_retriever_strategy": (
                f"overall_auto_{args.selection_metric}" if args.rag_retriever == "auto" else "fixed"
            ),
            "selected_overall_retriever": selected_overall_retriever,
            "rag_retriever_selection": rag_selection,
            "overall_retrieval_summary": overall_ret_summary,
            "chunk_score_scale": SCORE_SCALE_NORMALIZED,
            "gen_workers": branch.gen_workers,
            "judge_workers": branch.judge_workers,
            "vertex_rate_limit": vertex_limiter.stats() if vertex_limiter is not None else None,
            "interrupted": any_interrupted,
            "completed_questions": len(all_results),
            "elapsed_seconds": round(time.perf_counter() - t_branch, 2),
        },
        "retrieval_summary": retrieval_summary,
        "generation_summary": generation_summary,
        "results": all_results,
    }

    paths, console_summary = export_evaluation_outputs(
        output_dir=branch.output_dir,
        full_result=full_result,
        datasets=datasets,
        retrieval_summary=retrieval_summary,
        generation_summary=generation_summary,
    )

    if args.run_analysis and all_results and not any_interrupted:
        try:
            analysis_paths, _, _ = run_offline_analysis(
                input_json=paths["fullresult"],
                output_dir=branch.output_dir,
            )
            paths.update(analysis_paths)
        except Exception as exc:
            log(f"  [Cảnh báo] Không thể chạy offline analysis cho nhánh {branch.name}: {exc}")

    elapsed_min = (time.perf_counter() - t_branch) / 60.0
    state_label = "TẠM DỪNG (ĐÃ LƯU CHECKPOINT)" if any_interrupted else "HOÀN TẤT"
    log(
        f"\n================ {state_label} NHÁNH {branch.name.upper()} ({branch.model}) "
        f"trong {elapsed_min:.2f} phút ================\n"
        f"{console_summary}\n"
        + "\n".join(f"  - {k}: {v}" for k, v in paths.items())
    )
    return {
        "branch": branch,
        "generation_summary": generation_summary,
        "paths": paths,
        "interrupted": any_interrupted,
        "elapsed_seconds": time.perf_counter() - t_branch,
    }


def _resolve_judge_for_branch(
    branch_backend: str, args: argparse.Namespace
) -> tuple[str, str]:
    """Xác định (judge_backend, judge_model) theo --judge-policy."""
    if args.judge_policy == "same":
        if branch_backend == "qwen":
            return "qwen", args.qwen_judge_model
        return "vertex", args.vertex_judge_model
    if args.judge_policy == "qwen":
        return "qwen", args.qwen_judge_model
    return "vertex", args.vertex_judge_model


def build_branches(args: argparse.Namespace) -> list[ModelBranch]:
    """Tạo danh sách nhánh model cần đánh giá song song."""
    selected = list(dict.fromkeys(args.branches))
    branches: list[ModelBranch] = []
    for name in selected:
        if name == "qwen":
            j_backend, j_model = _resolve_judge_for_branch("qwen", args)
            branches.append(
                ModelBranch(
                    name="qwen",
                    backend="qwen",
                    model=args.qwen_model,
                    judge_backend=j_backend,
                    judge_model=j_model,
                    output_dir=Path(args.qwen_output_dir),
                    gen_workers=max(1, args.qwen_workers),
                    judge_workers=max(1, args.judge_workers),
                )
            )
        elif name == "gemini":
            j_backend, j_model = _resolve_judge_for_branch("vertex", args)
            branches.append(
                ModelBranch(
                    name="gemini",
                    backend="vertex",
                    model=args.gemini_model,
                    judge_backend=j_backend,
                    judge_model=j_model,
                    output_dir=Path(args.gemini_output_dir),
                    gen_workers=max(1, args.gemini_workers),
                    judge_workers=max(1, args.judge_workers),
                )
            )
    return branches


def _print_branch_comparison(branch_outputs: list[dict], datasets: list[str]) -> None:
    if len(branch_outputs) < 2:
        return
    lines = ["\n================ SO SÁNH OVERALL GIỮA CÁC NHÁNH MODEL ================"]
    for mode in GENERATION_MODES:
        lines.append(f"\n[{GENERATION_MODE_LABELS.get(mode, mode)}]")
        for item in branch_outputs:
            branch: ModelBranch = item["branch"]
            gen_sum = item["generation_summary"]
            em_vals = [float(gen_sum[ds][mode]["em"]) for ds in datasets if gen_sum[ds][mode]["em"] is not None]
            corr_vals = [float(gen_sum[ds][mode]["correctness"]) for ds in datasets if gen_sum[ds][mode]["correctness"] is not None]
            faith_vals = [float(gen_sum[ds][mode]["faithfulness"]) for ds in datasets if gen_sum[ds][mode]["faithfulness"] is not None]
            em_s = f"{sum(em_vals) / len(em_vals):.2f}" if em_vals else "N/A"
            c_s = f"{sum(corr_vals) / len(corr_vals):.2f}" if corr_vals else "N/A"
            f_s = f"{sum(faith_vals) / len(faith_vals):.2f}" if faith_vals else "N/A"
            lines.append(
                f"  - {branch.name.upper():<7} ({branch.model:<22}) | "
                f"EM: {em_s:<4} | Faithfulness: {f_s:<4} | Correctness: {c_s:<4} | "
                f"Output: {branch.output_dir}"
            )
    log("\n".join(lines))


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    supported = list_supported_datasets(args.suite)
    datasets = [ds.strip().lower() for ds in args.datasets]
    invalid = [ds for ds in datasets if ds not in supported]
    if invalid:
        raise ValueError(
            f"Dataset không hợp lệ cho suite '{args.suite}': {invalid}. Hỗ trợ: {supported}"
        )

    branches = build_branches(args)

    log("=== KHỞI ĐỘNG PIPELINE BEST-PRACTICE (run_wiki18_pipeline.py) ===")
    log(f"  Suite        : {args.suite} | Datasets: {', '.join(datasets)} (limit={args.limit}, top_k={args.top_k})")
    log(f"  IndexStore   : {args.index_root} (title_aware=True)")
    log(
        f"  Vertex Guard : max_rpm={args.vertex_rpm}, max_concurrency={args.vertex_max_concurrency}, "
        f"min_interval={args.vertex_min_interval}s, jitter=[{args.vertex_jitter_min}, {args.vertex_jitter_max}]s, "
        f"429_cooldown={args.vertex_cooldown_429}s, max_calls={args.max_vertex_calls}"
    )
    log(f"  Judge Policy : {args.judge_policy} (skip_judge={args.skip_judge})")
    for b in branches:
        log(
            f"  Nhánh {b.name.upper():<6} : gen={b.backend}/{b.model} (w={b.gen_workers}) | "
            f"judge={b.judge_backend}/{b.judge_model} (w={b.judge_workers}) -> '{b.output_dir}'"
        )

    # Stage 0: Pre-flight check & dự toán Vertex calls (0 API calls)
    run_preflight_and_estimate(datasets=datasets, branches=branches, args=args)
    if args.dry_run:
        log("\n[DRY-RUN HOÀN TẤT] Đã kiểm tra dữ liệu và dự toán lưu lượng, không gọi API nào.")
        return

    # Cài đặt VertexRateLimiter toàn cục dùng chung cho toàn tiến trình
    rate_cfg = RateLimitConfig(
        max_rpm=args.vertex_rpm,
        max_concurrency=args.vertex_max_concurrency,
        min_interval_seconds=args.vertex_min_interval,
        jitter_min_seconds=args.vertex_jitter_min,
        jitter_max_seconds=args.vertex_jitter_max,
        cooldown_429_base_seconds=args.vertex_cooldown_429,
        max_consecutive_429=args.vertex_max_consecutive_429,
        max_total_calls=args.max_vertex_calls,
    )
    vertex_limiter = configure_global_vertex_limiter(rate_cfg, log_fn=log)
    assert vertex_limiter is not None

    stop_event = threading.Event()

    def _handle_signal(signum: int, _frame: object) -> None:
        if not stop_event.is_set():
            log(f"\n[SIGNAL {signum}] Đang dừng mềm và bảo toàn checkpoint...")
            stop_event.set()
            vertex_limiter.stop(f"Nhận tín hiệu dừng ({signum}).")

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    tl_clients = _ThreadLocalClients(
        vertex_limiter=vertex_limiter,
        vertex_timeout=args.vertex_timeout,
    )

    # Stage 1: Chuẩn bị dùng chung IndexStore & Retrieval
    t0 = time.perf_counter()
    prepared_datasets: list[PreparedDataset] = []
    try:
        for ds in datasets:
            if stop_event.is_set() or vertex_limiter.is_stopped():
                break
            prepared_datasets.append(
                prepare_shared_dataset(
                    dataset_name=ds,
                    branches=branches,
                    tl_clients=tl_clients,
                    vertex_limiter=vertex_limiter,
                    args=args,
                )
            )
    except FatalAPIError as exc:
        log(f"\n[DỪNG AN TOÀN Ở STAGE 1] {exc}")
        log(f"  Thống kê Vertex AI: {vertex_limiter.stats()}")
        return

    if len(prepared_datasets) < len(datasets):
        log(
            f"\n[TẠM DỪNG Ở STAGE 1] Mới chuẩn bị {len(prepared_datasets)}/{len(datasets)} datasets. "
            "Chạy lại cùng câu lệnh để resume tiếp từ checkpoint."
        )
        log(f"  Thống kê Vertex AI: {vertex_limiter.stats()}")
        return

    retrieval_summary_all = {p.name: p.ret_summary for p in prepared_datasets}
    best_overall_method, overall_ret_summary = pick_best_overall_retrieval_method(
        retrieval_summary=retrieval_summary_all,
        datasets=datasets,
        selection_metric=args.selection_metric,
    )
    selected_rag_method = (
        best_overall_method if args.rag_retriever == "auto" else args.rag_retriever
    )
    for prepared in prepared_datasets:
        prepared.rag_method = selected_rag_method
        prepared.retrieved_for_rag = prepared.retrieved_cache[selected_rag_method]

    log(
        f"\n[Stage 1 xong] Chuẩn bị Retrieval cho {len(datasets)} datasets trong "
        f"{time.perf_counter() - t0:.1f}s."
    )
    log(
        f"================ CHỐT RETRIEVER OVERALL (metric={args.selection_metric}) ================"
    )
    for method in RETRIEVERS:
        s = overall_ret_summary[method]
        marker = " <-- ĐƯỢC CHỌN" if method == selected_rag_method else ""
        log(
            f"  - {method.upper():<6} | All(H={s['hit_rate']:.4f}, P={s['precision']:.4f}, R={s['recall']:.4f}) "
            f"| Labeled(H={s['hit_rate_labeled']:.4f}, R={s['recall_labeled']:.4f}){marker}"
        )

    if args.retrieval_only:
        log(f"\n[--retrieval-only] Hoàn tất Stage 1. Thống kê Vertex AI: {vertex_limiter.stats()}")
        return

    # Stage 2: Chạy song song các nhánh model (nhánh Qwen chạy tự do, mọi Vertex calls qua limiter chung)
    log("\n[Stage 2] Đang chạy song song các nhánh model (Vertex AI đi qua limiter chung)...")
    branch_outputs: list[dict] = []
    if len(branches) == 1:
        branch_outputs.append(
            run_branch_pipeline(
                branch=branches[0],
                prepared_datasets=prepared_datasets,
                tl_clients=tl_clients,
                vertex_limiter=vertex_limiter,
                stop_event=stop_event,
                args=args,
            )
        )
    else:
        with ThreadPoolExecutor(max_workers=len(branches), thread_name_prefix="branch") as pool:
            future_map = {
                pool.submit(
                    run_branch_pipeline,
                    branch,
                    prepared_datasets,
                    tl_clients,
                    vertex_limiter,
                    stop_event,
                    args,
                ): branch
                for branch in branches
            }
            ordered_results: dict[str, dict] = {}
            for fut in as_completed(future_map):
                res = fut.result()
                ordered_results[res["branch"].name] = res
            branch_outputs = [ordered_results[b.name] for b in branches]

    _print_branch_comparison(branch_outputs, datasets)
    log(f"\n[TỔNG KẾT VERTEX AI LIMITER] {vertex_limiter.stats()}")


if __name__ == "__main__":
    main()

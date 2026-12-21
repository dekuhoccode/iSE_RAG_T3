from __future__ import annotations

import argparse
import json
import math
import random
import re
import shutil
import threading
import time
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, TypeVar

import numpy as np

from ai_client import QwenAIClient, VertexAIClient, get_configured_model
from eval.loader import get_dataset_config, load_chunks, load_test_samples
from eval.metrics import calc_exact_match, calc_retrieval_metrics, extract_answer
from eval.reporter import (
    GENERATION_MODE_LABELS,
    export_evaluation_outputs,
)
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
    normalize_legacy_retrieved_chunks,
    normalize_rrf_scores,
)
from schema import Chunk, EvalSample, RetrievedChunk

DEFAULT_DATASETS = ["nq", "triviaqa", "bioasq", "popqa"]
SUPPORTED_DATASETS = ["nq", "triviaqa", "bioasq", "popqa", "asqa", "rgb"]
RETRIEVERS = ("bm25", "dense", "hybrid")
GENERATION_MODES = ("no_rag", "standard_rag", "answer_refinement", "astute_rag")

DEFAULT_QWEN_OUTPUT_DIR = "output qwen 12 12 2026"
DEFAULT_GEMINI_OUTPUT_DIR = "output gemini 13 12 2026"
DEFAULT_GEMINI_MODEL = get_configured_model("GEMINI_GEN_MODEL", "gemini-2.5-flash-lite")
DEFAULT_JUDGE_MODEL = get_configured_model("GEMINI_JUDGE_MODEL", "gemini-3.8-flash")
DEFAULT_EMBEDDING_MODEL = get_configured_model("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")

T = TypeVar("T")

_PRINT_LOCK = threading.Lock()


def log(message: str) -> None:
    """In log an toàn đa luồng, tự flush ngay lập tức."""
    with _PRINT_LOCK:
        print(message, flush=True)


def parse_args() -> argparse.Namespace:
    """Đọc tham số dòng lệnh cho pipeline đánh giá đa luồng & song song đa model."""
    parser = argparse.ArgumentParser(
        description=(
            "Chạy đánh giá RAG tối ưu đa luồng: tách riêng hàng đợi Generation và "
            "Judge song song, đồng thời benchmark song song Qwen (self-hosted) và "
            "Gemini Flash Lite vào 2 thư mục output độc lập."
        )
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=DEFAULT_DATASETS,
        choices=SUPPORTED_DATASETS,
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
        help="Giới hạn số câu hỏi mỗi dataset (ví dụ: --limit 2 để chạy smoke test).",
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
        help=(
            "Phương pháp retrieval dùng làm ngữ cảnh cho Generation "
            "(mặc định: auto — chọn 1 phương pháp có điểm Overall cao nhất cho toàn bộ datasets)."
        ),
    )
    parser.add_argument(
        "--astute-t",
        type=int,
        default=1,
        help="Số vòng lặp hợp nhất t của ASTUTE RAG (mặc định: 1).",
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
    parser.add_argument(
        "--qwen-model",
        default=QwenAIClient.DEFAULT_MODEL,
        help=f"Tên model nhánh Qwen (mặc định: {QwenAIClient.DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--gemini-model",
        default=DEFAULT_GEMINI_MODEL,
        help=f"Tên model nhánh Gemini Lite (mặc định: {DEFAULT_GEMINI_MODEL}).",
    )
    parser.add_argument(
        "--judge-backend",
        default="vertex",
        choices=["vertex", "qwen"],
        help="Backend AI sử dụng cho LLM Judge (mặc định: vertex).",
    )
    parser.add_argument(
        "--judge-model",
        default=DEFAULT_JUDGE_MODEL,
        help=f"Tên model dùng cho LLM Judge (mặc định: {DEFAULT_JUDGE_MODEL}).",
    )
    parser.add_argument(
        "--embedding-model",
        default=DEFAULT_EMBEDDING_MODEL,
        help=f"Tên model embedding cho Dense/Hybrid retrieval (mặc định: {DEFAULT_EMBEDDING_MODEL}).",
    )
    parser.add_argument(
        "--index-root",
        default="storage",
        help="Thư mục gốc chứa index từng dataset nếu đã build sẵn (mặc định: storage).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=20,
        help="Kích thước batch khi gọi API embedding (mặc định: 20).",
    )
    parser.add_argument(
        "--qwen-workers",
        type=int,
        default=1,
        help="Số luồng gọi Generation cho Qwen self-hosted (mặc định: 1 để không nghẽn queue tuần tự).",
    )
    parser.add_argument(
        "--gemini-workers",
        type=int,
        default=6,
        help="Số luồng gọi Generation song song cho Gemini (mặc định: 6).",
    )
    parser.add_argument(
        "--judge-workers",
        type=int,
        default=8,
        help="Số luồng gọi LLM Judge song song cho mỗi nhánh model (mặc định: 8).",
    )
    parser.add_argument(
        "--embed-workers",
        type=int,
        default=4,
        help="Số luồng gọi API embedding song song theo batch (mặc định: 4).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Số lần thử lại khi gặp lỗi API tạm thời/timeout/rate-limit (mặc định: 3).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="Thời gian nghỉ giữa các lần gọi API trong cùng 1 worker tính bằng giây (mặc định: 0.0).",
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
        help="Các nhánh muốn xóa checkpoint RAG cũ để chạy lại from scratch (vẫn tái sử dụng Retrieval chung).",
    )
    return parser.parse_args()


@dataclass(frozen=True)
class ModelBranch:
    """Cấu hình độc lập cho một nhánh model benchmark."""

    name: str
    backend: str
    model: str
    output_dir: Path
    gen_workers: int


@dataclass
class PreparedDataset:
    """Dữ liệu Retrieval dùng chung (đảm bảo công bằng 100% giữa mọi nhánh model)."""

    name: str
    display_name: str
    samples: list[EvalSample]
    ret_summary: dict[str, dict[str, float]]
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
    """Khởi tạo AI client theo từng thread (tránh chia sẻ state mutable giữa các luồng)."""

    def __init__(self) -> None:
        self._local = threading.local()

    def get_vertex(self, role: str = "gen") -> VertexAIClient:
        clients: dict[str, VertexAIClient] | None = getattr(
            self._local, "vertex_clients", None
        )
        if clients is None:
            clients = {}
            self._local.vertex_clients = clients
        if role not in clients:
            clients[role] = VertexAIClient(role=role)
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
        cache: dict[tuple[str, str, str, str], GenerationClient] = getattr(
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


def _call_with_retry(
    fn: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 2.0,
    label: str = "",
) -> T:
    """Thực thi hàm gọi API với exponential backoff + jitter khi gặp lỗi tạm thời."""
    last_exc: Exception | None = None
    attempts = max(1, max_retries + 1)
    for attempt in range(attempts):
        try:
            return fn()
        except (ValueError, TypeError, KeyError, FileNotFoundError):
            raise
        except Exception as exc:
            last_exc = exc
            if attempt + 1 >= attempts:
                break
            wait_s = base_delay * (2**attempt) + random.uniform(0.0, 0.75)
            log(
                f"  [Retry {attempt + 1}/{max_retries}] {label}: "
                f"{type(exc).__name__}: {str(exc)[:140]} (chờ {wait_s:.1f}s)"
            )
            time.sleep(wait_s)
    assert last_exc is not None
    raise last_exc


def load_jsonl_checkpoint(path: Path) -> list[dict]:
    """Đọc các dòng JSON hợp lệ từ file checkpoint (bỏ qua dòng lỗi nếu bị ngắt giữa chừng)."""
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
    """Ghi nối 1 bản ghi JSON vào file checkpoint (an toàn đa luồng) và flush ngay xuống đĩa."""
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


def pick_best_retrieval_method(dataset_retrieval_summary: dict[str, dict[str, float]]) -> str:
    """Chọn phương thức retrieval tốt nhất trên 1 bảng summary (ưu tiên hit_rate -> recall -> precision)."""
    tie_priority = {"hybrid": 2, "dense": 1, "bm25": 0}
    return max(
        dataset_retrieval_summary.keys(),
        key=lambda m: (
            dataset_retrieval_summary[m]["hit_rate"],
            dataset_retrieval_summary[m]["recall"],
            dataset_retrieval_summary[m]["precision"],
            tie_priority.get(m, 0),
        ),
    )


def compute_overall_retrieval_summary(
    retrieval_summary: dict[str, dict[str, dict[str, float]]],
    datasets: list[str],
    retrievers: tuple[str, ...] = RETRIEVERS,
) -> dict[str, dict[str, float]]:
    """Tính trung bình Overall (macro-average) cho từng phương pháp retrieval trên toàn bộ datasets."""
    n_ds = len(datasets) or 1
    overall: dict[str, dict[str, float]] = {}
    for method in retrievers:
        overall[method] = {
            metric: sum(
                float(retrieval_summary.get(ds, {}).get(method, {}).get(metric, 0.0))
                for ds in datasets
            )
            / n_ds
            for metric in ("hit_rate", "precision", "recall")
        }
    return overall


def pick_best_overall_retrieval_method(
    retrieval_summary: dict[str, dict[str, dict[str, float]]],
    datasets: list[str],
    retrievers: tuple[str, ...] = RETRIEVERS,
) -> tuple[str, dict[str, dict[str, float]]]:
    """Chọn 1 phương thức retrieval duy nhất có điểm Overall cao nhất cho toàn bộ datasets."""
    overall_summary = compute_overall_retrieval_summary(
        retrieval_summary=retrieval_summary,
        datasets=datasets,
        retrievers=retrievers,
    )
    return pick_best_retrieval_method(overall_summary), overall_summary


def _sync_resumed_rag_chunks(
    record: dict,
    latest_chunks: list[RetrievedChunk],
    method: str,
) -> None:
    """Đảm bảo bản ghi checkpoint RAG cũ cũng có score chuẩn hóa [0, 1] và raw_score."""
    ret_block = record.setdefault("retrieval", {})
    old_chunks = ret_block.get("chunks")
    if not isinstance(old_chunks, list):
        return

    already_normalized = (
        ret_block.get("score_scale") == SCORE_SCALE_NORMALIZED
        and all(isinstance(ch, dict) and "raw_score" in ch for ch in old_chunks)
    )
    if already_normalized:
        return

    if (
        len(old_chunks) == len(latest_chunks)
        and all(
            isinstance(o, dict)
            and o.get("doc_id") == n["doc_id"]
            and o.get("text") == n["text"]
            for o, n in zip(old_chunks, latest_chunks)
        )
    ):
        for old_ch, new_ch in zip(old_chunks, latest_chunks):
            old_ch["score"] = float(new_ch["score"])
            old_ch["raw_score"] = float(new_ch.get("raw_score", new_ch["score"]))
        ret_block["score_scale"] = SCORE_SCALE_NORMALIZED
        return

    if method in ("dense", "hybrid"):
        converted, ok = normalize_legacy_retrieved_chunks(
            method=method,
            retrieved_chunks=[
                {
                    "chunk_id": ch.get("chunk_id", ""),
                    "doc_id": ch.get("doc_id", ""),
                    "text": ch.get("text", ""),
                    "score": ch.get("score", 0.0),
                    **({"raw_score": ch["raw_score"]} if "raw_score" in ch else {}),
                }
                for ch in old_chunks
                if isinstance(ch, dict)
            ],
        )
        if ok and len(converted) == len(old_chunks):
            for old_ch, conv_ch in zip(old_chunks, converted):
                old_ch["score"] = float(conv_ch["score"])
                old_ch["raw_score"] = float(conv_ch.get("raw_score", conv_ch["score"]))
            ret_block["score_scale"] = SCORE_SCALE_NORMALIZED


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


def judge_answer_safely(
    question: str,
    judge_client: GenerationClient,
    prediction: str,
    ground_truth: str,
    retrieval_source: str,
    is_no_rag: bool = False,
    max_retries: int = 3,
    label: str = "",
) -> tuple[dict[str, float | str | None], bool]:
    """Gọi llm_judge kèm retry & bắt lỗi; gán faithfulness=None với chế độ No RAG."""
    try:
        res = _call_with_retry(
            lambda: judge_client.llm_judge(
                question=question,
                prediction=prediction,
                ground_truth=ground_truth,
                retrieval_source=retrieval_source,
            ),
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
    except Exception as exc:
        return {
            "faithfulness": None if is_no_rag else 0.0,
            "correctness": 0.0,
            "reasons": f"Lỗi khi gọi LLM Judge: {exc}",
        }, True


def _bm25_tokenize(text: str) -> list[str]:
    """Tokenizer giống hệt RetrievalClient._tokenize để đảm bảo điểm BM25 khớp 100% main.py."""
    return re.findall(r"\w+", text.lower())


class FastRetriever:
    """Bộ truy xuất BM25 / Dense / Hybrid khớp công thức 100% với RetrievalClient nhưng cache index trên RAM."""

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
            if vectors is not None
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
            tokenized_docs = [_bm25_tokenize(c.text) for c in chunks]
            doc_lens = [len(toks) for toks in tokenized_docs]
            avgdl = sum(doc_lens) / n or 1.0
            self.doc_norm_factors = [
                k1 * (1.0 - b + b * dl / avgdl) for dl in doc_lens
            ]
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

    def bm25_scores(self, query: str) -> list[float]:
        scores, _ = self.bm25_scores_with_bound(query)
        return scores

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


def _embed_texts_parallel(
    texts: list[str],
    tl_clients: _ThreadLocalClients,
    embedding_model: str,
    batch_size: int,
    embed_workers: int,
    max_retries: int,
    label: str,
    delay: float = 0.0,
) -> np.ndarray:
    """Embed danh sách văn bản song song theo batch, bảo toàn đúng thứ tự ban đầu."""
    if not texts:
        return np.empty((0, 0), dtype=np.float32)

    batches = [
        (idx, texts[start : start + batch_size])
        for idx, start in enumerate(range(0, len(texts), batch_size))
    ]
    results: list[list[list[float]] | None] = [None] * len(batches)

    def _run_batch(batch_idx: int, batch_texts: list[str]) -> tuple[int, list[list[float]]]:
        embs = _call_with_retry(
            lambda: tl_clients.get_vertex(role="embed").embed(batch_texts, model=embedding_model),
            max_retries=max_retries,
            label=f"{label} batch {batch_idx + 1}/{len(batches)}",
        )
        if delay > 0:
            time.sleep(delay)
        return batch_idx, embs

    done_texts = 0
    with ThreadPoolExecutor(
        max_workers=max(1, embed_workers), thread_name_prefix="embed"
    ) as pool:
        futures = [pool.submit(_run_batch, idx, b_texts) for idx, b_texts in batches]
        for fut in as_completed(futures):
            b_idx, embs = fut.result()
            results[b_idx] = embs
            done_texts += len(embs)
            if done_texts % 200 < batch_size or done_texts == len(texts):
                log(f"    [{label}] Đã embed {done_texts}/{len(texts)}")

    flat: list[list[float]] = []
    for chunk_embs in results:
        assert chunk_embs is not None
        flat.extend(chunk_embs)
    return np.asarray(flat, dtype=np.float32)


def _load_or_build_shared_chunks_and_vectors(
    dataset_name: str,
    corpus_dir: str,
    index_dir: str,
    branch_ckpt_dirs: list[Path],
    tl_clients: _ThreadLocalClients,
    args: argparse.Namespace,
) -> tuple[list[Chunk], np.ndarray]:
    """Nạp chunks & vectors dùng chung; ưu tiên IndexStore hoặc checkpoint có sẵn ở bất kỳ nhánh nào."""
    resume = not args.no_resume
    store = IndexStore(index_dir=index_dir)
    if store.chunk_path.is_file() and store.embed_path.is_file():
        log(f"  [Loader] Đang đọc chunks và embeddings từ '{index_dir}'...")
        return store.load_all()

    chunks = load_chunks(index_dir=index_dir, corpus_dir=corpus_dir)
    chunk_ids = [c.chunk_id for c in chunks]

    if store.embed_path.is_file():
        log(f"  [Loader] Đang đọc embeddings từ '{store.embed_path}'...")
        _, vectors = store.load_embeddings()
        return chunks, vectors

    # Tìm checkpoint embedding đầy đủ (hoặc dài nhất) đã có ở bất kỳ nhánh nào
    best_vectors: np.ndarray | None = None
    best_source: Path | None = None
    if resume:
        for ckpt_dir in branch_ckpt_dirs:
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
        log(f"  [Loader] Tái sử dụng đủ {len(chunks)} embeddings từ '{best_source}'.")
        vectors = best_vectors
    else:
        start_idx = len(best_vectors) if best_vectors is not None else 0
        if start_idx > 0:
            log(
                f"  [Loader] Tiếp tục embed song song từ checkpoint ({start_idx}/{len(chunks)} chunks)..."
            )
        else:
            log(
                f"  [Loader] Đang embed song song {len(chunks)} chunks "
                f"(batch_size={args.batch_size}, workers={args.embed_workers})..."
            )

        remaining_texts = [c.text for c in chunks[start_idx:]]
        new_vecs = _embed_texts_parallel(
            texts=remaining_texts,
            tl_clients=tl_clients,
            embedding_model=args.embedding_model,
            batch_size=args.batch_size,
            embed_workers=args.embed_workers,
            max_retries=args.max_retries,
            label=f"{dataset_name.upper()} chunks",
            delay=args.delay,
        )
        vectors = (
            np.vstack([best_vectors, new_vecs]).astype(np.float32)
            if best_vectors is not None and len(best_vectors) > 0
            else new_vecs
        )

    # Đồng bộ checkpoint embeddings về thư mục của từng nhánh để mỗi nhánh tự đứng độc lập
    ids_payload = "\n".join(chunk_ids)
    for ckpt_dir in branch_ckpt_dirs:
        ckpt_dir.mkdir(parents=True, exist_ok=True)
        vec_path = ckpt_dir / "checkpoint_embeddings.npy"
        ids_path = ckpt_dir / "checkpoint_chunk_ids.txt"
        if not resume or not vec_path.is_file() or not ids_path.is_file():
            ids_path.write_text(ids_payload, encoding="utf-8")
            np.save(vec_path, vectors)

    return chunks, vectors


def prepare_shared_dataset(
    dataset_name: str,
    branches: list[ModelBranch],
    tl_clients: _ThreadLocalClients,
    args: argparse.Namespace,
) -> PreparedDataset:
    """Chuẩn bị dùng chung Bước 1 (Chunks/Embeddings) & Bước 2 (Retrieval BM25/Dense/Hybrid) cho 1 dataset."""
    cfg = get_dataset_config(dataset_name)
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

    log(f"\n==================== [PREPARE RETRIEVAL] {cfg['display_name']} ====================")
    samples = load_test_samples(cfg["eval_path"], max_samples=args.limit)
    log(f"[1/2] Đã nạp {len(samples)} câu hỏi từ '{cfg['eval_path']}'.")

    # Gom checkpoint retrieval sẵn có từ tất cả nhánh (ưu tiên bản ghi đã chuẩn hóa [0, 1])
    retrieval_ckpt: dict[tuple[str, str], dict] = {}
    normalized_keys: set[tuple[str, str]] = set()
    if resume:
        for ckpt_dir in branch_ckpt_dirs:
            ret_path = ckpt_dir / "checkpoint_retrieval.jsonl"
            for row in load_jsonl_checkpoint(ret_path):
                if row.get("top_k") != args.top_k:
                    continue
                method_name = row.get("method")
                qid = row.get("question_id")
                if not method_name or not qid:
                    continue
                key = (method_name, qid)
                if row.get("score_scale") == SCORE_SCALE_NORMALIZED:
                    retrieval_ckpt[key] = row
                    normalized_keys.add(key)
                elif key not in normalized_keys and key not in retrieval_ckpt:
                    converted_chunks, ok = normalize_legacy_retrieved_chunks(
                        method=method_name,
                        retrieved_chunks=row.get("retrieved_chunks", []),
                    )
                    if ok:
                        retrieval_ckpt[key] = {
                            **row,
                            "score_scale": SCORE_SCALE_NORMALIZED,
                            "retrieved_chunks": converted_chunks,
                        }

    missing_vector_samples = [
        s
        for s in samples
        if any((m, s.question_id) not in retrieval_ckpt for m in ("dense", "hybrid"))
    ]
    missing_vector_qids = {s.question_id for s in missing_vector_samples}
    missing_bm25_only_samples = [
        s
        for s in samples
        if ("bm25", s.question_id) not in retrieval_ckpt
        and s.question_id not in missing_vector_qids
    ]

    if missing_vector_samples:
        chunks, vectors = _load_or_build_shared_chunks_and_vectors(
            dataset_name=dataset_name,
            corpus_dir=cfg["corpus_dir"],
            index_dir=str(Path(args.index_root) / dataset_name),
            branch_ckpt_dirs=branch_ckpt_dirs,
            tl_clients=tl_clients,
            args=args,
        )
        log(
            f"[2/2] Đang tính Retrieval (BM25/Dense/Hybrid, top_k={args.top_k}, score=[0, 1]) cho "
            f"{len(missing_vector_samples)}/{len(samples)} câu chưa có checkpoint..."
        )
        retriever = FastRetriever(chunks=chunks, vectors=vectors)
        query_vecs = _embed_texts_parallel(
            texts=[s.question for s in missing_vector_samples],
            tl_clients=tl_clients,
            embedding_model=args.embedding_model,
            batch_size=args.batch_size,
            embed_workers=args.embed_workers,
            max_retries=args.max_retries,
            label=f"{dataset_name.upper()} queries",
            delay=args.delay,
        )

        for sample, q_vec in zip(missing_vector_samples, query_vecs):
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
                    "retrieved_chunks": retrieved,
                    "retrieved_doc_ids": retrieved_doc_ids,
                    "metrics": metrics,
                }

        for sample in missing_bm25_only_samples:
            retrieved = retriever.bm25_retrieve_top_k(query=sample.question, top_k=args.top_k)
            retrieved_doc_ids = [c["doc_id"] for c in retrieved]
            metrics = calc_retrieval_metrics(retrieved_doc_ids, sample.relevant_doc_ids)
            retrieval_ckpt[("bm25", sample.question_id)] = {
                "method": "bm25",
                "question_id": sample.question_id,
                "top_k": args.top_k,
                "score_scale": SCORE_SCALE_NORMALIZED,
                "retrieved_chunks": retrieved,
                "retrieved_doc_ids": retrieved_doc_ids,
                "metrics": metrics,
            }
    else:
        if missing_bm25_only_samples:
            log(
                f"[2/2] Chuẩn hóa lại cục bộ BM25 ([0, 1], không tốn API) cho "
                f"{len(missing_bm25_only_samples)}/{len(samples)} câu từ checkpoint cũ..."
            )
            chunks = load_chunks(
                index_dir=str(Path(args.index_root) / dataset_name),
                corpus_dir=cfg["corpus_dir"],
            )
            bm25_retriever = FastRetriever(chunks=chunks, vectors=None)
            for sample in missing_bm25_only_samples:
                retrieved = bm25_retriever.bm25_retrieve_top_k(
                    query=sample.question, top_k=args.top_k
                )
                retrieved_doc_ids = [c["doc_id"] for c in retrieved]
                metrics = calc_retrieval_metrics(retrieved_doc_ids, sample.relevant_doc_ids)
                retrieval_ckpt[("bm25", sample.question_id)] = {
                    "method": "bm25",
                    "question_id": sample.question_id,
                    "top_k": args.top_k,
                    "score_scale": SCORE_SCALE_NORMALIZED,
                    "retrieved_chunks": retrieved,
                    "retrieved_doc_ids": retrieved_doc_ids,
                    "metrics": metrics,
                }
        else:
            log(
                f"[2/2] Tái sử dụng 100% checkpoint Retrieval ({len(samples) * len(RETRIEVERS)} bản ghi) cho {cfg['display_name']}."
            )
        # Đồng bộ luôn checkpoint_embeddings.npy nếu có sẵn ở một nhánh để các nhánh đều tự độc lập
        src_emb_dir = next(
            (
                d
                for d in branch_ckpt_dirs
                if (d / "checkpoint_embeddings.npy").is_file()
                and (d / "checkpoint_chunk_ids.txt").is_file()
            ),
            None,
        )
        if src_emb_dir is not None:
            for ckpt_dir in branch_ckpt_dirs:
                if ckpt_dir == src_emb_dir:
                    continue
                dst_vec = ckpt_dir / "checkpoint_embeddings.npy"
                dst_ids = ckpt_dir / "checkpoint_chunk_ids.txt"
                if not dst_vec.is_file():
                    shutil.copy2(src_emb_dir / "checkpoint_embeddings.npy", dst_vec)
                if not dst_ids.is_file():
                    shutil.copy2(src_emb_dir / "checkpoint_chunk_ids.txt", dst_ids)

    # Đồng bộ checkpoint_retrieval.jsonl đầy đủ (đã chuẩn hóa [0, 1]) cho từng nhánh
    for ckpt_dir in branch_ckpt_dirs:
        ret_path = ckpt_dir / "checkpoint_retrieval.jsonl"
        existing_norm_keys: set[tuple[str, str]] = set()
        if resume:
            for row in load_jsonl_checkpoint(ret_path):
                if (
                    row.get("top_k") == args.top_k
                    and row.get("score_scale") == SCORE_SCALE_NORMALIZED
                ):
                    existing_norm_keys.add((row["method"], row["question_id"]))
        for method in RETRIEVERS:
            for sample in samples:
                key = (method, sample.question_id)
                if key not in existing_norm_keys:
                    append_jsonl_checkpoint(ret_path, retrieval_ckpt[key])

    # Tổng hợp Retrieval summary & cache cho bước Generation
    retrieved_cache: dict[str, dict[str, list[RetrievedChunk]]] = {m: {} for m in RETRIEVERS}
    retrieval_per_question: dict[str, dict[str, dict]] = {s.question_id: {} for s in samples}
    dataset_ret_summary: dict[str, dict[str, float]] = {}

    n = len(samples) or 1
    for method in RETRIEVERS:
        hit_rates: list[float] = []
        precisions: list[float] = []
        recalls: list[float] = []
        for sample in samples:
            saved = retrieval_ckpt[(method, sample.question_id)]
            retrieved = saved["retrieved_chunks"]
            metrics = saved["metrics"]
            retrieved_doc_ids = saved["retrieved_doc_ids"]

            retrieved_cache[method][sample.question_id] = retrieved
            hit_rates.append(float(metrics["hit_rate"]))
            precisions.append(float(metrics["precision"]))
            recalls.append(float(metrics["recall"]))
            retrieval_per_question[sample.question_id][method] = {
                "hit": bool(metrics["hit_rate"]),
                "precision": float(metrics["precision"]),
                "recall": float(metrics["recall"]),
                "retrieved_doc_ids": retrieved_doc_ids,
            }

        dataset_ret_summary[method] = {
            "hit_rate": sum(hit_rates) / n,
            "precision": sum(precisions) / n,
            "recall": sum(recalls) / n,
        }

    log(
        f"  [Retrieval xong - {cfg['display_name']}] "
        + " | ".join(
            f"{m.upper()} Hit={dataset_ret_summary[m]['hit_rate']:.2f} "
            f"P={dataset_ret_summary[m]['precision']:.2f} "
            f"R={dataset_ret_summary[m]['recall']:.2f}"
            for m in RETRIEVERS
        )
    )

    return PreparedDataset(
        name=dataset_name,
        display_name=cfg["display_name"],
        samples=samples,
        ret_summary=dataset_ret_summary,
        retrieved_cache=retrieved_cache,
        retrieval_per_question=retrieval_per_question,
    )


def evaluate_branch_on_dataset(
    branch: ModelBranch,
    prepared: PreparedDataset,
    tl_clients: _ThreadLocalClients,
    judge_backend: str,
    judge_model_name: str,
    args: argparse.Namespace,
) -> tuple[dict[str, dict[str, float | None]], list[dict]]:
    """Chạy Generation (theo worker của nhánh) tách luồng với Judge song song cho 1 dataset."""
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
                and set(GENERATION_MODES).issubset(row.get("predictions", {}).keys())
            ):
                rag_ckpt[row["question_id"]] = row

    results_by_qid: dict[str, dict] = {}
    pending_trackers: list[_QuestionTracker] = []

    for sample in samples:
        retrieved_chunks = prepared.retrieved_for_rag[sample.question_id]
        if sample.question_id in rag_ckpt:
            record = rag_ckpt[sample.question_id]
            record["retrieval"]["all_methods"] = prepared.retrieval_per_question[sample.question_id]
            _sync_resumed_rag_chunks(record, retrieved_chunks, rag_method)
            results_by_qid[sample.question_id] = record
            continue

        formatted_chunks = [
            {
                "rank": rank,
                "doc_id": c["doc_id"],
                "score": float(c["score"]),
                "raw_score": float(c.get("raw_score", c["score"])),
                "contains_answer": bool(
                    calc_exact_match(c["text"], sample.ground_truth, sample.aliases)
                ),
                "text": c["text"],
            }
            for rank, c in enumerate(retrieved_chunks, start=1)
        ]
        pending_trackers.append(
            _QuestionTracker(
                sample=sample,
                formatted_chunks=formatted_chunks,
                has_gold_chunk=any(ch["contains_answer"] for ch in formatted_chunks),
                ret_info=prepared.retrieval_per_question[sample.question_id][rag_method],
                standard_context="\n\n".join(c["text"] for c in retrieved_chunks),
                astute_context=[c["text"] for c in retrieved_chunks],
                retrieval_source="\n\n".join(
                    f"[{c['doc_id']}] {c['text']}" for c in retrieved_chunks
                ),
                judge_gt=format_ground_truth_with_aliases(sample.ground_truth, sample.aliases),
            )
        )

    resumed_count = len(results_by_qid)
    log(
        f"[{tag}] Bắt đầu Generation (model={branch.model}, gen_workers={branch.gen_workers}, "
        f"judge_workers={args.judge_workers}) | resume={resumed_count}/{len(samples)}, "
        f"cần chạy={len(pending_trackers)}"
    )

    if pending_trackers:
        state_lock = threading.Lock()
        futures_lock = threading.Lock()
        judge_futures: list[Future] = []
        done_count = resumed_count
        pending_judge_count = 0
        t_start = time.perf_counter()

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
                        "question_id": tracker.sample.question_id,
                        "question": tracker.sample.question,
                        "top_k": args.top_k,
                        "astute_t": args.astute_t,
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
                log(
                    f"  [{tag}] {local_done}/{len(samples)} ({tracker.sample.question_id}) "
                    f"| ~{sec_per_q:.1f}s/câu | judge_queue={local_pending_judge}{err_suffix}"
                )

        def _run_judge_task(
            tracker: _QuestionTracker,
            mode_key: str,
            answer: str,
            extras: dict,
            em_score: int,
        ) -> None:
            is_no_rag = mode_key == "no_rag"
            judge_client = tl_clients.get_generation_client(
                backend=judge_backend,
                model=judge_model_name,
                judge_model=judge_model_name,
                role="judge",
            )
            judge_res, judge_failed = judge_answer_safely(
                question=tracker.sample.question,
                judge_client=judge_client,
                prediction=answer,
                ground_truth=tracker.judge_gt,
                retrieval_source="" if is_no_rag else tracker.retrieval_source,
                is_no_rag=is_no_rag,
                max_retries=args.max_retries,
                label=f"{branch.name}:{prepared.name}:{tracker.sample.question_id}:{mode_key}:judge",
            )
            if args.delay > 0:
                time.sleep(args.delay)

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
            judge_pool: ThreadPoolExecutor,
        ) -> None:
            nonlocal pending_judge_count
            is_no_rag = mode_key == "no_rag"
            gen_client = tl_clients.get_generation_client(
                backend=branch.backend,
                model=branch.model,
                judge_model=judge_model_name,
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
                raw_out = _call_with_retry(
                    _invoke,
                    max_retries=args.max_retries,
                    label=f"{branch.name}:{prepared.name}:{tracker.sample.question_id}:{mode_key}:gen",
                )
                if args.delay > 0:
                    time.sleep(args.delay)

                answer, extras = parse_generation_output(raw_out)
                em_score = calc_exact_match(
                    answer, tracker.sample.ground_truth, tracker.sample.aliases
                )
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

            # Đẩy sang hàng đợi Judge song song ngay lập tức (KHÔNG block worker Generation!)
            with state_lock:
                pending_judge_count += 1
            jfut = judge_pool.submit(_run_judge_task, tracker, mode_key, answer, extras, em_score)
            with futures_lock:
                judge_futures.append(jfut)

        # judge_pool mở ngoài, gen_pool đóng trong để bảo đảm mọi lệnh submit đều hợp lệ
        with ThreadPoolExecutor(
            max_workers=max(1, args.judge_workers),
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

    # Bảo toàn đúng thứ tự câu hỏi gốc và tính tổng hợp
    dataset_results = [results_by_qid[s.question_id] for s in samples]
    gen_totals: dict[str, dict[str, list[float]]] = {
        mode: {"em": [], "faithfulness": [], "correctness": []}
        for mode in GENERATION_MODES
    }
    for record in dataset_results:
        preds = record["predictions"]
        for mode in GENERATION_MODES:
            m_scores = preds[mode]["metrics"]
            gen_totals[mode]["em"].append(float(m_scores["em"]))
            gen_totals[mode]["correctness"].append(float(m_scores["correctness"]))
            if m_scores["faithfulness"] is not None:
                gen_totals[mode]["faithfulness"].append(float(m_scores["faithfulness"]))

    n = len(samples) or 1
    dataset_gen_summary: dict[str, dict[str, float | None]] = {}
    for mode in GENERATION_MODES:
        faith_list = gen_totals[mode]["faithfulness"]
        dataset_gen_summary[mode] = {
            "em": sum(gen_totals[mode]["em"]) / n,
            "faithfulness": (sum(faith_list) / len(faith_list)) if faith_list else None,
            "correctness": sum(gen_totals[mode]["correctness"]) / n,
        }

    log(f"[{tag}] Hoàn tất {prepared.display_name}!")
    return dataset_gen_summary, dataset_results


def run_branch_pipeline(
    branch: ModelBranch,
    prepared_datasets: list[PreparedDataset],
    tl_clients: _ThreadLocalClients,
    judge_backend: str,
    judge_model_name: str,
    args: argparse.Namespace,
) -> dict:
    """Chạy toàn bộ các dataset cho 1 nhánh model và xuất fullresult.json + basic_metrics.xlsx riêng."""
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

    for prepared in prepared_datasets:
        ds_gen, ds_results = evaluate_branch_on_dataset(
            branch=branch,
            prepared=prepared,
            tl_clients=tl_clients,
            judge_backend=judge_backend,
            judge_model_name=judge_model_name,
            args=args,
        )
        generation_summary[prepared.name] = ds_gen
        all_results.extend(ds_results)

    full_result = {
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "pipeline": "main_parallel.py",
            "branch": branch.name,
            "backend": branch.backend,
            "model": branch.model,
            "judge_backend": judge_backend,
            "judge_model": judge_model_name,
            "embedding_model": args.embedding_model,
            "retrievers": list(RETRIEVERS),
            "top_k": args.top_k,
            "datasets": datasets,
            "limit_per_dataset": args.limit,
            "rag_retriever_strategy": "overall_auto" if args.rag_retriever == "auto" else "fixed",
            "selected_overall_retriever": selected_overall_retriever,
            "rag_retriever_selection": rag_selection,
            "overall_retrieval_summary": overall_ret_summary,
            "chunk_score_scale": SCORE_SCALE_NORMALIZED,
            "gen_workers": branch.gen_workers,
            "judge_workers": args.judge_workers,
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

    elapsed_min = (time.perf_counter() - t_branch) / 60.0
    log(
        f"\n================ HOÀN TẤT NHÁNH {branch.name.upper()} ({branch.model}) "
        f"trong {elapsed_min:.2f} phút ================\n"
        f"{console_summary}\n"
        + "\n".join(f"  - {k}: {v}" for k, v in paths.items())
    )
    return {
        "branch": branch,
        "generation_summary": generation_summary,
        "paths": paths,
        "elapsed_seconds": time.perf_counter() - t_branch,
    }


def _print_branch_comparison(branch_outputs: list[dict], datasets: list[str]) -> None:
    """In bảng so sánh nhanh Overall giữa các nhánh model sau khi tất cả cùng hoàn tất."""
    if len(branch_outputs) < 2:
        return

    lines = ["\n================ SO SÁNH OVERALL GIỮA CÁC NHÁNH MODEL ================"]
    n_ds = len(datasets) or 1
    for mode in GENERATION_MODES:
        lines.append(f"\n[{GENERATION_MODE_LABELS.get(mode, mode)}]")
        for item in branch_outputs:
            branch: ModelBranch = item["branch"]
            gen_sum = item["generation_summary"]
            em = sum(float(gen_sum[ds][mode]["em"] or 0.0) for ds in datasets) / n_ds
            corr = sum(float(gen_sum[ds][mode]["correctness"] or 0.0) for ds in datasets) / n_ds
            faith_vals = [
                float(gen_sum[ds][mode]["faithfulness"])
                for ds in datasets
                if gen_sum[ds][mode]["faithfulness"] is not None
            ]
            faith_str = f"{sum(faith_vals) / len(faith_vals):.2f}" if faith_vals else "N/A"
            lines.append(
                f"  - {branch.name.upper():<7} ({branch.model:<22}) | "
                f"EM: {em:.2f} | Faithfulness: {faith_str:<4} | Correctness: {corr:.2f} | "
                f"Output: {branch.output_dir}"
            )
    log("\n".join(lines))


def build_branches(args: argparse.Namespace) -> list[ModelBranch]:
    """Tạo danh sách nhánh model cần benchmark song song."""
    selected = list(dict.fromkeys(args.branches))
    branches: list[ModelBranch] = []
    for name in selected:
        if name == "qwen":
            branches.append(
                ModelBranch(
                    name="qwen",
                    backend="qwen",
                    model=args.qwen_model,
                    output_dir=Path(args.qwen_output_dir),
                    gen_workers=max(1, args.qwen_workers),
                )
            )
        elif name == "gemini":
            branches.append(
                ModelBranch(
                    name="gemini",
                    backend="vertex",
                    model=args.gemini_model,
                    output_dir=Path(args.gemini_output_dir),
                    gen_workers=max(1, args.gemini_workers),
                )
            )
    return branches


def main() -> None:
    args = parse_args()
    datasets = [ds.strip().lower() for ds in args.datasets]
    branches = build_branches(args)

    judge_backend = args.judge_backend
    if judge_backend == "qwen":
        judge_model_name = (
            args.judge_model
            if args.judge_model != DEFAULT_JUDGE_MODEL
            else QwenAIClient.DEFAULT_MODEL
        )
    else:
        judge_model_name = args.judge_model

    log("=== KHỞI ĐỘNG PIPELINE ĐA LUỒNG (main_parallel.py) ===")
    log(f"  Datasets     : {', '.join(datasets)} (limit={args.limit}, top_k={args.top_k})")
    log(f"  Judge        : {judge_backend} / {judge_model_name} ({args.judge_workers} workers/nhánh)")
    log(f"  Embedding    : vertex / {args.embedding_model} ({args.embed_workers} workers)")
    for b in branches:
        log(
            f"  Nhánh {b.name.upper():<6} : {b.backend} / {b.model} "
            f"(gen_workers={b.gen_workers}) -> '{b.output_dir}'"
        )

    tl_clients = _ThreadLocalClients()

    # Giai đoạn 1: Chuẩn bị dùng chung Embeddings & Retrieval cho toàn bộ dataset
    t0 = time.perf_counter()
    prepared_datasets = [
        prepare_shared_dataset(
            dataset_name=ds,
            branches=branches,
            tl_clients=tl_clients,
            args=args,
        )
        for ds in datasets
    ]

    # Chốt 1 retriever duy nhất dựa trên điểm Overall cao nhất cho toàn bộ datasets
    retrieval_summary_all = {p.name: p.ret_summary for p in prepared_datasets}
    best_overall_method, overall_ret_summary = pick_best_overall_retrieval_method(
        retrieval_summary=retrieval_summary_all,
        datasets=datasets,
    )
    selected_rag_method = (
        best_overall_method if args.rag_retriever == "auto" else args.rag_retriever
    )
    for prepared in prepared_datasets:
        prepared.rag_method = selected_rag_method
        prepared.retrieved_for_rag = prepared.retrieved_cache[selected_rag_method]

    log(
        f"\n[Giai đoạn 1 xong] Chuẩn bị Retrieval cho {len(datasets)} dataset trong {time.perf_counter() - t0:.1f}s."
    )
    log(f"================ CHỐT RETRIEVER OVERALL (ÁP DỤNG CHO {len(datasets)} BỘ) ================")
    for method in RETRIEVERS:
        s = overall_ret_summary[method]
        marker = " <-- ĐƯỢC CHỌN" if method == selected_rag_method else ""
        log(
            f"  - {method.upper():<6} Overall | "
            f"Hit={s['hit_rate']:.4f} | Precision={s['precision']:.4f} | Recall={s['recall']:.4f}"
            f"{marker}"
        )

    # Giai đoạn 2: Chạy song song tất cả nhánh model độc lập (nhánh nhanh không phải đợi nhánh chậm)
    log("\n[Giai đoạn 2] Đang chạy song song các nhánh model...")
    branch_outputs: list[dict] = []
    if len(branches) == 1:
        branch_outputs.append(
            run_branch_pipeline(
                branch=branches[0],
                prepared_datasets=prepared_datasets,
                tl_clients=tl_clients,
                judge_backend=judge_backend,
                judge_model_name=judge_model_name,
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
                    judge_backend,
                    judge_model_name,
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


if __name__ == "__main__":
    main()

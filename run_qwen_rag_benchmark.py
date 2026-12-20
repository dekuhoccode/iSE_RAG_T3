from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from ai_client import (
    BatchItemResult,
    BatchRequestItem,
    GeminiBatchClient,
    QwenAIClient,
    RateLimitConfig,
    SUCCESS_JOB_STATES,
    VertexAIClient,
    VertexRateLimiter,
    parse_batch_output_jsonl,
    write_batch_input_jsonl,
)
from eval.analyze_results import run_offline_analysis
from eval.loader import (
    BENCHMARK_SUITES,
    get_dataset_config,
    load_test_samples,
)
from eval.metrics import (
    calc_chunk_contains_answer,
    calc_exact_match,
    extract_answer,
)
from eval.reporter import (
    GENERATION_MODE_LABELS,
    RETRIEVER_LABELS,
    export_evaluation_outputs,
)
from generation.generation_client import (
    ASTUTE_P_ANS,
    ASTUTE_P_CON,
    ASTUTE_P_GEN,
    LLM_JUDGE_PROMPT,
    NAIVE_RAG_PROMPT,
    NO_RAG_PROMPT,
    _format_astute_context,
    _is_unknown_internal_passage,
    parse_llm_judge_output,
)
from retrieval.retrieval_client import SCORE_SCALE_NORMALIZED
from schema import EvalSample, format_chunk_text_with_title

# =============================================================================
# Cấu hình mặc định của thí nghiệm Benchmark Qwen (tái sử dụng Retrieval cũ)
# =============================================================================

DEFAULT_SUITE = "wiki18"
DEFAULT_DATASETS: list[str] = ["nq", "triviaqa", "bioasq_short", "popqa"]
DEFAULT_MODES: tuple[str, ...] = ("no_rag", "standard_rag", "astute_rag")
ALL_SUPPORTED_MODES: tuple[str, ...] = ("no_rag", "standard_rag", "astute_rag")
RETRIEVERS: tuple[str, ...] = ("bm25", "dense", "hybrid")

DEFAULT_MODEL = "qwen3-14b"
DEFAULT_TEMPERATURE = 0.0
DEFAULT_CONCURRENCY = 12
DEFAULT_TIMEOUT = 240.0
DEFAULT_MAX_TOKENS_DEFAULT = 1024
DEFAULT_MAX_TOKENS_ASTUTE_ANS = 2048
DEFAULT_ASTUTE_T = 1
DEFAULT_TOP_K = 5

DEFAULT_RETRIEVAL_DIR = "output 20 12 2026/shared_retrieval_400q"
DEFAULT_RETRIEVER = "dense"
DEFAULT_JUDGE_MODEL = "gemini-3.8-flash"
DEFAULT_OUTPUT_ROOT = "outputs_benchmark"

# Dữ liệu tham chiếu Gemini 400 câu (chỉ đọc, không sửa đổi) để tự động lập bảng so sánh
DEFAULT_GEMINI_REF_OLD = "output 19 12 2026/gemini/fullresult.json"
DEFAULT_GEMINI_REF_BIOASQ_SHORT = "output 20 12 2026/runs/gemini_bioasq_short_dense_100q/fullresult.json"

DATASET_DISPLAY_NAMES: dict[str, str] = {
    "nq": "NQ",
    "triviaqa": "TriviaQA",
    "bioasq": "BioASQ",
    "bioasq_short": "BioASQ-Short",
    "popqa": "PopQA",
}

_ABSTENTION_PATTERNS = re.compile(
    r"(?:\bi\s+(?:don['\u2019]t|do\s+not)\s+know\b|"
    r"\bdo\s+not\s+know\b|"
    r"\bnot\s+(?:enough|sufficient)\s+information\b|"
    r"\bcontext\s+does\s+not\s+(?:contain|provide|mention|specify|state)\b|"
    r"\bcannot\s+(?:be\s+)?(?:determined|answered)\s+from\s+the\s+(?:provided\s+)?context\b|"
    r"\bno\s+information\s+(?:is\s+)?(?:provided|available)\b)",
    flags=re.IGNORECASE,
)

_STEP1_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*1\b", flags=re.IGNORECASE)
_STEP2_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*2\b", flags=re.IGNORECASE)
_STEP3_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*3\b", flags=re.IGNORECASE)
_ANSWER_TAG_RE = re.compile(r"<ANSWER>(.*?)</ANSWER>", flags=re.DOTALL | re.IGNORECASE)
_THINK_TAG_RE = re.compile(r"<think>.*?</think>", flags=re.DOTALL | re.IGNORECASE)
_ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


# =============================================================================
# Tiện ích Logging, JSONL, & Định dạng
# =============================================================================


class RunLogger:
    """Ghi log đồng thời ra console và file traces/run_events.log (an toàn đa luồng)."""

    def __init__(self, log_path: Path | None = None) -> None:
        self._lock = threading.Lock()
        self._log_path = log_path
        if self._log_path is not None:
            self._log_path.parent.mkdir(parents=True, exist_ok=True)

    def bind_file(self, log_path: Path) -> None:
        with self._lock:
            self._log_path = log_path
            self._log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, message: str) -> None:
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {message}"
        with self._lock:
            print(line, flush=True)
            if self._log_path is not None:
                with self._log_path.open("a", encoding="utf-8") as f:
                    f.write(line + "\n")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sanitize_folder_token(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip())
    return cleaned.strip("-") or "model"


def _sanitize_excel_str(val: Any, max_chars: int = 32000) -> str:
    if val is None:
        return ""
    s = _ILLEGAL_XML_RE.sub("", str(val))
    if len(s) > max_chars:
        s = s[: max_chars - 16].rstrip() + "\n... [truncated]"
    return s


def _dataset_label(ds: str) -> str:
    return DATASET_DISPLAY_NAMES.get(ds.lower(), ds.upper())


def _format_ground_truth_with_aliases(ground_truth: str, aliases: list[str]) -> str:
    extra = [
        a.strip()
        for a in (aliases or [])
        if a and a.strip().lower() != (ground_truth or "").strip().lower()
    ]
    unique_extra = list(dict.fromkeys(extra))
    if not unique_extra:
        return ground_truth
    return f"{ground_truth} (accepted aliases: {', '.join(unique_extra[:15])})"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict):
                rows.append(obj)
        except json.JSONDecodeError:
            continue
    return rows


def append_jsonl(path: Path, record: dict[str, Any], lock: threading.Lock) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False)
    with lock:
        with path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    tmp_path.replace(path)


def _mean_or_none(values: list[float | None]) -> float | None:
    clean = [float(v) for v in values if v is not None]
    return (sum(clean) / len(clean)) if clean else None


def _fmt_num(val: float | None, digits: int = 3) -> str:
    if val is None:
        return "N/A"
    return f"{val:.{digits}f}"


def _fmt_pct(num: int, den: int) -> str:
    if den <= 0:
        return "0.0%"
    return f"{(num / den) * 100:.1f}%"


# =============================================================================
# Kiểm chứng Prompt cố định (khớp 100% với bản Gemini trong generation_client.py)
# =============================================================================


def verify_and_snapshot_prompts(temperature: float) -> dict[str, Any]:
    """Kiểm chứng tính nhất quán prompt & yêu cầu IDK của Standard RAG, trả về snapshot audit."""
    naive_lower = NAIVE_RAG_PROMPT.lower()
    if "i don't know" not in naive_lower and "do not know" not in naive_lower:
        raise ValueError(
            "NAIVE_RAG_PROMPT không có yêu cầu trả lời 'I don't know' khi thiếu thông tin!"
        )
    if "use only the following context" not in naive_lower:
        raise ValueError("NAIVE_RAG_PROMPT thiếu chỉ thị grounding chỉ dùng ngữ cảnh truy xuất!")

    astute_lower = ASTUTE_P_ANS.lower()
    for required_phrase in ("step 1", "step 2", "step 3", "<answer>", "i don't know"):
        if required_phrase not in astute_lower:
            raise ValueError(f"ASTUTE_P_ANS thiếu thành phần bắt buộc: '{required_phrase}'")

    prompts = {
        "no_rag": NO_RAG_PROMPT,
        "standard_rag": NAIVE_RAG_PROMPT,
        "astute_p_gen": ASTUTE_P_GEN,
        "astute_p_con": ASTUTE_P_CON,
        "astute_p_ans": ASTUTE_P_ANS,
        "llm_judge": LLM_JUDGE_PROMPT,
    }
    return {
        "source_of_truth": "generation/generation_client.py",
        "temperature_enforced": float(temperature),
        "standard_rag_requires_idk": True,
        "astute_requires_step123_and_idk": True,
        "sha256": {k: _sha256_text(v) for k, v in prompts.items()},
        "templates": prompts,
    }


# =============================================================================
# Tái sử dụng kết quả Retrieval từ các thí nghiệm trước (0 API call retrieval)
# =============================================================================


@dataclass
class QuestionBundle:
    """Ngữ cảnh truy xuất chuẩn hóa (title-aware) đã tái sử dụng cho 1 câu hỏi."""

    dataset: str
    sample: EvalSample
    question_type: str
    retriever_name: str
    top_k: int
    formatted_chunks: list[dict[str, Any]]
    has_gold_chunk: bool
    ret_metrics: dict[str, Any]
    all_methods_metrics: dict[str, dict[str, Any]]
    standard_context: str
    astute_context: list[str]
    retrieval_source: str
    judge_gt: str


def _load_question_types(eval_path: str) -> dict[str, str]:
    """Đọc trường QuestionType (nếu có, vd: factoid/yesno ở bioasq_short) từ file JSON đề."""
    path = Path(eval_path)
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    data = raw.get("Data") if isinstance(raw, dict) else None
    if not isinstance(data, list):
        return {}
    out: dict[str, str] = {}
    for item in data:
        if isinstance(item, dict) and item.get("QuestionId") and item.get("QuestionType"):
            out[str(item["QuestionId"])] = str(item["QuestionType"]).strip().lower()
    return out


def _compute_retrieval_summary_from_bundles(
    datasets: list[str],
    bundles: list[QuestionBundle],
) -> tuple[dict[str, dict[str, dict[str, Any]]], dict[str, dict[str, float]], dict[str, int]]:
    """Tính lại bảng tổng hợp Retrieval BM25/Dense/Hybrid trực tiếp từ tập câu hỏi đang chạy."""
    by_ds: dict[str, list[QuestionBundle]] = {ds: [] for ds in datasets}
    for b in bundles:
        by_ds[b.dataset].append(b)

    ret_summary: dict[str, dict[str, dict[str, Any]]] = {}
    labeled_counts: dict[str, int] = {}

    for ds in datasets:
        ds_bundles = by_ds[ds]
        labeled_bs = [b for b in ds_bundles if b.sample.relevant_doc_ids]
        labeled_counts[ds] = len(labeled_bs)
        ret_summary[ds] = {}
        for m in RETRIEVERS:
            all_hits = [float(b.all_methods_metrics[m]["hit"]) for b in ds_bundles if m in b.all_methods_metrics]
            all_p = [float(b.all_methods_metrics[m]["precision"]) for b in ds_bundles if m in b.all_methods_metrics]
            all_r = [float(b.all_methods_metrics[m]["recall"]) for b in ds_bundles if m in b.all_methods_metrics]

            lbl_hits = [float(b.all_methods_metrics[m]["hit"]) for b in labeled_bs if m in b.all_methods_metrics]
            lbl_p = [float(b.all_methods_metrics[m]["precision"]) for b in labeled_bs if m in b.all_methods_metrics]
            lbl_r = [float(b.all_methods_metrics[m]["recall"]) for b in labeled_bs if m in b.all_methods_metrics]

            ret_summary[ds][m] = {
                "hit_rate": (sum(all_hits) / len(all_hits)) if all_hits else 0.0,
                "precision": (sum(all_p) / len(all_p)) if all_p else 0.0,
                "recall": (sum(all_r) / len(all_r)) if all_r else 0.0,
                "hit_rate_labeled": (sum(lbl_hits) / len(lbl_hits)) if lbl_hits else 0.0,
                "precision_labeled": (sum(lbl_p) / len(lbl_p)) if lbl_p else 0.0,
                "recall_labeled": (sum(lbl_r) / len(lbl_r)) if lbl_r else 0.0,
                "labeled_count": len(labeled_bs),
            }

    overall: dict[str, dict[str, float]] = {}
    n_ds = len(datasets) or 1
    for m in RETRIEVERS:
        overall[m] = {
            metric: sum(float(ret_summary[ds][m].get(metric, 0.0)) for ds in datasets) / n_ds
            for metric in (
                "hit_rate",
                "precision",
                "recall",
                "hit_rate_labeled",
                "precision_labeled",
                "recall_labeled",
            )
        }
    return ret_summary, overall, labeled_counts


def load_reused_retrieval_bundles(
    suite: str,
    datasets: list[str],
    retrieval_dir: Path,
    retriever_name: str,
    top_k: int,
    limit: int | None,
    logger: RunLogger,
) -> tuple[list[QuestionBundle], dict[str, Any]]:
    """Nạp toàn bộ ngữ cảnh truy xuất đã lưu ở thí nghiệm trước (KHÔNG chạy lại Retrieval)."""
    ckpt_root = retrieval_dir / "checkpoints"
    if not ckpt_root.is_dir():
        raise FileNotFoundError(
            f"Không tìm thấy thư mục checkpoint retrieval tại '{ckpt_root}'. "
            f"Hãy truyền đúng --retrieval-dir (mặc định: '{DEFAULT_RETRIEVAL_DIR}')."
        )

    summary_path = retrieval_dir / "shared_retrieval_summary.json"
    saved_summary = (
        json.loads(summary_path.read_text(encoding="utf-8"))
        if summary_path.is_file()
        else {}
    )

    bundles: list[QuestionBundle] = []
    for ds in datasets:
        cfg = get_dataset_config(ds, suite=suite)
        samples = load_test_samples(cfg["eval_path"], max_samples=limit)
        qtypes = _load_question_types(cfg["eval_path"])

        ckpt_file = ckpt_root / ds / "checkpoint_retrieval.jsonl"
        if not ckpt_file.is_file():
            raise FileNotFoundError(
                f"Thiếu file retrieval checkpoint cho dataset '{ds}': '{ckpt_file}'."
            )

        by_qid_method: dict[tuple[str, str], dict[str, Any]] = {}
        for row in load_jsonl(ckpt_file):
            m = str(row.get("method") or "").strip().lower()
            qid = str(row.get("question_id") or "")
            if m and qid and int(row.get("top_k", top_k)) == top_k:
                by_qid_method[(qid, m)] = row

        missing: list[str] = []
        for sample in samples:
            qid = sample.question_id
            chosen_row = by_qid_method.get((qid, retriever_name))
            if chosen_row is None:
                missing.append(qid)
                continue

            raw_chunks = chosen_row.get("retrieved_chunks") or []
            formatted_chunks: list[dict[str, Any]] = []
            titled_passages: list[str] = []
            judge_sources: list[str] = []

            for rank, c in enumerate(raw_chunks, start=1):
                c_title = str(c.get("title") or "")
                c_text = str(c.get("text") or "")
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
                        "chunk_id": str(c.get("chunk_id") or ""),
                        "doc_id": str(c.get("doc_id") or ""),
                        "title": c_title,
                        "score": float(c.get("score", 0.0)),
                        "raw_score": float(c.get("raw_score", c.get("score", 0.0))),
                        "contains_answer": contains_ans,
                        "text": c_text,
                    }
                )

            all_methods_metrics: dict[str, dict[str, Any]] = {}
            for m in RETRIEVERS:
                m_row = by_qid_method.get((qid, m))
                if m_row is None:
                    continue
                mm = m_row.get("metrics") or {}
                all_methods_metrics[m] = {
                    "hit": bool(mm.get("hit_rate", 0)),
                    "precision": float(mm.get("precision", 0.0)),
                    "recall": float(mm.get("recall", 0.0)),
                    "retrieved_doc_ids": list(m_row.get("retrieved_doc_ids") or []),
                }

            bundles.append(
                QuestionBundle(
                    dataset=ds,
                    sample=sample,
                    question_type=qtypes.get(qid, ""),
                    retriever_name=retriever_name,
                    top_k=top_k,
                    formatted_chunks=formatted_chunks,
                    has_gold_chunk=any(ch["contains_answer"] for ch in formatted_chunks),
                    ret_metrics=all_methods_metrics[retriever_name],
                    all_methods_metrics=all_methods_metrics,
                    standard_context="\n\n".join(titled_passages),
                    astute_context=titled_passages,
                    retrieval_source="\n\n".join(judge_sources),
                    judge_gt=_format_ground_truth_with_aliases(sample.ground_truth, sample.aliases),
                )
            )

        if missing:
            raise RuntimeError(
                f"Thiếu {len(missing)}/{len(samples)} câu hỏi trong retrieval checkpoint '{ckpt_file}' "
                f"(method='{retriever_name}', top_k={top_k}). Ví dụ: {missing[:5]}"
            )
        logger.log(
            f"  [Retrieval Reuse] {ds:<13} | Đã nạp {len(samples):>3} câu từ '{ckpt_file}' (method={retriever_name}, top_k={top_k})"
        )

    ret_summary, overall_summary, labeled_counts = _compute_retrieval_summary_from_bundles(
        datasets=datasets,
        bundles=bundles,
    )
    reused_meta = {
        "source_retrieval_dir": str(retrieval_dir),
        "source_summary_timestamp": saved_summary.get("timestamp", ""),
        "suite": suite,
        "datasets": datasets,
        "top_k": top_k,
        "selected_retriever": retriever_name,
        "total_questions": len(bundles),
        "labeled_counts": labeled_counts,
        "overall_retrieval_summary": overall_summary,
        "retrieval_summary": ret_summary,
    }
    return bundles, reused_meta


# =============================================================================
# Tải kết quả tham chiếu Gemini 400q (để kiểm chứng Parity & So sánh)
# =============================================================================


def load_gemini_400q_reference(
    datasets: list[str],
    ref_old_path: Path,
    ref_bioasq_short_path: Path,
) -> dict[tuple[str, str], dict[str, Any]]:
    """Đọc kết quả Gemini 400q (19/12 cho NQ/TriviaQA/PopQA + 20/12 Dense cho BioASQ-Short)."""
    ref_map: dict[tuple[str, str], dict[str, Any]] = {}
    ds_set = set(datasets)

    if ref_old_path.is_file():
        raw = json.loads(ref_old_path.read_text(encoding="utf-8"))
        for r in raw.get("results") or []:
            ds = str(r.get("dataset") or "").lower()
            qid = str(r.get("question_id") or "")
            if ds in ds_set and ds != "bioasq_short" and qid:
                ref_map[(ds, qid)] = r

    if ref_bioasq_short_path.is_file() and "bioasq_short" in ds_set:
        raw = json.loads(ref_bioasq_short_path.read_text(encoding="utf-8"))
        for r in raw.get("results") or []:
            ds = str(r.get("dataset") or "").lower()
            qid = str(r.get("question_id") or "")
            if ds == "bioasq_short" and qid:
                ref_map[(ds, qid)] = r

    return ref_map


def check_retrieval_parity_with_gemini(
    bundles: list[QuestionBundle],
    gemini_ref: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, Any]:
    """Kiểm chứng danh sách top-K chunk_id dùng cho Qwen có khớp 100% với Gemini hay không."""
    if not gemini_ref:
        return {"checked": 0, "matched": 0, "mismatched": 0, "status": "no_reference_found"}

    checked = 0
    matched = 0
    mismatched_examples: list[str] = []
    for b in bundles:
        ref = gemini_ref.get((b.dataset, b.sample.question_id))
        if ref is None:
            continue
        checked += 1
        ref_ids = [str(c.get("chunk_id") or "") for c in (ref.get("retrieval", {}).get("chunks") or [])]
        cur_ids = [str(c.get("chunk_id") or "") for c in b.formatted_chunks]
        if ref_ids == cur_ids:
            matched += 1
        elif len(mismatched_examples) < 5:
            mismatched_examples.append(f"{b.dataset}:{b.sample.question_id}")

    return {
        "checked": checked,
        "matched": matched,
        "mismatched": checked - matched,
        "mismatched_examples": mismatched_examples,
        "status": "exact_match" if checked > 0 and checked == matched else "partial_or_mismatch",
    }


# =============================================================================
# Preflight kiểm tra Qwen Server & Model ID
# =============================================================================


def preflight_qwen_server(
    base_url: str | None,
    api_key: str | None,
    requested_model: str,
    temperature: float,
    timeout: float,
    logger: RunLogger,
    extra_body: dict[str, Any] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Kiểm tra kết nối Qwen server, đối chiếu model ID thực tế và chạy 1 sanity ping ngắn."""
    client = QwenAIClient(
        api_key=api_key,
        base_url=base_url,
        default_model=requested_model,
        timeout=min(timeout, 60.0),
        extra_body=extra_body,
    )
    try:
        logger.log(f"[Preflight] Kiểm tra Qwen server: {client.base_url}")
        available_models: list[str] = []
        resolved_model = requested_model
        models_endpoint_ok = True
        try:
            resolved_model, available_models = client.resolve_server_model(requested_model)
            logger.log(
                f"[Preflight] /models OK | Danh sách trên server: {available_models} | Chọn model: '{resolved_model}'"
            )
            if available_models and resolved_model not in available_models:
                raise RuntimeError(
                    f"Model '{requested_model}' không có trong danh sách model trên server: {available_models}. "
                    f"Hãy truyền --model <tên_model_chính_xác>."
                )
        except Exception as exc:
            err_text = str(exc)
            # Nếu lỗi ngrok offline / kết nối từ chối / DNS -> dừng ngay với chẩn đoán rõ ràng
            if any(
                sig in err_text.lower()
                for sig in ("connecterror", "timeout", "name or service", "getaddrinfo", "404 not found")
            ):
                # Thử đọc chi tiết body nếu 404 (vd ERR_NGROK_3200)
                detail = ""
                try:
                    r = client.client.get("/models")
                    if "ERR_NGROK" in r.text or "offline" in r.text.lower():
                        m = re.search(r"<noscript>(.*?)</noscript>", r.text, flags=re.DOTALL | re.IGNORECASE)
                        detail = f" | Server response: {m.group(1).strip() if m else r.text[:200]}"
                except Exception:
                    pass
                if detail or "connect" in err_text.lower() or "timeout" in err_text.lower():
                    raise ConnectionError(
                        f"Không thể kết nối Qwen server tại '{client.base_url}' ({exc}){detail}. "
                        f"Hãy kiểm tra server đang bật và cập nhật QWEN_BASE_URL trong .env hoặc truyền --qwen-base-url."
                    ) from exc
            models_endpoint_ok = False
            logger.log(
                f"[Preflight] Cảnh báo: không truy vấn được /models ({exc}); sẽ thử trực tiếp /chat/completions với '{resolved_model}'."
            )

        # Sanity ping 1 câu siêu ngắn để xác nhận /chat/completions hoạt động với temperature=0
        ping_prompt = "Reply with only <ANSWER>ready</ANSWER>."
        try:
            ping_meta = client.generate_with_meta(
                prompt=ping_prompt,
                model=resolved_model,
                temperature=temperature,
                max_output_tokens=64,
            )
        except Exception as exc:
            raise ConnectionError(
                f"Sanity ping /chat/completions thất bại với model '{resolved_model}' tại '{client.base_url}': {exc}"
            ) from exc

        has_reasoning = bool(ping_meta.get("reasoning_content"))
        has_think_tag = bool(_THINK_TAG_RE.search(ping_meta.get("text") or ""))
        logger.log(
            f"[Preflight] /chat/completions OK | model_returned='{ping_meta['model_returned']}' | "
            f"latency={ping_meta['latency_sec']:.2f}s | finish_reason='{ping_meta['finish_reason']}' | "
            f"reasoning_content={has_reasoning} | <think>_in_text={has_think_tag} | "
            f"reply={ping_meta['text'][:80]!r}"
        )
        info = {
            "base_url": client.base_url,
            "models_endpoint_ok": models_endpoint_ok,
            "available_models": available_models,
            "requested_model": requested_model,
            "resolved_model": resolved_model,
            "model_returned": ping_meta.get("model_returned", resolved_model),
            "ping_latency_sec": ping_meta.get("latency_sec"),
            "ping_finish_reason": ping_meta.get("finish_reason", ""),
            "ping_has_reasoning_content": has_reasoning,
            "ping_has_think_tag": has_think_tag,
            "ping_usage": ping_meta.get("usage", {}),
        }
        return resolved_model, info
    finally:
        client.close()


# =============================================================================
# Stage 2: Chạy Generation đa luồng (10–16 đồng thời) + Lưu dấu vết đầy đủ
# =============================================================================


def _call_with_retry(
    fn,
    max_retries: int,
    label: str,
    stop_event: threading.Event,
    logger: RunLogger,
) -> tuple[dict[str, Any], int]:
    """Gọi Qwen có exponential backoff retry; trả về (meta_dict, số_lần_thử)."""
    last_exc: Exception | None = None
    total_attempts = max(1, max_retries + 1)
    for attempt in range(1, total_attempts + 1):
        if stop_event.is_set():
            raise InterruptedError("Đã nhận tín hiệu dừng.")
        try:
            return fn(), attempt
        except Exception as exc:
            last_exc = exc
            if attempt >= total_attempts:
                break
            wait_s = min(30.0, 1.5 * (2 ** (attempt - 1)) + random.uniform(0.2, 0.8))
            logger.log(
                f"  [Retry {attempt}/{max_retries}] {label} -> {type(exc).__name__}: {str(exc)[:160]} (chờ {wait_s:.1f}s)"
            )
            if stop_event.wait(timeout=wait_s):
                raise InterruptedError("Đã nhận tín hiệu dừng.")
    assert last_exc is not None
    raise last_exc


def run_qwen_generation(
    bundles: list[QuestionBundle],
    modes: tuple[str, ...],
    model_name: str,
    base_url: str | None,
    api_key: str | None,
    temperature: float,
    max_tokens_default: int,
    max_tokens_astute_ans: int,
    astute_t: int,
    concurrency: int,
    timeout: float,
    max_retries: int,
    extra_body: dict[str, Any] | None,
    run_dir: Path,
    stop_event: threading.Event,
    logger: RunLogger,
    client_factory=None,
) -> tuple[list[dict[str, Any]], bool]:
    """Chạy song song toàn bộ 3 chế độ (No RAG, Standard RAG, ASTUTE RAG) với temp=0, lưu đầy đủ traces & checkpoints."""
    traces_dir = run_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    calls_trace_path = traces_dir / "generation_calls.jsonl"
    ckpt_path = traces_dir / "generation_checkpoint.jsonl"
    unjudged_path = traces_dir / "unjudged_results.jsonl"

    # Nạp checkpoint đã hoàn thành (nếu resume)
    existing_map: dict[tuple[str, str], dict[str, Any]] = {}
    for row in load_jsonl(ckpt_path):
        ds = row.get("dataset")
        qid = row.get("question_id")
        preds = row.get("predictions") or {}
        if (
            ds
            and qid
            and set(modes).issubset(preds.keys())
            and all(preds[m].get("ok", True) for m in modes)
        ):
            existing_map[(str(ds), str(qid))] = row

    pending = [b for b in bundles if (b.dataset, b.sample.question_id) not in existing_map]
    logger.log(
        f"\n==================== [STAGE 2: QWEN GENERATION] ====================\n"
        f"  Model: {model_name} | Modes: {', '.join(modes)} | temp={temperature}\n"
        f"  Concurrency: {concurrency} luồng đồng thời | max_tokens: default={max_tokens_default}, astute_ans={max_tokens_astute_ans}\n"
        f"  Tiến độ resume: {len(existing_map)}/{len(bundles)} câu | Cần chạy mới: {len(pending)} câu"
    )

    trace_lock = threading.Lock()
    ckpt_lock = threading.Lock()
    state_lock = threading.Lock()
    clients_lock = threading.Lock()
    created_clients: list[Any] = []
    tl = threading.local()

    def _get_thread_client():
        c = getattr(tl, "client", None)
        if c is None:
            if client_factory is not None:
                c = client_factory()
            else:
                c = QwenAIClient(
                    api_key=api_key,
                    base_url=base_url,
                    default_model=model_name,
                    timeout=timeout,
                    max_connections=max(16, concurrency + 4),
                    extra_body=extra_body,
                )
            tl.client = c
            with clients_lock:
                created_clients.append(c)
        return c

    done_cnt = len(existing_map)
    newly_done_cnt = 0
    failed_questions = 0
    interrupted = False
    t_start = time.perf_counter()

    def _invoke_and_trace(
        client: Any,
        dataset: str,
        qid: str,
        mode: str,
        step: str,
        prompt: str,
        max_tokens: int,
    ) -> dict[str, Any]:
        label = f"{dataset}:{qid}:{mode}:{step}"
        started_at = datetime.now(timezone.utc).isoformat()
        try:
            meta, attempts = _call_with_retry(
                fn=lambda: client.generate_with_meta(
                    prompt=prompt,
                    model=model_name,
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                ),
                max_retries=max_retries,
                label=label,
                stop_event=stop_event,
                logger=logger,
            )
            raw_text = str(meta.get("text") or "")
            trace_row = {
                "timestamp": started_at,
                "dataset": dataset,
                "question_id": qid,
                "mode": mode,
                "step": step,
                "model": model_name,
                "model_returned": meta.get("model_returned", model_name),
                "temperature": temperature,
                "max_output_tokens": max_tokens,
                "attempts": attempts,
                "ok": True,
                "error": "",
                "finish_reason": meta.get("finish_reason", ""),
                "latency_sec": meta.get("latency_sec", 0.0),
                "usage": meta.get("usage", {}),
                "prompt": prompt,
                "raw_output": raw_text,
                "reasoning_content": meta.get("reasoning_content", ""),
                "extracted_answer": extract_answer(raw_text) if step in ("final", "p_ans") else "",
            }
            append_jsonl(calls_trace_path, trace_row, trace_lock)
            return trace_row
        except InterruptedError:
            raise
        except Exception as exc:
            err_row = {
                "timestamp": started_at,
                "dataset": dataset,
                "question_id": qid,
                "mode": mode,
                "step": step,
                "model": model_name,
                "model_returned": "",
                "temperature": temperature,
                "max_output_tokens": max_tokens,
                "attempts": max_retries + 1,
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
                "finish_reason": "",
                "latency_sec": 0.0,
                "usage": {},
                "prompt": prompt,
                "raw_output": "",
                "reasoning_content": "",
                "extracted_answer": "",
            }
            append_jsonl(calls_trace_path, err_row, trace_lock)
            return err_row

    def _sum_usage(*usages: dict[str, Any]) -> dict[str, int | None]:
        out: dict[str, int | None] = {}
        for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
            vals = [int(u[k]) for u in usages if isinstance(u, dict) and u.get(k) is not None]
            out[k] = sum(vals) if vals else None
        return out

    def _process_question(bundle: QuestionBundle) -> None:
        nonlocal done_cnt, newly_done_cnt, failed_questions, interrupted
        if stop_event.is_set():
            interrupted = True
            return

        client = _get_thread_client()
        ds = bundle.dataset
        sample = bundle.sample
        qid = sample.question_id
        q = sample.question

        preds_block: dict[str, dict[str, Any]] = {}
        any_failed = False

        try:
            # --- 1. No RAG ---
            if "no_rag" in modes:
                prompt_no = NO_RAG_PROMPT.format(question=q)
                tr = _invoke_and_trace(
                    client, ds, qid, "no_rag", "final", prompt_no, max_tokens_default
                )
                ok = bool(tr["ok"])
                if not ok:
                    any_failed = True
                ans = tr["extracted_answer"] if ok else ""
                preds_block["no_rag"] = {
                    "answer": ans,
                    "ok": ok,
                    "error": tr["error"],
                    "metrics": {
                        "em": float(calc_exact_match(ans, sample.ground_truth, sample.aliases) if ok else 0),
                        "faithfulness": None,
                        "correctness": None,
                    },
                    "judge_reasons": "Pending judge",
                    "raw_output": tr["raw_output"],
                    "reasoning_content": tr["reasoning_content"],
                    "finish_reason": tr["finish_reason"],
                    "usage": tr["usage"],
                    "latency_sec": tr["latency_sec"],
                }

            # --- 2. Standard RAG ---
            if "standard_rag" in modes:
                prompt_std = NAIVE_RAG_PROMPT.format(context=bundle.standard_context, question=q)
                tr = _invoke_and_trace(
                    client, ds, qid, "standard_rag", "final", prompt_std, max_tokens_default
                )
                ok = bool(tr["ok"])
                if not ok:
                    any_failed = True
                ans = tr["extracted_answer"] if ok else ""
                preds_block["standard_rag"] = {
                    "answer": ans,
                    "ok": ok,
                    "error": tr["error"],
                    "metrics": {
                        "em": float(calc_exact_match(ans, sample.ground_truth, sample.aliases) if ok else 0),
                        "faithfulness": None,
                        "correctness": None,
                    },
                    "judge_reasons": "Pending judge",
                    "raw_output": tr["raw_output"],
                    "reasoning_content": tr["reasoning_content"],
                    "finish_reason": tr["finish_reason"],
                    "usage": tr["usage"],
                    "latency_sec": tr["latency_sec"],
                }

            # --- 3. ASTUTE RAG (P_GEN -> [P_CON] -> P_ANS) ---
            if "astute_rag" in modes:
                prompt_gen = ASTUTE_P_GEN.format(question=q)
                tr_gen = _invoke_and_trace(
                    client, ds, qid, "astute_rag", "p_gen", prompt_gen, max_tokens_default
                )
                if not tr_gen["ok"]:
                    any_failed = True
                    preds_block["astute_rag"] = {
                        "answer": "",
                        "ok": False,
                        "error": f"p_gen failed: {tr_gen['error']}",
                        "metrics": {"em": 0.0, "faithfulness": None, "correctness": None},
                        "judge_reasons": "Generation failed",
                        "raw_output": "",
                        "internal_passage": "",
                        "internal_passage_raw": "",
                        "p_gen_finish_reason": tr_gen["finish_reason"],
                        "finish_reason": "",
                        "usage": tr_gen["usage"],
                        "latency_sec": tr_gen["latency_sec"],
                    }
                else:
                    gen_text = tr_gen["raw_output"].strip()
                    internal_passages = (
                        [] if _is_unknown_internal_passage(gen_text) else [gen_text]
                    )
                    d_0 = list(bundle.astute_context) + internal_passages
                    s_0 = [1] * len(bundle.astute_context) + [0] * len(internal_passages)
                    context_init = _format_astute_context(d_0, s_0)

                    con_traces: list[dict[str, Any]] = []
                    last_context = context_init
                    con_failed = False
                    if astute_t > 1:
                        for step_i in range(1, astute_t):
                            prompt_con = ASTUTE_P_CON.format(
                                context_init=context_init,
                                last_context=last_context,
                                question=q,
                            )
                            tr_con = _invoke_and_trace(
                                client,
                                ds,
                                qid,
                                "astute_rag",
                                f"p_con_{step_i}",
                                prompt_con,
                                max_tokens_default,
                            )
                            con_traces.append(tr_con)
                            if not tr_con["ok"]:
                                con_failed = True
                                any_failed = True
                                break
                            last_context = tr_con["raw_output"].strip() or context_init

                    if con_failed:
                        preds_block["astute_rag"] = {
                            "answer": "",
                            "ok": False,
                            "error": f"p_con failed: {con_traces[-1]['error']}",
                            "metrics": {"em": 0.0, "faithfulness": None, "correctness": None},
                            "judge_reasons": "Generation failed",
                            "raw_output": "",
                            "internal_passage": internal_passages[0] if internal_passages else "I don't know",
                            "internal_passage_raw": gen_text,
                            "p_gen_finish_reason": tr_gen["finish_reason"],
                            "finish_reason": "",
                            "usage": _sum_usage(tr_gen["usage"], *(t["usage"] for t in con_traces)),
                            "latency_sec": round(
                                tr_gen["latency_sec"] + sum(t["latency_sec"] for t in con_traces), 4
                            ),
                        }
                    else:
                        consolidated_line = (
                            f"Consolidated Context: {last_context}\n" if astute_t > 1 else ""
                        )
                        prompt_ans = ASTUTE_P_ANS.format(
                            context_init=context_init,
                            consolidated_context_line=consolidated_line,
                            question=q,
                        )
                        tr_ans = _invoke_and_trace(
                            client,
                            ds,
                            qid,
                            "astute_rag",
                            "p_ans",
                            prompt_ans,
                            max_tokens_astute_ans,
                        )
                        ok_ans = bool(tr_ans["ok"])
                        if not ok_ans:
                            any_failed = True
                        ans = tr_ans["extracted_answer"] if ok_ans else ""
                        ast_entry: dict[str, Any] = {
                            "answer": ans,
                            "ok": ok_ans,
                            "error": tr_ans["error"],
                            "metrics": {
                                "em": float(
                                    calc_exact_match(ans, sample.ground_truth, sample.aliases)
                                    if ok_ans
                                    else 0
                                ),
                                "faithfulness": None,
                                "correctness": None,
                            },
                            "judge_reasons": "Pending judge",
                            "raw_output": tr_ans["raw_output"],
                            "reasoning_content": tr_ans["reasoning_content"],
                            "internal_passage": internal_passages[0] if internal_passages else "I don't know",
                            "internal_passage_raw": gen_text,
                            "p_gen_filtered_idk": not bool(internal_passages),
                            "p_gen_finish_reason": tr_gen["finish_reason"],
                            "p_gen_latency_sec": tr_gen["latency_sec"],
                            "finish_reason": tr_ans["finish_reason"],
                            "usage": _sum_usage(
                                tr_gen["usage"],
                                *(t["usage"] for t in con_traces),
                                tr_ans["usage"],
                            ),
                            "latency_sec": round(
                                tr_gen["latency_sec"]
                                + sum(t["latency_sec"] for t in con_traces)
                                + tr_ans["latency_sec"],
                                4,
                            ),
                        }
                        if astute_t > 1:
                            ast_entry["consolidated_context"] = last_context
                        preds_block["astute_rag"] = ast_entry
        except InterruptedError:
            interrupted = True
            return

        record = {
            "branch": "qwen",
            "model": model_name,
            "dataset": ds,
            "question_id": qid,
            "question": q,
            "question_type": bundle.question_type,
            "top_k": bundle.top_k,
            "astute_t": astute_t,
            "temperature": temperature,
            "title_aware": True,
            "ground_truth": {
                "value": sample.ground_truth,
                "aliases": sample.aliases,
                "target_doc_ids": sample.relevant_doc_ids,
            },
            "judge_context": {
                "judge_gt": bundle.judge_gt,
                "retrieval_source": bundle.retrieval_source,
            },
            "retrieval": {
                "retriever_name": bundle.retriever_name,
                "score_scale": SCORE_SCALE_NORMALIZED,
                "hit": bundle.ret_metrics["hit"],
                "precision": bundle.ret_metrics["precision"],
                "recall": bundle.ret_metrics["recall"],
                "has_gold_chunk": bundle.has_gold_chunk,
                "chunks": bundle.formatted_chunks,
                "all_methods": bundle.all_methods_metrics,
            },
            "predictions": preds_block,
        }

        with state_lock:
            existing_map[(ds, qid)] = record
            done_cnt += 1
            newly_done_cnt += 1
            if any_failed:
                failed_questions += 1
            local_done = done_cnt
            local_new = newly_done_cnt
            local_fail = failed_questions

        if not any_failed:
            append_jsonl(ckpt_path, record, ckpt_lock)

        elapsed_s = time.perf_counter() - t_start
        rate_q_per_s = local_new / max(elapsed_s, 1e-6)
        remaining_q = len(bundles) - local_done
        eta_min = (remaining_q / max(rate_q_per_s, 1e-6)) / 60.0
        if local_done % 10 == 0 or local_done == len(bundles) or any_failed:
            err_note = f" | LỖI={local_fail}" if local_fail else ""
            logger.log(
                f"  [GEN {local_done:>3}/{len(bundles)} | {(local_done / len(bundles)) * 100:5.1f}%] "
                f"{ds:<12} ({qid}) | {elapsed_s / 60.0:4.1f}m | ~{elapsed_s / local_new:4.2f}s/q hiệu dụng "
                f"| ETA ~{eta_min:4.1f}m{err_note}"
            )

    try:
        if pending:
            with ThreadPoolExecutor(
                max_workers=max(1, concurrency),
                thread_name_prefix="qwen-bench",
            ) as pool:
                futs = [pool.submit(_process_question, b) for b in pending]
                for fut in as_completed(futs):
                    fut.result()
    finally:
        for c in created_clients:
            close_fn = getattr(c, "close", None)
            if callable(close_fn):
                try:
                    close_fn()
                except Exception:
                    pass

    ordered_records = [
        existing_map[(b.dataset, b.sample.question_id)]
        for b in bundles
        if (b.dataset, b.sample.question_id) in existing_map
    ]
    write_jsonl(unjudged_path, ordered_records)
    completed = (not interrupted) and (len(ordered_records) == len(bundles)) and (failed_questions == 0)
    logger.log(
        f"[STAGE 2 {'HOÀN TẤT' if completed else 'CHƯA ĐỦ 100%'}] "
        f"{len(ordered_records)}/{len(bundles)} câu (lỗi={failed_questions}) | lưu tại '{unjudged_path}'."
    )
    return ordered_records, completed


# =============================================================================
# Stage 3: Đánh giá LLM Judge (Vertex Batch mặc định hoặc Realtime hoặc Skip)
# =============================================================================


def _judge_key(dataset: str, qid: str, mode: str) -> str:
    return f"qwen::{dataset}::{qid}::judge::{mode}"


def _build_judge_items(
    records: list[dict[str, Any]],
    modes: tuple[str, ...],
) -> list[BatchRequestItem]:
    items: list[BatchRequestItem] = []
    for rec in records:
        ds = rec["dataset"]
        qid = rec["question_id"]
        q = rec["question"]
        jctx = rec.get("judge_context") or {}
        judge_gt = str(
            jctx.get("judge_gt")
            or _format_ground_truth_with_aliases(
                rec["ground_truth"]["value"], rec["ground_truth"].get("aliases", [])
            )
        )
        ret_src = str(jctx.get("retrieval_source") or "")
        if not ret_src:
            ret_src = "\n\n".join(
                f"[{ch['doc_id']}] {format_chunk_text_with_title(ch.get('title'), ch['text'])}"
                for ch in rec.get("retrieval", {}).get("chunks", [])
            )
        for mode in modes:
            pred = rec["predictions"].get(mode) or {}
            if not pred.get("ok", True):
                continue
            is_no_rag = mode == "no_rag"
            items.append(
                BatchRequestItem(
                    key=_judge_key(ds, qid, mode),
                    prompt=LLM_JUDGE_PROMPT.format(
                        question=q,
                        ground_truth=judge_gt,
                        prediction=pred.get("answer", ""),
                        retrieval_source="" if is_no_rag else ret_src,
                    ),
                )
            )
    return items


def run_judge_stage(
    records: list[dict[str, Any]],
    modes: tuple[str, ...],
    judge_mode: str,
    judge_model: str,
    batch_backend: str,
    project: str | None,
    location: str | None,
    gcs_bucket: str | None,
    gcs_prefix: str,
    poll_interval: float,
    judge_workers: int,
    run_dir: Path,
    stop_event: threading.Event,
    logger: RunLogger,
) -> tuple[dict[str, BatchItemResult] | None, dict[str, Any]]:
    """Chấm Faithfulness & Correctness bằng LLM Judge (khớp 100% prompt & model với bản Gemini)."""
    if judge_mode == "skip":
        logger.log("\n==================== [STAGE 3: BỎ QUA LLM JUDGE (--judge-mode skip)] ====================")
        return None, {"mode": "skip", "model": None, "total_requests": 0, "ok_count": 0}

    items = _build_judge_items(records, modes=modes)
    judge_dir = run_dir / "traces" / "judge_batch"
    judge_dir.mkdir(parents=True, exist_ok=True)
    logger.log(
        f"\n==================== [STAGE 3: LLM JUDGE ({judge_mode.upper()})] ====================\n"
        f"  Judge model: {judge_model} | Tổng prompts cần chấm: {len(items)}"
    )

    if judge_mode == "batch":
        state_path = judge_dir / "batch_state.json"
        input_jsonl = judge_dir / "input.jsonl"
        outputs_dir = judge_dir / "outputs"
        state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}

        batch_client = GeminiBatchClient(
            backend=batch_backend,
            gcs_bucket=gcs_bucket,
            gcs_prefix=gcs_prefix,
            project=project,
            location=location,
        )

        # Kiểm tra nếu đã tải kết quả xong từ lượt trước
        if state.get("status") == "completed" and outputs_dir.is_dir():
            cached_files = sorted(outputs_dir.glob("*.jsonl"))
            if cached_files:
                parsed = parse_batch_output_jsonl(cached_files)
                logger.log(f"  [Judge Batch] Tái sử dụng {len(parsed)}/{len(items)} kết quả từ '{outputs_dir}'.")
                return parsed, {
                    "mode": "batch",
                    "backend": batch_backend,
                    "model": judge_model,
                    "job_name": state.get("job_name", ""),
                    "total_requests": len(items),
                    "ok_count": sum(1 for r in parsed.values() if r.ok),
                }

        if not state.get("job_name"):
            write_batch_input_jsonl(items, input_jsonl, backend=batch_backend)
            job_tag = f"qwen_judge_{run_dir.name[-24:]}"
            job_meta = batch_client.submit_batch_job(
                model=judge_model,
                local_input_jsonl=input_jsonl,
                job_tag=job_tag,
            )
            state = {**job_meta, "status": "submitted", "total_requests": len(items)}
            state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            logger.log(f"  [Judge Batch] Đã nộp Batch Job: {state['job_name']}")
        else:
            logger.log(f"  [Judge Batch] Tiếp tục theo dõi Batch Job: {state['job_name']}")

        status_info = batch_client.wait_for_job(
            job_name=state["job_name"],
            poll_interval=poll_interval,
            log_fn=logger.log,
            stop_event=stop_event,
        )
        state["state"] = status_info["state"]
        if status_info["state"] not in SUCCESS_JOB_STATES:
            state["status"] = "failed"
            state["error"] = status_info.get("error", "")
            state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
            raise RuntimeError(
                f"Vertex Batch Judge kết thúc với trạng thái {status_info['state']}: {status_info.get('error', '')}"
            )

        downloaded = batch_client.download_job_outputs(
            job_meta=state,
            job_status_info=status_info,
            local_output_dir=outputs_dir,
        )
        parsed = parse_batch_output_jsonl(downloaded)
        state["status"] = "completed"
        state["ok_count"] = sum(1 for r in parsed.values() if r.ok)
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.log(
            f"  [Judge Batch] Hoàn tất! Thành công {state['ok_count']}/{len(items)} kết quả."
        )
        return parsed, {
            "mode": "batch",
            "backend": batch_backend,
            "model": judge_model,
            "job_name": state["job_name"],
            "total_requests": len(items),
            "ok_count": state["ok_count"],
        }

    # --- Realtime Judge (hữu ích cho smoke test nhỏ hoặc khi muốn tránh chờ batch queue) ---
    rt_ckpt = judge_dir / "realtime_judge_checkpoint.jsonl"
    results: dict[str, BatchItemResult] = {}
    for row in load_jsonl(rt_ckpt):
        k = str(row.get("key") or "")
        if k and row.get("ok"):
            results[k] = BatchItemResult(
                key=k,
                text=str(row.get("text") or ""),
                ok=True,
                error="",
            )

    pending_items = [it for it in items if it.key not in results]
    logger.log(
        f"  [Judge Realtime] resume={len(results)}/{len(items)} | cần chấm={len(pending_items)} | workers={judge_workers}"
    )

    limiter = VertexRateLimiter(
        RateLimitConfig(
            rpm=60.0,
            max_concurrency=max(1, judge_workers),
            min_interval_sec=0.2,
        )
    )
    vertex_client = VertexAIClient(rate_limiter=limiter)
    ckpt_lock = threading.Lock()
    res_lock = threading.Lock()
    done_rt = len(results)

    def _judge_one(it: BatchRequestItem) -> None:
        nonlocal done_rt
        if stop_event.is_set():
            return
        last_err = ""
        for attempt in range(1, 4):
            try:
                raw = vertex_client.generate(prompt=it.prompt, model=judge_model, temperature=0.0)
                item_res = BatchItemResult(key=it.key, text=raw, ok=True, error="")
                with res_lock:
                    results[it.key] = item_res
                    done_rt += 1
                    cur = done_rt
                append_jsonl(rt_ckpt, {"key": it.key, "ok": True, "text": raw}, ckpt_lock)
                if cur % 25 == 0 or cur == len(items):
                    logger.log(f"  [Judge Realtime] {cur}/{len(items)}")
                return
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {exc}"
                if attempt < 3:
                    time.sleep(2.0 * attempt)
        with res_lock:
            results[it.key] = BatchItemResult(key=it.key, text="", ok=False, error=last_err)

    if pending_items:
        with ThreadPoolExecutor(max_workers=max(1, judge_workers), thread_name_prefix="judge-rt") as pool:
            futs = [pool.submit(_judge_one, it) for it in pending_items]
            for fut in as_completed(futs):
                fut.result()

    ok_cnt = sum(1 for r in results.values() if r.ok)
    return results, {
        "mode": "realtime",
        "model": judge_model,
        "total_requests": len(items),
        "ok_count": ok_cnt,
    }


def apply_judge_results(
    records: list[dict[str, Any]],
    datasets: list[str],
    modes: tuple[str, ...],
    judge_results: dict[str, BatchItemResult] | None,
) -> tuple[dict[str, dict[str, dict[str, float | None]]], list[dict[str, Any]]]:
    """Gắn điểm Faithfulness & Correctness vào từng câu hỏi và tính bảng tổng hợp Generation."""
    final_records: list[dict[str, Any]] = []
    totals: dict[str, dict[str, dict[str, list[float]]]] = {
        ds: {m: {"em": [], "faithfulness": [], "correctness": []} for m in modes}
        for ds in datasets
    }

    for rec in records:
        ds = rec["dataset"]
        qid = rec["question_id"]
        out_preds: dict[str, dict[str, Any]] = {}

        for mode in modes:
            is_no_rag = mode == "no_rag"
            pred = rec["predictions"][mode]
            ok = bool(pred.get("ok", True))
            em_score = float(pred["metrics"]["em"])

            if not ok:
                faith: float | None = None if is_no_rag else 0.0
                corr: float | None = 0.0
                reasons = f"Generation error ({mode}): {pred.get('error', '')}"
            elif judge_results is None:
                faith = None
                corr = None
                reasons = "Skipped (--judge-mode skip)"
            else:
                j_res = judge_results.get(_judge_key(ds, qid, mode))
                if j_res and j_res.ok:
                    parsed = parse_llm_judge_output(j_res.text)
                    faith = None if is_no_rag else float(parsed["faithfulness"])
                    corr = float(parsed["correctness"])
                    reasons = str(parsed["reasons"])
                else:
                    faith = None if is_no_rag else 0.0
                    corr = 0.0
                    reasons = f"Judge error ({mode}): {j_res.error if j_res else 'Missing judge row'}"

            entry = dict(pred)
            entry["metrics"] = {
                "em": em_score,
                "faithfulness": faith,
                "correctness": corr,
            }
            entry["judge_reasons"] = reasons
            out_preds[mode] = entry

            if ds in totals:
                totals[ds][mode]["em"].append(em_score)
                if faith is not None:
                    totals[ds][mode]["faithfulness"].append(faith)
                if corr is not None:
                    totals[ds][mode]["correctness"].append(corr)

        cleaned = {k: v for k, v in rec.items() if k != "judge_context"}
        cleaned["predictions"] = out_preds
        final_records.append(cleaned)

    gen_summary: dict[str, dict[str, dict[str, float | None]]] = {}
    for ds in datasets:
        gen_summary[ds] = {}
        for mode in modes:
            em_l = totals[ds][mode]["em"]
            f_l = totals[ds][mode]["faithfulness"]
            c_l = totals[ds][mode]["correctness"]
            gen_summary[ds][mode] = {
                "em": (sum(em_l) / len(em_l)) if em_l else None,
                "faithfulness": (sum(f_l) / len(f_l)) if f_l else None,
                "correctness": (sum(c_l) / len(c_l)) if c_l else None,
            }

    return gen_summary, final_records


# =============================================================================
# Stage 4: Kiểm toán Tuân thủ Prompt + So sánh Gemini + Báo cáo Excel/Markdown
# =============================================================================


def _is_abstention_answer(answer: str) -> bool:
    return bool(_ABSTENTION_PATTERNS.search((answer or "").strip()))


def _inspect_astute_steps(raw_output: str) -> dict[str, Any]:
    cleaned = _THINK_TAG_RE.sub("", raw_output or "")
    m1 = _STEP1_RE.search(cleaned)
    m2 = _STEP2_RE.search(cleaned)
    m3 = _STEP3_RE.search(cleaned)
    ans_matches = list(_ANSWER_TAG_RE.finditer(cleaned))
    has_ans = bool(ans_matches)
    last_ans_start = ans_matches[-1].start() if ans_matches else -1

    in_order = bool(
        m1
        and m2
        and m3
        and has_ans
        and (m1.start() < m2.start() < m3.start() < last_ans_start)
    )
    skipped_all = (not m1) and (not m2) and (not m3) and has_ans
    return {
        "has_step1": bool(m1),
        "has_step2": bool(m2),
        "has_step3": bool(m3),
        "full_order_compliant": in_order,
        "skipped_steps_only_answer": skipped_all,
        "answer_tag_count": len(ans_matches),
        "has_answer_tag": has_ans,
    }


def compute_prompt_compliance_audit(
    final_records: list[dict[str, Any]],
    modes: tuple[str, ...],
) -> dict[str, Any]:
    """Kiểm toán tự động tuân thủ prompt: IDK/grounding Standard RAG, Step 1→2→3 ASTUTE, tag <ANSWER>, cắt cụt."""
    total = len(final_records)
    per_mode_format: dict[str, dict[str, Any]] = {}

    for mode in modes:
        valid_tag = 0
        multi_tag = 0
        empty_ans = 0
        truncated = 0
        has_think = 0
        has_reasoning = 0
        idk_cnt = 0
        word_counts: list[int] = []
        latencies: list[float] = []
        prompt_toks: list[int] = []
        comp_toks: list[int] = []

        for rec in final_records:
            p = rec["predictions"].get(mode) or {}
            raw = str(p.get("raw_output") or "")
            ans = str(p.get("answer") or "")
            cleaned = _THINK_TAG_RE.sub("", raw)
            tags = [m.strip() for m in _ANSWER_TAG_RE.findall(cleaned) if m.strip()]
            if tags:
                valid_tag += 1
            if len(tags) > 1:
                multi_tag += 1
            if not ans.strip():
                empty_ans += 1
            if str(p.get("finish_reason") or "").lower() == "length":
                truncated += 1
            if _THINK_TAG_RE.search(raw):
                has_think += 1
            if str(p.get("reasoning_content") or "").strip():
                has_reasoning += 1
            if _is_abstention_answer(ans):
                idk_cnt += 1
            word_counts.append(len(ans.split()))
            if p.get("latency_sec") is not None:
                latencies.append(float(p["latency_sec"]))
            usage = p.get("usage") or {}
            if usage.get("prompt_tokens") is not None:
                prompt_toks.append(int(usage["prompt_tokens"]))
            if usage.get("completion_tokens") is not None:
                comp_toks.append(int(usage["completion_tokens"]))

        per_mode_format[mode] = {
            "total": total,
            "valid_answer_tag": valid_tag,
            "multi_answer_tag": multi_tag,
            "empty_answer": empty_ans,
            "truncated_length": truncated,
            "has_think_in_content": has_think,
            "has_reasoning_content": has_reasoning,
            "abstention_idk_count": idk_cnt,
            "avg_answer_words": round(sum(word_counts) / len(word_counts), 2) if word_counts else 0.0,
            "avg_latency_sec": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            "avg_prompt_tokens": round(sum(prompt_toks) / len(prompt_toks), 1) if prompt_toks else None,
            "avg_completion_tokens": round(sum(comp_toks) / len(comp_toks), 1) if comp_toks else None,
        }

    # Audit chuyên sâu Standard RAG (Grounding & IDK)
    std_audit: dict[str, int] = {
        "abstention_idk": 0,
        "grounded_faith_ge_0_8": 0,
        "partial_faith_0_5_to_0_8": 0,
        "parametric_leakage_faith_lt_0_5_corr_ge_0_8": 0,
        "hallucination_faith_lt_0_5_corr_lt_0_8": 0,
        "unjudged": 0,
    }
    if "standard_rag" in modes:
        for rec in final_records:
            p = rec["predictions"]["standard_rag"]
            ans = str(p.get("answer") or "")
            m = p.get("metrics") or {}
            faith = m.get("faithfulness")
            corr = m.get("correctness")
            if _is_abstention_answer(ans):
                std_audit["abstention_idk"] += 1
            elif faith is None or corr is None:
                std_audit["unjudged"] += 1
            elif float(faith) >= 0.8:
                std_audit["grounded_faith_ge_0_8"] += 1
            elif float(faith) >= 0.5:
                std_audit["partial_faith_0_5_to_0_8"] += 1
            elif float(corr) >= 0.8:
                std_audit["parametric_leakage_faith_lt_0_5_corr_ge_0_8"] += 1
            else:
                std_audit["hallucination_faith_lt_0_5_corr_lt_0_8"] += 1

    # Audit chuyên sâu ASTUTE RAG (P_GEN & Step 1->2->3)
    ast_audit: dict[str, Any] = {
        "p_gen_filtered_idk": 0,
        "p_gen_truncated": 0,
        "p_gen_avg_chars_non_idk": 0.0,
        "p_ans_has_step1": 0,
        "p_ans_has_step2": 0,
        "p_ans_has_step3": 0,
        "p_ans_full_step123_order": 0,
        "p_ans_skipped_steps_only_answer": 0,
        "p_ans_truncated": 0,
        "p_ans_multi_answer_tag": 0,
    }
    if "astute_rag" in modes:
        non_idk_lens: list[int] = []
        for rec in final_records:
            p = rec["predictions"]["astute_rag"]
            ip = str(p.get("internal_passage") or "")
            if p.get("p_gen_filtered_idk") or ip.strip().lower() == "i don't know":
                ast_audit["p_gen_filtered_idk"] += 1
            else:
                non_idk_lens.append(len(ip))
            if str(p.get("p_gen_finish_reason") or "").lower() == "length":
                ast_audit["p_gen_truncated"] += 1
            if str(p.get("finish_reason") or "").lower() == "length":
                ast_audit["p_ans_truncated"] += 1

            st = _inspect_astute_steps(str(p.get("raw_output") or ""))
            ast_audit["p_ans_has_step1"] += int(st["has_step1"])
            ast_audit["p_ans_has_step2"] += int(st["has_step2"])
            ast_audit["p_ans_has_step3"] += int(st["has_step3"])
            ast_audit["p_ans_full_step123_order"] += int(st["full_order_compliant"])
            ast_audit["p_ans_skipped_steps_only_answer"] += int(st["skipped_steps_only_answer"])
            ast_audit["p_ans_multi_answer_tag"] += int(st["answer_tag_count"] > 1)
        ast_audit["p_gen_avg_chars_non_idk"] = (
            round(sum(non_idk_lens) / len(non_idk_lens), 1) if non_idk_lens else 0.0
        )

    return {
        "total_questions": total,
        "per_mode_format": per_mode_format,
        "standard_rag_grounding": std_audit,
        "astute_rag_compliance": ast_audit,
    }


def _compute_metrics_slice(
    records: list[dict[str, Any]],
    modes: tuple[str, ...],
    corr_threshold: float = 0.8,
) -> dict[str, dict[str, float | int | None]]:
    out: dict[str, dict[str, float | int | None]] = {}
    for mode in modes:
        em_vals: list[float] = []
        corr_vals: list[float] = []
        corr_pass: list[float] = []
        faith_vals: list[float] = []
        idk_vals: list[float] = []
        for rec in records:
            p = rec["predictions"].get(mode) or {}
            m = p.get("metrics") or {}
            em_vals.append(float(m.get("em", 0.0)))
            if m.get("correctness") is not None:
                c = float(m["correctness"])
                corr_vals.append(c)
                corr_pass.append(1.0 if c >= corr_threshold else 0.0)
            if m.get("faithfulness") is not None:
                faith_vals.append(float(m["faithfulness"]))
            idk_vals.append(1.0 if _is_abstention_answer(str(p.get("answer") or "")) else 0.0)
        out[mode] = {
            "count": len(records),
            "em": (sum(em_vals) / len(em_vals)) if em_vals else None,
            "correctness": (sum(corr_vals) / len(corr_vals)) if corr_vals else None,
            "corr_pass_rate": (sum(corr_pass) / len(corr_pass)) if corr_pass else None,
            "faithfulness": (sum(faith_vals) / len(faith_vals)) if faith_vals else None,
            "idk_rate": (sum(idk_vals) / len(idk_vals)) if idk_vals else None,
        }
    return out


def _style_header_row(ws, row_idx: int, num_cols: int, fill_hex: str = "1F4E78") -> None:
    fill = PatternFill(start_color=fill_hex, end_color=fill_hex, fill_type="solid")
    font = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for c in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = fill
        cell.font = font
        cell.border = border
        cell.alignment = align
    ws.row_dimensions[row_idx].height = 24


def _auto_fit_sheet(ws, min_width: int = 12, max_width: int = 48) -> None:
    for col in ws.columns:
        col_idx = col[0].column
        max_len = 0
        for cell in col:
            val = cell.value
            if val is None:
                continue
            first_line = str(val).splitlines()[0] if str(val) else ""
            max_len = max(max_len, len(first_line))
        ws.column_dimensions[get_column_letter(col_idx)].width = max(
            min_width, min(max_len + 4, max_width)
        )


def export_summary_workbook(
    output_path: Path,
    model_name: str,
    datasets: list[str],
    modes: tuple[str, ...],
    reused_meta: dict[str, Any],
    final_records: list[dict[str, Any]],
    compliance: dict[str, Any],
    gemini_ref: dict[tuple[str, str], dict[str, Any]],
) -> Path:
    """Xuất 02_metrics_summary.xlsx gồm 6 sheet tổng hợp trực quan, dễ đọc & dễ so sánh."""
    wb = Workbook()
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center")
    left = Alignment(horizontal="left", vertical="center")
    bold = Font(bold=True)
    highlight_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")

    # ------------------------------------------------------------------
    # Sheet 1: Overview_Summary (Overall + từng dataset)
    # ------------------------------------------------------------------
    ws1 = wb.active
    ws1.title = "Overview_Summary"
    headers1 = [
        "Scope",
        "Dataset",
        "N",
        "Generation Mode",
        "Exact Match",
        "Correctness (Avg)",
        "Correctness >= 0.8",
        "Faithfulness",
        "Abstention (IDK %)",
    ]
    ws1.append(headers1)
    _style_header_row(ws1, 1, len(headers1))

    slices_to_write: list[tuple[str, str, list[dict[str, Any]]]] = [
        ("OVERALL", f"ALL ({len(final_records)}q)", final_records)
    ]
    for ds in datasets:
        ds_recs = [r for r in final_records if r["dataset"] == ds]
        slices_to_write.append(("Dataset", _dataset_label(ds), ds_recs))

    row_i = 2
    for scope, label, recs in slices_to_write:
        metrics_by_mode = _compute_metrics_slice(recs, modes)
        for mode in modes:
            sm = metrics_by_mode[mode]
            ws1.append(
                [
                    scope,
                    label,
                    sm["count"],
                    GENERATION_MODE_LABELS.get(mode, mode),
                    round(sm["em"], 4) if sm["em"] is not None else "N/A",
                    round(sm["correctness"], 4) if sm["correctness"] is not None else "N/A",
                    round(sm["corr_pass_rate"], 4) if sm["corr_pass_rate"] is not None else "N/A",
                    round(sm["faithfulness"], 4) if sm["faithfulness"] is not None else "N/A",
                    round(sm["idk_rate"], 4) if sm["idk_rate"] is not None else "N/A",
                ]
            )
            for c in range(1, len(headers1) + 1):
                cell = ws1.cell(row=row_i, column=c)
                cell.border = border
                cell.alignment = left if c in (1, 2, 4) else center
                if scope == "OVERALL":
                    cell.font = bold
                    cell.fill = highlight_fill
                if c in (5, 6, 7, 8) and isinstance(cell.value, float):
                    cell.number_format = "0.000"
                elif c == 9 and isinstance(cell.value, float):
                    cell.number_format = "0.0%"
            row_i += 1
    ws1.freeze_panes = "A2"
    _auto_fit_sheet(ws1)

    # ------------------------------------------------------------------
    # Sheet 2: Retrieval_Comparison (tái sử dụng từ shared_retrieval_400q)
    # ------------------------------------------------------------------
    ws2 = wb.create_sheet("Retrieval_Comparison")
    headers2 = [
        "Dataset",
        "Labeled Qs",
        "Retriever",
        "All Hit@K",
        "All Precision@K",
        "All Recall@K",
        "Labeled Hit@K",
        "Labeled Precision@K",
        "Labeled Recall@K",
        "Selected For Gen",
    ]
    ws2.append(headers2)
    _style_header_row(ws2, 1, len(headers2))
    sel_ret = reused_meta.get("selected_retriever", DEFAULT_RETRIEVER)
    ret_summary = reused_meta.get("retrieval_summary") or {}
    overall_ret = reused_meta.get("overall_retrieval_summary") or {}
    labeled_counts = reused_meta.get("labeled_counts") or {}

    r2 = 2
    for ds in datasets:
        for m in RETRIEVERS:
            s = ret_summary.get(ds, {}).get(m, {})
            ws2.append(
                [
                    _dataset_label(ds),
                    labeled_counts.get(ds, 0),
                    RETRIEVER_LABELS.get(m, m),
                    round(float(s.get("hit_rate", 0.0)), 4),
                    round(float(s.get("precision", 0.0)), 4),
                    round(float(s.get("recall", 0.0)), 4),
                    round(float(s.get("hit_rate_labeled", 0.0)), 4),
                    round(float(s.get("precision_labeled", 0.0)), 4),
                    round(float(s.get("recall_labeled", 0.0)), 4),
                    "YES" if m == sel_ret else "",
                ]
            )
            for c in range(1, len(headers2) + 1):
                cell = ws2.cell(row=r2, column=c)
                cell.border = border
                cell.alignment = left if c in (1, 3) else center
                if m == sel_ret:
                    cell.fill = highlight_fill
                if 4 <= c <= 9:
                    cell.number_format = "0.000"
            r2 += 1
    total_lbl = sum(int(labeled_counts.get(ds, 0)) for ds in datasets)
    for m in RETRIEVERS:
        s = overall_ret.get(m, {})
        ws2.append(
            [
                "OVERALL",
                total_lbl,
                RETRIEVER_LABELS.get(m, m),
                round(float(s.get("hit_rate", 0.0)), 4),
                round(float(s.get("precision", 0.0)), 4),
                round(float(s.get("recall", 0.0)), 4),
                round(float(s.get("hit_rate_labeled", 0.0)), 4),
                round(float(s.get("precision_labeled", 0.0)), 4),
                round(float(s.get("recall_labeled", 0.0)), 4),
                "YES" if m == sel_ret else "",
            ]
        )
        for c in range(1, len(headers2) + 1):
            cell = ws2.cell(row=r2, column=c)
            cell.border = border
            cell.font = bold
            cell.alignment = left if c in (1, 3) else center
            if m == sel_ret:
                cell.fill = highlight_fill
            if 4 <= c <= 9:
                cell.number_format = "0.000"
        r2 += 1
    ws2.freeze_panes = "A2"
    _auto_fit_sheet(ws2)

    # ------------------------------------------------------------------
    # Sheet 3: Vs_Gemini_400q (so sánh trực tiếp trên tập câu hỏi giao nhau)
    # ------------------------------------------------------------------
    ws3 = wb.create_sheet("Vs_Gemini_400q")
    headers3 = [
        "Scope",
        "Mode",
        f"{model_name} EM",
        "Gemini EM",
        "Delta EM (Q-G)",
        f"{model_name} Corr",
        "Gemini Corr",
        "Delta Corr (Q-G)",
        f"{model_name} Faith",
        "Gemini Faith",
    ]
    ws3.append(headers3)
    _style_header_row(ws3, 1, len(headers3))

    r3 = 2
    if gemini_ref:
        comp_scopes: list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]] = []
        matched_q_all = [r for r in final_records if (r["dataset"], r["question_id"]) in gemini_ref]
        matched_g_all = [gemini_ref[(r["dataset"], r["question_id"])] for r in matched_q_all]
        comp_scopes.append((f"OVERALL ({len(matched_q_all)}q)", matched_q_all, matched_g_all))
        for ds in datasets:
            mq = [r for r in matched_q_all if r["dataset"] == ds]
            mg = [gemini_ref[(r["dataset"], r["question_id"])] for r in mq]
            if mq:
                comp_scopes.append((_dataset_label(ds), mq, mg))

        for scope_label, q_recs, g_recs in comp_scopes:
            qm = _compute_metrics_slice(q_recs, modes)
            gm = _compute_metrics_slice(g_recs, modes)
            for mode in modes:
                q_em, g_em = qm[mode]["em"], gm[mode]["em"]
                q_co, g_co = qm[mode]["correctness"], gm[mode]["correctness"]
                q_fa, g_fa = qm[mode]["faithfulness"], gm[mode]["faithfulness"]
                d_em = (q_em - g_em) if (q_em is not None and g_em is not None) else None
                d_co = (q_co - g_co) if (q_co is not None and g_co is not None) else None
                ws3.append(
                    [
                        scope_label,
                        GENERATION_MODE_LABELS.get(mode, mode),
                        round(q_em, 4) if q_em is not None else "N/A",
                        round(g_em, 4) if g_em is not None else "N/A",
                        round(d_em, 4) if d_em is not None else "N/A",
                        round(q_co, 4) if q_co is not None else "N/A",
                        round(g_co, 4) if g_co is not None else "N/A",
                        round(d_co, 4) if d_co is not None else "N/A",
                        round(q_fa, 4) if q_fa is not None else "N/A",
                        round(g_fa, 4) if g_fa is not None else "N/A",
                    ]
                )
                for c in range(1, len(headers3) + 1):
                    cell = ws3.cell(row=r3, column=c)
                    cell.border = border
                    cell.alignment = left if c in (1, 2) else center
                    if scope_label.startswith("OVERALL"):
                        cell.font = bold
                        cell.fill = highlight_fill
                    if c >= 3 and isinstance(cell.value, float):
                        cell.number_format = "+0.000;-0.000;0.000" if c in (5, 8) else "0.000"
                r3 += 1
    else:
        ws3.append(["Không tìm thấy dữ liệu tham chiếu Gemini 400q"])
    ws3.freeze_panes = "A2"
    _auto_fit_sheet(ws3)

    # ------------------------------------------------------------------
    # Sheet 4: Prompt_Compliance_Audit
    # ------------------------------------------------------------------
    ws4 = wb.create_sheet("Prompt_Compliance_Audit")
    headers4 = [
        "Mode",
        "Total",
        "Valid <ANSWER>",
        "Multi <ANSWER>",
        "Empty Answer",
        "Truncated (length)",
        "IDK / Abstention",
        "Has <think>",
        "Has reasoning_content",
        "Avg Answer Words",
        "Avg Latency (s)",
        "Avg Prompt Tokens",
        "Avg Completion Tokens",
    ]
    ws4.append(headers4)
    _style_header_row(ws4, 1, len(headers4))
    pmf = compliance.get("per_mode_format") or {}
    r4 = 2
    for mode in modes:
        d = pmf.get(mode, {})
        ws4.append(
            [
                GENERATION_MODE_LABELS.get(mode, mode),
                d.get("total", 0),
                d.get("valid_answer_tag", 0),
                d.get("multi_answer_tag", 0),
                d.get("empty_answer", 0),
                d.get("truncated_length", 0),
                d.get("abstention_idk_count", 0),
                d.get("has_think_in_content", 0),
                d.get("has_reasoning_content", 0),
                d.get("avg_answer_words", 0.0),
                d.get("avg_latency_sec", 0.0),
                d.get("avg_prompt_tokens") if d.get("avg_prompt_tokens") is not None else "N/A",
                d.get("avg_completion_tokens") if d.get("avg_completion_tokens") is not None else "N/A",
            ]
        )
        for c in range(1, len(headers4) + 1):
            cell = ws4.cell(row=r4, column=c)
            cell.border = border
            cell.alignment = left if c == 1 else center
        r4 += 1

    # Bổ sung bảng chi tiết Standard RAG & ASTUTE RAG bên dưới
    r4 += 1
    ws4.cell(row=r4, column=1, value="Standard RAG Grounding & IDK Audit").font = bold
    r4 += 1
    for k, v in (compliance.get("standard_rag_grounding") or {}).items():
        ws4.cell(row=r4, column=1, value=k).border = border
        ws4.cell(row=r4, column=2, value=v).border = border
        r4 += 1

    r4 += 1
    ws4.cell(row=r4, column=1, value="ASTUTE RAG Step 1 -> 2 -> 3 Compliance Audit").font = bold
    r4 += 1
    for k, v in (compliance.get("astute_rag_compliance") or {}).items():
        ws4.cell(row=r4, column=1, value=k).border = border
        ws4.cell(row=r4, column=2, value=v).border = border
        r4 += 1
    ws4.freeze_panes = "A2"
    _auto_fit_sheet(ws4)

    # ------------------------------------------------------------------
    # Sheet 5: BioASQ_Short_Breakdown (Factoid 60q vs Yes/No 40q)
    # ------------------------------------------------------------------
    ws5 = wb.create_sheet("BioASQ_Short_Breakdown")
    headers5 = [
        "Subset",
        "N",
        "Generation Mode",
        "Exact Match",
        "Correctness (Avg)",
        "Correctness >= 0.8",
        "Faithfulness",
        "Abstention (IDK %)",
    ]
    ws5.append(headers5)
    _style_header_row(ws5, 1, len(headers5))
    bio_recs = [r for r in final_records if r["dataset"] == "bioasq_short"]
    r5 = 2
    if bio_recs:
        subsets = [
            ("BioASQ-Short ALL", bio_recs),
            ("Factoid", [r for r in bio_recs if r.get("question_type") == "factoid"]),
            ("Yes/No", [r for r in bio_recs if r.get("question_type") == "yesno"]),
        ]
        for sub_name, sub_recs in subsets:
            if not sub_recs:
                continue
            sm_map = _compute_metrics_slice(sub_recs, modes)
            for mode in modes:
                sm = sm_map[mode]
                ws5.append(
                    [
                        sub_name,
                        sm["count"],
                        GENERATION_MODE_LABELS.get(mode, mode),
                        round(sm["em"], 4) if sm["em"] is not None else "N/A",
                        round(sm["correctness"], 4) if sm["correctness"] is not None else "N/A",
                        round(sm["corr_pass_rate"], 4) if sm["corr_pass_rate"] is not None else "N/A",
                        round(sm["faithfulness"], 4) if sm["faithfulness"] is not None else "N/A",
                        round(sm["idk_rate"], 4) if sm["idk_rate"] is not None else "N/A",
                    ]
                )
                for c in range(1, len(headers5) + 1):
                    cell = ws5.cell(row=r5, column=c)
                    cell.border = border
                    cell.alignment = left if c in (1, 3) else center
                    if sub_name == "BioASQ-Short ALL":
                        cell.font = bold
                        cell.fill = highlight_fill
                    if c in (4, 5, 6, 7) and isinstance(cell.value, float):
                        cell.number_format = "0.000"
                    elif c == 8 and isinstance(cell.value, float):
                        cell.number_format = "0.0%"
                r5 += 1
    ws5.freeze_panes = "A2"
    _auto_fit_sheet(ws5)

    wb.save(output_path)
    return output_path


def export_per_question_table(
    output_path: Path,
    final_records: list[dict[str, Any]],
    modes: tuple[str, ...],
) -> Path:
    """Xuất 03_per_question_table.xlsx dạng bảng phẳng 1 dòng/câu hỏi, có AutoFilter để lọc & tổng hợp nhanh."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Per_Question_Results"

    headers = [
        "Dataset",
        "Question_ID",
        "Question_Type",
        "Question",
        "Ground_Truth",
        "Retrieval_Hit",
        "Retrieval_Precision",
        "Has_Gold_Chunk",
    ]
    for mode in modes:
        lbl = mode.upper()
        headers.extend([f"{lbl}_Answer", f"{lbl}_EM", f"{lbl}_Correctness"])
        if mode != "no_rag":
            headers.append(f"{lbl}_Faithfulness")
        headers.extend([f"{lbl}_IDK", f"{lbl}_FinishReason", f"{lbl}_LatencySec"])
    if "astute_rag" in modes:
        headers.extend(["ASTUTE_Step123_OK", "ASTUTE_PGEN_IDK", "ASTUTE_Internal_Passage"])

    ws.append(headers)
    _style_header_row(ws, 1, len(headers))

    for rec in final_records:
        ret = rec.get("retrieval") or {}
        gt = rec.get("ground_truth") or {}
        row: list[Any] = [
            _dataset_label(rec["dataset"]),
            rec["question_id"],
            rec.get("question_type") or "",
            _sanitize_excel_str(rec["question"], 2000),
            _sanitize_excel_str(gt.get("value", ""), 1000),
            bool(ret.get("hit", False)),
            round(float(ret.get("precision", 0.0)), 3),
            bool(ret.get("has_gold_chunk", False)),
        ]
        for mode in modes:
            p = rec["predictions"].get(mode) or {}
            m = p.get("metrics") or {}
            ans = str(p.get("answer") or "")
            row.append(_sanitize_excel_str(ans, 4000))
            row.append(float(m.get("em", 0.0)))
            row.append(round(float(m["correctness"]), 3) if m.get("correctness") is not None else "N/A")
            if mode != "no_rag":
                row.append(
                    round(float(m["faithfulness"]), 3) if m.get("faithfulness") is not None else "N/A"
                )
            row.append(_is_abstention_answer(ans))
            row.append(str(p.get("finish_reason") or ""))
            row.append(round(float(p.get("latency_sec", 0.0)), 2))
        if "astute_rag" in modes:
            ap = rec["predictions"].get("astute_rag") or {}
            st = _inspect_astute_steps(str(ap.get("raw_output") or ""))
            row.append(bool(st["full_order_compliant"]))
            row.append(bool(ap.get("p_gen_filtered_idk", False)))
            row.append(_sanitize_excel_str(ap.get("internal_passage") or "", 4000))
        ws.append(row)

    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(final_records) + 1}"
    _auto_fit_sheet(ws, min_width=11, max_width=40)
    wb.save(output_path)
    return output_path


def write_markdown_summary(
    output_path: Path,
    run_meta: dict[str, Any],
    datasets: list[str],
    modes: tuple[str, ...],
    reused_meta: dict[str, Any],
    final_records: list[dict[str, Any]],
    compliance: dict[str, Any],
    gemini_ref: dict[tuple[str, str], dict[str, Any]],
    analysis_stats_corr: dict[str, Any] | None,
    analysis_stats_em: dict[str, Any] | None,
) -> Path:
    """Sinh README_SUMMARY.md tổng hợp toàn bộ thí nghiệm một cách rõ ràng, dễ đọc, dễ so sánh."""
    model = run_meta["model_resolved"]
    total_q = len(final_records)
    overall_slice = _compute_metrics_slice(final_records, modes)
    parity = run_meta.get("gemini_retrieval_parity") or {}

    lines: list[str] = [
        f"# Báo cáo Benchmark RAG — `{model}` ({total_q} câu, `temp={run_meta['temperature']}`)",
        "",
        f"> **Thời điểm chạy:** `{run_meta['run_started_local']}` → `{run_meta['run_finished_local']}` (Tổng thời gian: `{run_meta['total_wall_minutes']:.1f}` phút)  ",
        f"> **Mô hình Generation:** `{model}` (yêu cầu: `{run_meta['model_requested']}`, concurrency=`{run_meta['concurrency']}`, `temperature={run_meta['temperature']}`)  ",
        f"> **Chế độ đánh giá:** `{', '.join(modes)}` (1 bộ prompt cố định từ `generation/generation_client.py`, khớp bản Gemini; Standard RAG yêu cầu `'I don't know'` khi thiếu ngữ cảnh)  ",
        f"> **Retrieval tái sử dụng:** `{reused_meta['source_retrieval_dir']}` (`method={reused_meta['selected_retriever']}`, `top_k={reused_meta['top_k']}`) | Parity với Gemini 400q: `{parity.get('matched', 0)}/{parity.get('checked', 0)}` (`{parity.get('status', 'N/A')}`)  ",
        f"> **LLM Judge:** `{run_meta['judge']['mode']}` (`{run_meta['judge'].get('model')}`, thành công `{run_meta['judge'].get('ok_count', 0)}/{run_meta['judge'].get('total_requests', 0)}`)",
        "",
        "---",
        "",
        "## 1. Tổng hợp kết quả Overall",
        "",
        "| Chế độ Generation | Exact Match | Correctness (Avg) | Correctness ≥ 0.8 | Faithfulness | Tỷ lệ IDK (Abstention) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for mode in modes:
        sm = overall_slice[mode]
        cpr = f"{sm['corr_pass_rate'] * 100:.1f}%" if sm["corr_pass_rate"] is not None else "N/A"
        idk_s = f"{sm['idk_rate'] * 100:.1f}%" if sm["idk_rate"] is not None else "N/A"
        lines.append(
            f"| **{GENERATION_MODE_LABELS.get(mode, mode)}** | "
            f"`{_fmt_num(sm['em'])}` | `{_fmt_num(sm['correctness'])}` | `{cpr}` | "
            f"`{_fmt_num(sm['faithfulness'])}` | `{idk_s}` |"
        )

    lines.extend(
        [
            "",
            "## 2. Chi tiết theo từng Dataset",
            "",
            "| Dataset | N | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |",
            "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for ds in datasets:
        ds_recs = [r for r in final_records if r["dataset"] == ds]
        sm_map = _compute_metrics_slice(ds_recs, modes)
        for idx_m, mode in enumerate(modes):
            sm = sm_map[mode]
            cpr = f"{sm['corr_pass_rate'] * 100:.1f}%" if sm["corr_pass_rate"] is not None else "N/A"
            idk_s = f"{sm['idk_rate'] * 100:.1f}%" if sm["idk_rate"] is not None else "N/A"
            ds_col = f"**{_dataset_label(ds)}**" if idx_m == 0 else ""
            n_col = str(len(ds_recs)) if idx_m == 0 else ""
            lines.append(
                f"| {ds_col} | {n_col} | {GENERATION_MODE_LABELS.get(mode, mode)} | "
                f"`{_fmt_num(sm['em'])}` | `{_fmt_num(sm['correctness'])}` | `{cpr}` | "
                f"`{_fmt_num(sm['faithfulness'])}` | `{idk_s}` |"
            )

    # Tách BioASQ-Short nếu có
    bio_recs = [r for r in final_records if r["dataset"] == "bioasq_short"]
    if bio_recs:
        lines.extend(
            [
                "",
                "### Tách riêng `BioASQ-Short` (`Factoid` vs `Yes/No`)",
                "",
                "| Nhóm | N | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |",
                "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for sub_name, sub_recs in (
            ("Factoid", [r for r in bio_recs if r.get("question_type") == "factoid"]),
            ("Yes/No", [r for r in bio_recs if r.get("question_type") == "yesno"]),
        ):
            if not sub_recs:
                continue
            sm_map = _compute_metrics_slice(sub_recs, modes)
            for idx_m, mode in enumerate(modes):
                sm = sm_map[mode]
                cpr = f"{sm['corr_pass_rate'] * 100:.1f}%" if sm["corr_pass_rate"] is not None else "N/A"
                idk_s = f"{sm['idk_rate'] * 100:.1f}%" if sm["idk_rate"] is not None else "N/A"
                lines.append(
                    f"| {f'**{sub_name}**' if idx_m == 0 else ''} | {len(sub_recs) if idx_m == 0 else ''} | "
                    f"{GENERATION_MODE_LABELS.get(mode, mode)} | `{_fmt_num(sm['em'])}` | "
                    f"`{_fmt_num(sm['correctness'])}` | `{cpr}` | `{_fmt_num(sm['faithfulness'])}` | `{idk_s}` |"
                )

    # So sánh với Gemini 400q nếu tìm thấy dữ liệu tham chiếu
    matched_q = [r for r in final_records if (r["dataset"], r["question_id"]) in gemini_ref]
    if matched_q:
        matched_g = [gemini_ref[(r["dataset"], r["question_id"])] for r in matched_q]
        qm = _compute_metrics_slice(matched_q, modes)
        gm = _compute_metrics_slice(matched_g, modes)
        lines.extend(
            [
                "",
                f"## 3. So sánh trực tiếp `{model}` vs Gemini (`gemini-3.1-flash-lite`) trên cùng {len(matched_q)} câu",
                "",
                f"| Chế độ | `{model}` EM | Gemini EM | Δ EM | `{model}` Corr | Gemini Corr | Δ Corr | `{model}` Faith | Gemini Faith |",
                "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for mode in modes:
            q_em, g_em = qm[mode]["em"], gm[mode]["em"]
            q_co, g_co = qm[mode]["correctness"], gm[mode]["correctness"]
            q_fa, g_fa = qm[mode]["faithfulness"], gm[mode]["faithfulness"]
            d_em = f"{(q_em - g_em):+.3f}" if (q_em is not None and g_em is not None) else "N/A"
            d_co = f"{(q_co - g_co):+.3f}" if (q_co is not None and g_co is not None) else "N/A"
            lines.append(
                f"| **{GENERATION_MODE_LABELS.get(mode, mode)}** | "
                f"`{_fmt_num(q_em)}` | `{_fmt_num(g_em)}` | `{d_em}` | "
                f"`{_fmt_num(q_co)}` | `{_fmt_num(g_co)}` | `{d_co}` | "
                f"`{_fmt_num(q_fa)}` | `{_fmt_num(g_fa)}` |"
            )

    # Kiểm toán tuân thủ prompt
    pmf = compliance["per_mode_format"]
    std_a = compliance["standard_rag_grounding"]
    ast_a = compliance["astute_rag_compliance"]
    lines.extend(
        [
            "",
            "## 4. Kiểm toán Tuân thủ Prompt, Định dạng & Hiệu năng",
            "",
            "| Chế độ | Có `<ANSWER>` | Lặp >1 thẻ | Cắt cụt (`length`) | Có `<think>` | Có `reasoning_content` | TB từ đáp án | TB Latency (s) | TB Prompt / Comp Tokens |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for mode in modes:
        d = pmf[mode]
        tok_s = (
            f"{d['avg_prompt_tokens']} / {d['avg_completion_tokens']}"
            if d.get("avg_prompt_tokens") is not None
            else "N/A"
        )
        lines.append(
            f"| **{GENERATION_MODE_LABELS.get(mode, mode)}** | "
            f"`{d['valid_answer_tag']}/{d['total']}` | `{d['multi_answer_tag']}` | `{d['truncated_length']}` | "
            f"`{d['has_think_in_content']}` | `{d['has_reasoning_content']}` | `{d['avg_answer_words']}` | "
            f"`{d['avg_latency_sec']}s` | `{tok_s}` |"
        )

    lines.extend(
        [
            "",
            f"- **Standard RAG (Grounding & IDK):** IDK/Từ chối = `{std_a['abstention_idk']}/{total_q}` (`{_fmt_pct(std_a['abstention_idk'], total_q)}`) | "
            f"Trung thực (`Faith ≥ 0.8`) = `{std_a['grounded_faith_ge_0_8']}` | "
            f"Một phần (`0.5–0.8`) = `{std_a['partial_faith_0_5_to_0_8']}` | "
            f"Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) = `{std_a['parametric_leakage_faith_lt_0_5_corr_ge_0_8']}` | "
            f"Ảo giác sai (`Faith < 0.5, Corr < 0.8`) = `{std_a['hallucination_faith_lt_0_5_corr_lt_0_8']}`.",
            f"- **ASTUTE RAG (`P_GEN` + `P_ANS`):** `P_GEN` lọc IDK = `{ast_a['p_gen_filtered_idk']}/{total_q}` (`{_fmt_pct(ast_a['p_gen_filtered_idk'], total_q)}`, TB non-IDK = `{ast_a['p_gen_avg_chars_non_idk']}` ký tự, cắt cụt = `{ast_a['p_gen_truncated']}`) | "
            f"`P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3 → <ANSWER>` = **`{ast_a['p_ans_full_step123_order']}/{total_q}` (`{_fmt_pct(ast_a['p_ans_full_step123_order'], total_q)}`)** | "
            f"Bỏ qua bước chỉ xuất `<ANSWER>` = `{ast_a['p_ans_skipped_steps_only_answer']}` | Cắt cụt = `{ast_a['p_ans_truncated']}`.",
        ]
    )

    if analysis_stats_corr is not None:
        lines.extend(["", "## 5. Phân tích Xung đột Tri thức (`Correctness ≥ 0.8`)", ""])
        lines.append("| Nhóm xung đột (No RAG vs Standard RAG) | Số câu | Tỷ trọng | ASTUTE Đúng | ASTUTE Sai |")
        lines.append("| :--- | :---: | :---: | :---: | :---: |")
        for row in analysis_stats_corr.get("overall_conflict", []):
            lines.append(
                f"| {row['group_key']} | `{row['count']}` | `{row['share']*100:.1f}%` | "
                f"`{row['astute_ok']}` (`{row['astute_ok_pct']*100:.1f}%`) | "
                f"`{row['astute_err']}` (`{row['astute_err_pct']*100:.1f}%`) |"
            )
    elif analysis_stats_em is not None:
        lines.extend(["", "## 5. Phân tích Xung đột Tri thức (`EM == 1`)", ""])
        lines.append("| Nhóm xung đột (No RAG vs Standard RAG) | Số câu | Tỷ trọng | ASTUTE Đúng | ASTUTE Sai |")
        lines.append("| :--- | :---: | :---: | :---: | :---: |")
        for row in analysis_stats_em.get("overall_conflict", []):
            lines.append(
                f"| {row['group_key']} | `{row['count']}` | `{row['share']*100:.1f}%` | "
                f"`{row['astute_ok']}` (`{row['astute_ok_pct']*100:.1f}%`) | "
                f"`{row['astute_err']}` (`{row['astute_err_pct']*100:.1f}%`) |"
            )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 6. Danh mục tệp đầu ra trong thư mục này",
            "",
            "- `README_SUMMARY.md`: Báo cáo tóm tắt toàn bộ đợt chạy.",
            "- `01_run_config_and_prompts.json`: Toàn bộ cấu hình, tham số `temp=0`, nguyên văn prompt + SHA-256, parity check.",
            "- `02_metrics_summary.xlsx`: Bảng Excel tổng hợp 5 sheets (`Overview_Summary`, `Retrieval_Comparison`, `Vs_Gemini_400q`, `Prompt_Compliance_Audit`, `BioASQ_Short_Breakdown`).",
            "- `03_per_question_table.xlsx`: Bảng phẳng 1 dòng/câu hỏi có bộ lọc AutoFilter.",
            "- `fullresult.json` & `basic_metrics.xlsx`: Định dạng chuẩn tương thích 100% với bộ công cụ `eval/` hiện có.",
            "- `traces/`: Dấu vết chi tiết từng lời gọi LLM (`generation_calls.jsonl`), log sự kiện (`run_events.log`), checkpoint (`generation_checkpoint.jsonl`), dữ liệu Judge (`judge_batch/`).",
            "- `analysis/`: Bộ phân tích lỗi chuyên sâu `conflict_analysis.xlsx`, `error_taxonomy.xlsx`, `astute_error_logs.xlsx` (tách riêng `by_correctness_0.8/` và `by_exact_match/`).",
            "",
        ]
    )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


# =============================================================================
# CLI & Luồng thực thi chính
# =============================================================================


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Pipeline benchmark RAG chuyên biệt cho Qwen (mặc định qwen3-14b, 400 câu: "
            "nq + triviaqa + bioasq_short + popqa), tái sử dụng 100% kết quả Retrieval cũ, "
            "chạy 3 chế độ (no_rag, standard_rag, astute_rag) với prompt cố định khớp bản Gemini "
            "và temperature=0.0, lưu đầy đủ dấu vết chạy và tự động đánh giá + xuất báo cáo kèm ngày giờ."
        )
    )
    # --- Giai đoạn & Thư mục ---
    parser.add_argument(
        "--phase",
        default="all",
        choices=["all", "generate", "evaluate"],
        help=(
            "'all': chạy đầy đủ Generation -> Judge -> Báo cáo (mặc định); "
            "'generate': chỉ sinh đáp án + lưu traces/unjudged_results.jsonl; "
            "'evaluate': chạy lại Judge + Báo cáo từ thư mục --resume-dir."
        ),
    )
    parser.add_argument(
        "--output-root",
        default=DEFAULT_OUTPUT_ROOT,
        help=f"Thư mục gốc chứa các thư mục kết quả gắn ngày giờ (mặc định: '{DEFAULT_OUTPUT_ROOT}').",
    )
    parser.add_argument(
        "--run-name",
        default=None,
        help="Tên tùy chọn gắn thêm vào thư mục kết quả (mặc định tự sinh YYYY-MM-DD_HH-MM-SS_<model>_<N>q_temp0).",
    )
    parser.add_argument(
        "--resume-dir",
        default=None,
        help="Đường dẫn tới thư mục run cũ để tiếp tục (resume) phần chưa chạy xong hoặc chạy lại --phase evaluate.",
    )

    # --- Dữ liệu & Tái sử dụng Retrieval ---
    parser.add_argument(
        "--suite",
        default=DEFAULT_SUITE,
        choices=sorted(BENCHMARK_SUITES.keys()),
        help=f"Bộ benchmark (mặc định: '{DEFAULT_SUITE}').",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=DEFAULT_DATASETS,
        help=f"Danh sách dataset (mặc định: {' '.join(DEFAULT_DATASETS)}).",
    )
    parser.add_argument(
        "--retrieval-dir",
        default=DEFAULT_RETRIEVAL_DIR,
        help=f"Thư mục chứa kết quả Retrieval cũ để tái sử dụng (mặc định: '{DEFAULT_RETRIEVAL_DIR}').",
    )
    parser.add_argument(
        "--retriever",
        default=DEFAULT_RETRIEVER,
        choices=list(RETRIEVERS),
        help=f"Phương pháp retrieval sử dụng làm ngữ cảnh (mặc định: '{DEFAULT_RETRIEVER}').",
    )
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K, help="Top-K chunks (mặc định: 5).")
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số câu mỗi dataset (vd: --limit 5 để smoke test nhanh).",
    )

    # --- Cấu hình Model Qwen & Sinh văn bản ---
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Tên model Qwen trên server (mặc định: '{DEFAULT_MODEL}').",
    )
    parser.add_argument(
        "--qwen-base-url",
        default=None,
        help="Ghi đè QWEN_BASE_URL trong .env (vd: https://<url>/v1).",
    )
    parser.add_argument(
        "--qwen-api-key",
        default=None,
        help="Ghi đè QWEN_API_KEY trong .env.",
    )
    parser.add_argument(
        "--modes",
        nargs="+",
        default=list(DEFAULT_MODES),
        choices=list(ALL_SUPPORTED_MODES),
        help="Các chế độ Generation cần chạy (mặc định: no_rag standard_rag astute_rag).",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=DEFAULT_TEMPERATURE,
        help="Nhiệt độ sinh văn bản áp dụng cho TẤT CẢ chế độ (mặc định: 0.0).",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=DEFAULT_CONCURRENCY,
        help=f"Số luồng gửi câu hỏi đồng thời tới Qwen server (mặc định: {DEFAULT_CONCURRENCY}, khuyến nghị 10–16).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP timeout mỗi lời gọi Qwen tính bằng giây (mặc định: {DEFAULT_TIMEOUT}s).",
    )
    parser.add_argument(
        "--max-tokens-default",
        type=int,
        default=DEFAULT_MAX_TOKENS_DEFAULT,
        help=f"max_tokens cho no_rag, standard_rag, astute p_gen (mặc định: {DEFAULT_MAX_TOKENS_DEFAULT}).",
    )
    parser.add_argument(
        "--max-tokens-astute-ans",
        type=int,
        default=DEFAULT_MAX_TOKENS_ASTUTE_ANS,
        help=f"max_tokens cho astute p_ans (mặc định: {DEFAULT_MAX_TOKENS_ASTUTE_ANS}).",
    )
    parser.add_argument(
        "--astute-t",
        type=int,
        default=DEFAULT_ASTUTE_T,
        help=f"Số vòng lặp hợp nhất t của ASTUTE RAG (mặc định: {DEFAULT_ASTUTE_T}).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=4,
        help="Số lần thử lại khi Qwen API gặp lỗi mạng/tạm thời (mặc định: 4).",
    )
    parser.add_argument(
        "--thinking-mode",
        default="server_default",
        choices=["server_default", "off", "on"],
        help=(
            "Điều khiển tham số enable_thinking gửi trong payload: "
            "'server_default' (mặc định — giữ nguyên cấu hình phía server), "
            "'off' (gửi chat_template_kwargs.enable_thinking=False), "
            "'on' (gửi chat_template_kwargs.enable_thinking=True)."
        ),
    )

    # --- Cấu hình Judge & Phân tích ---
    parser.add_argument(
        "--judge-mode",
        default="batch",
        choices=["batch", "realtime", "skip"],
        help=(
            "Phương thức chấm LLM Judge: 'batch' (mặc định — Vertex AI Batch 1 job duy nhất), "
            "'realtime' (chấm trực tuyến Vertex AI), 'skip' (chỉ tính EM)."
        ),
    )
    parser.add_argument(
        "--judge-model",
        default=DEFAULT_JUDGE_MODEL,
        help=f"Model LLM Judge (mặc định: '{DEFAULT_JUDGE_MODEL}', khớp bản Gemini).",
    )
    parser.add_argument(
        "--batch-backend",
        default="vertex_gcs",
        choices=["vertex_gcs", "gemini_api"],
        help="Backend cho Judge Batch (mặc định: 'vertex_gcs').",
    )
    parser.add_argument("--project", default=None, help="GCP Project ID (mặc định lấy từ .env).")
    parser.add_argument("--location", default=None, help="GCP Region (mặc định lấy từ .env).")
    parser.add_argument("--gcs-bucket", default=None, help="GCS Bucket cho Batch Judge (mặc định lấy từ .env).")
    parser.add_argument("--gcs-prefix", default="qwen_benchmark_judge", help="Tiền tố GCS cho Judge Batch.")
    parser.add_argument("--poll-interval", type=float, default=20.0, help="Chu kỳ poll Batch Judge (giây).")
    parser.add_argument("--judge-workers", type=int, default=6, help="Số luồng khi dùng --judge-mode realtime.")
    parser.add_argument(
        "--gemini-ref-old",
        default=DEFAULT_GEMINI_REF_OLD,
        help="File fullresult.json Gemini 19/12 cho NQ/TriviaQA/PopQA (để so sánh).",
    )
    parser.add_argument(
        "--gemini-ref-bioasq-short",
        default=DEFAULT_GEMINI_REF_BIOASQ_SHORT,
        help="File fullresult.json Gemini 20/12 Dense cho BioASQ-Short (để so sánh).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ kiểm tra prompt, tái sử dụng retrieval và parity với Gemini — KHÔNG gọi Qwen hay Judge API.",
    )
    return parser.parse_args(argv)


def _resolve_run_dir(args: argparse.Namespace, total_questions: int) -> Path:
    if args.resume_dir:
        return Path(args.resume_dir)
    ts_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    model_tok = _sanitize_folder_token(args.model)
    temp_tok = f"temp{int(args.temperature)}" if float(args.temperature).is_integer() else f"temp{args.temperature}"
    suffix = f"_{_sanitize_folder_token(args.run_name)}" if args.run_name else ""
    folder_name = f"{ts_str}_{model_tok}_{total_questions}q_{temp_tok}{suffix}"
    return Path(args.output_root) / folder_name


def _build_extra_body(thinking_mode: str) -> dict[str, Any] | None:
    if thinking_mode == "off":
        return {"chat_template_kwargs": {"enable_thinking": False}}
    if thinking_mode == "on":
        return {"chat_template_kwargs": {"enable_thinking": True}}
    return None


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    modes = tuple(dict.fromkeys(args.modes))
    datasets = list(dict.fromkeys(args.datasets))
    t_wall_start = time.perf_counter()
    started_local = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    started_utc = datetime.now(timezone.utc).isoformat()

    logger = RunLogger()

    # 1. Kiểm chứng Prompt cố định + yêu cầu IDK
    prompt_snapshot = verify_and_snapshot_prompts(args.temperature)
    logger.log("==================== [QWEN RAG BENCHMARK PIPELINE] ====================")
    logger.log(
        f"  Datasets: {datasets} | Modes: {list(modes)} | Model: {args.model} | "
        f"temp={args.temperature} | concurrency={args.concurrency}"
    )
    logger.log(
        f"  Prompt SHA-256 (khớp generation/generation_client.py): "
        f"no_rag={prompt_snapshot['sha256']['no_rag'][:10]} | "
        f"std_rag={prompt_snapshot['sha256']['standard_rag'][:10]} | "
        f"astute_gen={prompt_snapshot['sha256']['astute_p_gen'][:10]} | "
        f"astute_ans={prompt_snapshot['sha256']['astute_p_ans'][:10]}"
    )

    # 2. Tái sử dụng 100% Retrieval từ thí nghiệm trước
    bundles, reused_meta = load_reused_retrieval_bundles(
        suite=args.suite,
        datasets=datasets,
        retrieval_dir=Path(args.retrieval_dir),
        retriever_name=args.retriever,
        top_k=args.top_k,
        limit=args.limit,
        logger=logger,
    )

    gemini_ref = load_gemini_400q_reference(
        datasets=datasets,
        ref_old_path=Path(args.gemini_ref_old),
        ref_bioasq_short_path=Path(args.gemini_ref_bioasq_short),
    )
    parity_info = check_retrieval_parity_with_gemini(bundles, gemini_ref)
    logger.log(
        f"  [Parity Check vs Gemini] matched={parity_info['matched']}/{parity_info['checked']} "
        f"(mismatched={parity_info['mismatched']}, status={parity_info['status']})"
    )

    if args.dry_run:
        est_gen_calls = len(bundles) * (
            int("no_rag" in modes)
            + int("standard_rag" in modes)
            + (1 + args.astute_t if "astute_rag" in modes else 0)
        )
        est_judge_calls = len(bundles) * len(modes) if args.judge_mode != "skip" else 0
        logger.log(
            f"\n[DRY-RUN THÀNH CÔNG]\n"
            f"  - Tổng câu hỏi: {len(bundles)} ({', '.join(f'{ds}={sum(1 for b in bundles if b.dataset == ds)}' for ds in datasets)})\n"
            f"  - Tái sử dụng Retrieval: {args.retrieval_dir} (method={args.retriever}, 0 API calls)\n"
            f"  - Standard RAG prompt yêu cầu IDK: {prompt_snapshot['standard_rag_requires_idk']}\n"
            f"  - Dự kiến lời gọi Qwen Generation: {est_gen_calls} calls (temp={args.temperature}, concurrency={args.concurrency})\n"
            f"  - Dự kiến lời gọi LLM Judge ({args.judge_mode}): {est_judge_calls} calls ({args.judge_model})\n"
            f"  - Thư mục output dự kiến: {_resolve_run_dir(args, len(bundles))}"
        )
        return 0

    extra_body = _build_extra_body(args.thinking_mode)
    resolved_model = args.model
    preflight_info: dict[str, Any] = {}

    # 3. Kiểm tra Qwen server trước khi tạo thư mục output mới (tránh tạo thư mục rỗng nếu server offline)
    if args.phase in ("all", "generate"):
        resolved_model, preflight_info = preflight_qwen_server(
            base_url=args.qwen_base_url,
            api_key=args.qwen_api_key,
            requested_model=args.model,
            temperature=args.temperature,
            timeout=args.timeout,
            logger=logger,
            extra_body=extra_body,
        )

    # 4. Khởi tạo thư mục output kèm ngày giờ (hoặc resume)
    run_dir = _resolve_run_dir(args, len(bundles))
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "traces").mkdir(parents=True, exist_ok=True)
    logger.bind_file(run_dir / "traces" / "run_events.log")
    logger.log(f"  [Output Dir] '{run_dir.resolve()}'")

    # Lưu bản sao metadata retrieval tái sử dụng
    (run_dir / "traces" / "reused_retrieval_summary.json").write_text(
        json.dumps(reused_meta, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Signal handler để dừng an toàn không mất checkpoint
    stop_event = threading.Event()

    def _handle_sig(signum, _frame):
        logger.log(f"\n[SIGNAL {signum}] Đang dừng an toàn sau khi hoàn tất các request đang chạy...")
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_sig)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_sig)

    # 5. Stage 2: Generation (nếu phase là 'all' hoặc 'generate')
    unjudged_path = run_dir / "traces" / "unjudged_results.jsonl"
    if args.phase in ("all", "generate"):

        # Lưu config & prompt snapshot ngay trước khi chạy Generation
        config_snapshot = {
            "run_started_local": started_local,
            "run_started_utc": started_utc,
            "pipeline": "run_qwen_rag_benchmark.py",
            "output_dir": str(run_dir),
            "datasets": datasets,
            "modes": list(modes),
            "model_requested": args.model,
            "model_resolved": resolved_model,
            "temperature": args.temperature,
            "concurrency": args.concurrency,
            "timeout_sec": args.timeout,
            "max_tokens_default": args.max_tokens_default,
            "max_tokens_astute_ans": args.max_tokens_astute_ans,
            "astute_t": args.astute_t,
            "thinking_mode": args.thinking_mode,
            "preflight": preflight_info,
            "retrieval_reused": {
                "source_dir": str(args.retrieval_dir),
                "retriever": args.retriever,
                "top_k": args.top_k,
                "total_questions": len(bundles),
            },
            "gemini_retrieval_parity": parity_info,
            "prompts": prompt_snapshot,
        }
        (run_dir / "01_run_config_and_prompts.json").write_text(
            json.dumps(config_snapshot, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        unjudged_records, gen_completed = run_qwen_generation(
            bundles=bundles,
            modes=modes,
            model_name=resolved_model,
            base_url=args.qwen_base_url,
            api_key=args.qwen_api_key,
            temperature=args.temperature,
            max_tokens_default=args.max_tokens_default,
            max_tokens_astute_ans=args.max_tokens_astute_ans,
            astute_t=args.astute_t,
            concurrency=args.concurrency,
            timeout=args.timeout,
            max_retries=args.max_retries,
            extra_body=extra_body,
            run_dir=run_dir,
            stop_event=stop_event,
            logger=logger,
        )
        if not gen_completed:
            logger.log(
                f"\n[TẠM DỪNG] Generation chưa xong 100%. Chạy lại với:\n"
                f"  python -u run_qwen_rag_benchmark.py --resume-dir \"{run_dir}\" --model {args.model}"
            )
            return 2
        if args.phase == "generate":
            logger.log(
                f"\n[HOÀN TẤT PHASE GENERATE] Để chấm điểm & xuất báo cáo, chạy:\n"
                f"  python -u run_qwen_rag_benchmark.py --phase evaluate --resume-dir \"{run_dir}\""
            )
            return 0
    else:
        # phase == "evaluate"
        if not unjudged_path.is_file():
            raise FileNotFoundError(
                f"Không tìm thấy '{unjudged_path}'. Hãy chạy generation trước hoặc kiểm tra --resume-dir."
            )
        unjudged_records = load_jsonl(unjudged_path)
        cfg_path = run_dir / "01_run_config_and_prompts.json"
        if cfg_path.is_file():
            saved_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            resolved_model = str(saved_cfg.get("model_resolved") or args.model)
            preflight_info = saved_cfg.get("preflight") or {}
        elif unjudged_records:
            resolved_model = str(unjudged_records[0].get("model") or args.model)

    # 5. Stage 3: LLM Judge
    judge_results, judge_meta = run_judge_stage(
        records=unjudged_records,
        modes=modes,
        judge_mode=args.judge_mode,
        judge_model=args.judge_model,
        batch_backend=args.batch_backend,
        project=args.project,
        location=args.location,
        gcs_bucket=args.gcs_bucket,
        gcs_prefix=args.gcs_prefix,
        poll_interval=args.poll_interval,
        judge_workers=args.judge_workers,
        run_dir=run_dir,
        stop_event=stop_event,
        logger=logger,
    )

    gen_summary, final_records = apply_judge_results(
        records=unjudged_records,
        datasets=datasets,
        modes=modes,
        judge_results=judge_results,
    )

    # 6. Stage 4: Xuất fullresult.json, basic_metrics.xlsx, Compliance Audit, Excel tổng hợp & Offline Analysis
    compliance = compute_prompt_compliance_audit(final_records, modes=modes)
    finished_local = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_wall_min = (time.perf_counter() - t_wall_start) / 60.0

    run_meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_started_local": started_local,
        "run_finished_local": finished_local,
        "total_wall_minutes": round(total_wall_min, 2),
        "pipeline": "run_qwen_rag_benchmark.py",
        "suite": args.suite,
        "datasets": datasets,
        "modes": list(modes),
        "model_requested": args.model,
        "model_resolved": resolved_model,
        "temperature": args.temperature,
        "concurrency": args.concurrency,
        "top_k": args.top_k,
        "astute_t": args.astute_t,
        "selected_retriever": args.retriever,
        "retrieval_reused_from": str(args.retrieval_dir),
        "gemini_retrieval_parity": parity_info,
        "judge": judge_meta,
        "prompt_sha256": prompt_snapshot["sha256"],
        "preflight": preflight_info,
    }

    full_result = {
        "metadata": run_meta,
        "retrieval_summary": reused_meta["retrieval_summary"],
        "overall_retrieval_summary": reused_meta["overall_retrieval_summary"],
        "generation_summary": gen_summary,
        "prompt_compliance_audit": compliance,
        "results": final_records,
    }

    # Xuất fullresult.json + basic_metrics.xlsx (tương thích 100% eval/reporter.py)
    std_paths, console_summary = export_evaluation_outputs(
        output_dir=run_dir,
        full_result=full_result,
        datasets=datasets,
        retrieval_summary=reused_meta["retrieval_summary"],
        generation_summary=gen_summary,
        retriever_keys=RETRIEVERS,
        mode_keys=modes,
    )

    # Cập nhật lại 01_run_config_and_prompts.json kèm kết quả Judge & thời gian hoàn tất
    final_config_payload = {
        **run_meta,
        "prompts": prompt_snapshot,
    }
    (run_dir / "01_run_config_and_prompts.json").write_text(
        json.dumps(final_config_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Xuất 02_metrics_summary.xlsx & 03_per_question_table.xlsx
    summary_xlsx = export_summary_workbook(
        output_path=run_dir / "02_metrics_summary.xlsx",
        model_name=resolved_model,
        datasets=datasets,
        modes=modes,
        reused_meta=reused_meta,
        final_records=final_records,
        compliance=compliance,
        gemini_ref=gemini_ref,
    )
    per_q_xlsx = export_per_question_table(
        output_path=run_dir / "03_per_question_table.xlsx",
        final_records=final_records,
        modes=modes,
    )

    # Chạy Offline Error & Conflict Analysis (eval/analyze_results.py)
    analysis_stats_corr: dict[str, Any] | None = None
    analysis_stats_em: dict[str, Any] | None = None
    if {"no_rag", "standard_rag", "astute_rag"}.issubset(set(modes)):
        em_dir = run_dir / "analysis" / "by_exact_match"
        _, analysis_stats_em, _ = run_offline_analysis(
            input_json=std_paths["fullresult"],
            output_dir=em_dir,
            correct_metric="em",
            threshold=0.8,
        )
        logger.log(f"  [Analysis EM == 1] Đã xuất 3 file Excel tại '{em_dir}'")

        if judge_results is not None:
            corr_dir = run_dir / "analysis" / "by_correctness_0.8"
            _, analysis_stats_corr, _ = run_offline_analysis(
                input_json=std_paths["fullresult"],
                output_dir=corr_dir,
                correct_metric="correctness",
                threshold=0.8,
            )
            logger.log(f"  [Analysis Correctness >= 0.8] Đã xuất 3 file Excel tại '{corr_dir}'")

    # Xuất README_SUMMARY.md dễ đọc
    readme_md = write_markdown_summary(
        output_path=run_dir / "README_SUMMARY.md",
        run_meta=run_meta,
        datasets=datasets,
        modes=modes,
        reused_meta=reused_meta,
        final_records=final_records,
        compliance=compliance,
        gemini_ref=gemini_ref,
        analysis_stats_corr=analysis_stats_corr,
        analysis_stats_em=analysis_stats_em,
    )

    logger.log("\n" + console_summary)
    logger.log(
        f"\n==================== [HOÀN TẤT BENCHMARK TRONG {total_wall_min:.1f} PHÚT] ====================\n"
        f"  Thư mục kết quả : {run_dir.resolve()}\n"
        f"  - Báo cáo MD    : {readme_md}\n"
        f"  - Tổng hợp XLSX : {summary_xlsx}\n"
        f"  - Bảng từng câu : {per_q_xlsx}\n"
        f"  - Full JSON     : {std_paths['fullresult']}\n"
        f"  - Basic XLSX    : {std_paths['basic_metrics']}\n"
        f"  - Dấu vết chạy  : {run_dir / 'traces'}\n"
        f"  - Phân tích lỗi : {run_dir / 'analysis'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

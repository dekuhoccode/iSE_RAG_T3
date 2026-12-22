from __future__ import annotations

import argparse
import json
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ai_client import (
    BatchItemResult,
    BatchRequestItem,
    GeminiBatchClient,
    QwenAIClient,
    RateLimitConfig,
    configure_global_vertex_limiter,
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
from eval.reporter import (
    GENERATION_MODE_LABELS,
    build_console_summary,
    save_basic_metrics_excel,
    save_full_result,
)
from generation.generation_client import (
    ASTUTE_P_ANS,
    ASTUTE_P_GEN,
    NO_RAG_PROMPT,
)
from indexing import IndexStore
from retrieval.retrieval_client import SCORE_SCALE_NORMALIZED
from run_wiki18_batch import (
    _call_qwen_with_retry,
    _load_batch_state,
    _save_batch_state,
    _write_unjudged_jsonl,
    build_astute_initial_context,
    build_judge_prompt,
    build_standard_rag_prompt,
    execute_or_resume_wave,
    make_combined_judge_key,
    make_req_key,
    parse_judge_raw_output,
)
from run_wiki18_pipeline import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_INDEX_ROOT,
    DEFAULT_SUITE,
    DEFAULT_VERTEX_JUDGE_MODEL,
    TitleAwareFastRetriever,
    append_jsonl_checkpoint,
    format_ground_truth_with_aliases,
    load_jsonl_checkpoint,
)
from schema import Chunk, EvalSample, RetrievedChunk, format_chunk_text_with_title

GOLD_MODES: tuple[str, ...] = ("no_rag", "standard_rag", "astute_rag")
GOLD_RETRIEVER_NAME = "oracle_gold"
DEFAULT_GOLD_DATASETS: list[str] = ["nq", "bioasq_short", "popqa", "triviaqa"]
DEFAULT_GOLD_GEMINI_OUTPUT_DIR = "outputs_wiki18_gold/gemini_batch"
DEFAULT_GOLD_QWEN_OUTPUT_DIR = "outputs_wiki18_gold/qwen"
DEFAULT_GOLD_SHARED_ROOT = "outputs_wiki18_gold"
DEFAULT_REUSE_GEMINI_PATH = "outputs_wiki18_v2/gemini_batch/fullresult.json"
DEFAULT_REUSE_QWEN_PATH = "outputs_wiki18_v2/qwen/fullresult.json"

_YESNO_VALUES: frozenset[str] = frozenset({"yes", "no"})
_PRINT_LOCK = threading.Lock()


def log(message: str) -> None:
    """In log an toàn đa luồng, tự flush ngay lập tức."""
    with _PRINT_LOCK:
        print(message, flush=True)


@dataclass
class GoldQuestionBundle:
    """Ngữ cảnh Oracle Gold (0 distractor) đã chuẩn hóa cho 1 câu hỏi có TargetDocIds."""

    dataset: str
    sample: EvalSample
    is_yesno: bool
    gold_pool_size: int
    selection_strategy: str
    formatted_chunks: list[dict[str, Any]]
    has_gold_doc: bool
    has_literal_answer: bool
    has_gold_chunk: bool
    ret_info: dict[str, Any]
    standard_context: str
    astute_context: list[str]
    retrieval_source: str
    judge_gt: str


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Thử nghiệm Oracle Golden-Doc Context (outputs_wiki18_gold) trên các câu có TargetDocIds: "
            "bỏ answer_refinement, tái sử dụng no_rag + astute_gen từ outputs_wiki18_v2 để tách bạch "
            "nhiễu truy xuất vs xung đột tri thức và tiết kiệm tối đa token/credit."
        )
    )
    parser.add_argument(
        "--phase",
        default="all",
        choices=["generate", "judge", "all"],
        help="Giai đoạn cần chạy: 'generate', 'judge', hoặc 'all' (mặc định: all).",
    )
    parser.add_argument(
        "--branches",
        nargs="+",
        default=["gemini", "qwen"],
        choices=["gemini", "qwen"],
        help="Các nhánh model cần chạy (mặc định: gemini qwen).",
    )
    parser.add_argument(
        "--suite",
        default=DEFAULT_SUITE,
        choices=sorted(BENCHMARK_SUITES.keys()),
        help=f"Bộ benchmark sử dụng (mặc định: {DEFAULT_SUITE}).",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=DEFAULT_GOLD_DATASETS,
        help="Danh sách dataset (mặc định: nq bioasq_short popqa triviaqa).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số câu hỏi mỗi dataset trước khi lọc (dùng cho smoke test).",
    )
    parser.add_argument(
        "--max-k",
        type=int,
        default=5,
        help="Số lượng golden chunk tối đa mỗi câu (mặc định: 5; đặt <= 0 để lấy hết).",
    )
    parser.add_argument(
        "--batch-backend",
        default="gemini_api",
        choices=["vertex_gcs", "gemini_api"],
        help="Backend Batch Inference (mặc định: gemini_api).",
    )
    parser.add_argument("--project", default=None, help="GCP Project ID (nếu dùng vertex_gcs).")
    parser.add_argument("--location", default=None, help="GCP Region (nếu dùng vertex_gcs).")
    parser.add_argument("--gcs-bucket", default=None, help="GCS bucket (nếu dùng vertex_gcs).")
    parser.add_argument("--gcs-prefix", default="wiki18_gold", help="Tiền tố GCS (nếu dùng vertex_gcs).")

    parser.add_argument(
        "--model",
        default=DEFAULT_GEMINI_MODEL,
        help=f"Tên model nhánh Gemini (mặc định: {DEFAULT_GEMINI_MODEL}).",
    )
    parser.add_argument(
        "--qwen-model",
        default=QwenAIClient.DEFAULT_MODEL,
        help=f"Tên model nhánh Qwen (mặc định: {QwenAIClient.DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--judge-model",
        default=DEFAULT_VERTEX_JUDGE_MODEL,
        help=f"Tên model Judge (mặc định: {DEFAULT_VERTEX_JUDGE_MODEL}).",
    )
    parser.add_argument(
        "--index-root",
        default=DEFAULT_INDEX_ROOT,
        help=f"Thư mục gốc IndexStore có sẵn (mặc định: '{DEFAULT_INDEX_ROOT}').",
    )
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_GOLD_GEMINI_OUTPUT_DIR,
        help=f"Thư mục output nhánh Gemini (mặc định: '{DEFAULT_GOLD_GEMINI_OUTPUT_DIR}').",
    )
    parser.add_argument(
        "--qwen-output-dir",
        default=DEFAULT_GOLD_QWEN_OUTPUT_DIR,
        help=f"Thư mục output nhánh Qwen (mặc định: '{DEFAULT_GOLD_QWEN_OUTPUT_DIR}').",
    )
    parser.add_argument(
        "--shared-root",
        default=DEFAULT_GOLD_SHARED_ROOT,
        help=f"Thư mục gốc lưu shared_retrieval_summary.json & judge_batch/ (mặc định: '{DEFAULT_GOLD_SHARED_ROOT}').",
    )
    parser.add_argument(
        "--reuse-gemini",
        default=DEFAULT_REUSE_GEMINI_PATH,
        help=f"Đường dẫn fullresult.json cũ để tái sử dụng no_rag + astute_gen cho Gemini (mặc định: '{DEFAULT_REUSE_GEMINI_PATH}').",
    )
    parser.add_argument(
        "--reuse-qwen",
        default=DEFAULT_REUSE_QWEN_PATH,
        help=f"Đường dẫn fullresult.json cũ để tái sử dụng no_rag + astute_gen cho Qwen (mặc định: '{DEFAULT_REUSE_QWEN_PATH}').",
    )
    parser.add_argument(
        "--no-reuse",
        action="store_true",
        help="Tắt tái sử dụng no_rag + astute_gen (chạy mới hoàn toàn cả 3 chế độ).",
    )
    parser.add_argument(
        "--qwen-workers",
        type=int,
        default=1,
        help="Số luồng gọi Qwen self-hosted (mặc định: 1).",
    )
    parser.add_argument(
        "--qwen-timeout",
        type=float,
        default=180.0,
        help="HTTP timeout (giây) cho Qwen self-hosted (mặc định: 180s).",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=30.0,
        help="Chu kỳ poll trạng thái Batch Job (mặc định: 30s).",
    )
    parser.add_argument(
        "--no-wait",
        action="store_true",
        help="Submit/check Batch Job rồi thoát ngay không đợi hoàn tất.",
    )
    parser.add_argument(
        "--skip-judge",
        action="store_true",
        help="Bỏ qua bước Judge (chỉ giữ EM và điểm reused no_rag nếu có).",
    )
    parser.add_argument(
        "--run-analysis",
        action="store_true",
        help="Tự động chạy eval/analyze_results.py cho mỗi nhánh sau pha Judge.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ kiểm tra dữ liệu, lọc golden chunks, reuse map và dự toán request (0 API calls).",
    )
    parser.add_argument(
        "--fresh-batch",
        action="store_true",
        help="Xóa batch_state.json và unjudged_results.jsonl cũ của nhánh Gemini để chạy lại.",
    )
    parser.add_argument(
        "--fresh-qwen",
        action="store_true",
        help="Xóa unjudged_results.jsonl cũ của nhánh Qwen để chạy lại.",
    )
    parser.add_argument(
        "--reset-wave",
        default=None,
        help="Xóa trạng thái 1 wave cụ thể (vd: wave1_gold_gen, wave_gold_judge_combined).",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Số lần thử lại cho mỗi lời gọi Qwen khi gặp lỗi tạm thời (mặc định: 3).",
    )
    return parser.parse_args(argv)


# ---------------------------------------------------------------------------
# Oracle Gold Chunk Selection (Cách 1: answer-bearing priority for non-yesno)
# ---------------------------------------------------------------------------

def select_oracle_gold_chunks(
    sample: EvalSample,
    chunks_by_doc: dict[str, list[Chunk]],
    max_k: int = 5,
) -> tuple[list[RetrievedChunk], int, str]:
    """Chọn tối đa ``max_k`` golden chunks strictly từ ``TargetDocIds`` (0 distractor, 0 API calls).

    - Non-yesno: xếp hạng toàn bộ ``gold_pool`` bằng BM25 title-aware, tách 2 nhóm
      ``answer_bearing`` (chứa đáp án/alias theo chuẩn ``calc_chunk_contains_answer``)
      và ``other_gold``, giữ nguyên thứ tự BM25 trong từng nhóm rồi lấy ``(answer_bearing + other_gold)[:max_k]``.
    - Yes/No: xếp hạng ``gold_pool`` bằng BM25 title-aware thuần túy và lấy top ``max_k``
      để tránh thiên vị từ dừng ``"yes"``/``"no"``.

    Returns:
        ``(selected_chunks, gold_pool_size, selection_strategy)``
    """
    unique_target_ids = list(dict.fromkeys(sample.relevant_doc_ids))
    if not unique_target_ids:
        return [], 0, "empty_targets"

    gold_pool: list[Chunk] = []
    for doc_id in unique_target_ids:
        gold_pool.extend(chunks_by_doc.get(doc_id, []))

    if not gold_pool:
        return [], 0, "empty_pool"

    retriever = TitleAwareFastRetriever(chunks=gold_pool)
    ranked = retriever.bm25_retrieve_top_k(sample.question, top_k=len(gold_pool))

    is_yesno = sample.ground_truth.strip().lower() in _YESNO_VALUES
    cap = len(ranked) if max_k <= 0 else max_k

    if len(ranked) <= cap:
        return ranked, len(gold_pool), "all_gold_fit"

    if is_yesno:
        return ranked[:cap], len(gold_pool), "bm25_top_k_yesno"

    answer_bearing: list[RetrievedChunk] = []
    other_gold: list[RetrievedChunk] = []
    for ch in ranked:
        has_ans = bool(
            calc_chunk_contains_answer(
                text=str(ch["text"]),
                ground_truth=sample.ground_truth,
                aliases=sample.aliases,
                title=str(ch.get("title") or ""),
            )
        )
        if has_ans:
            answer_bearing.append(ch)
        else:
            other_gold.append(ch)

    selected = (answer_bearing + other_gold)[:cap]
    return selected, len(gold_pool), "answer_priority_bm25_top_k"


def prepare_oracle_gold_datasets(
    datasets: list[str],
    suite: str,
    index_root: str | Path,
    max_k: int = 5,
    limit: int | None = None,
) -> tuple[list[GoldQuestionBundle], dict[str, dict[str, dict[str, float | int]]], dict[str, Any]]:
    """Nạp corpus + lọc strictly câu có ``TargetDocIds`` và tạo danh sách ``GoldQuestionBundle``."""
    bundles: list[GoldQuestionBundle] = []
    retrieval_summary: dict[str, dict[str, dict[str, float | int]]] = {}
    filtered_out_by_ds: dict[str, list[str]] = {}
    dataset_stats: dict[str, dict[str, Any]] = {}

    for ds in datasets:
        cfg = get_dataset_config(ds, suite=suite)
        all_samples = load_test_samples(cfg["eval_path"], max_samples=limit)
        index_dir = Path(index_root) / ds
        store = IndexStore(index_dir=str(index_dir))
        if store.chunk_path.is_file():
            chunks = store.load_chunks()
        else:
            chunks = load_chunks(index_dir=str(index_dir), corpus_dir=cfg["corpus_dir"])

        chunks_by_doc: dict[str, list[Chunk]] = {}
        for c in chunks:
            chunks_by_doc.setdefault(c.doc_id, []).append(c)

        filtered_out: list[str] = []
        hits: list[float] = []
        precs: list[float] = []
        recs: list[float] = []
        lit_hits: list[float] = []
        kept_chunks_counts: list[int] = []
        pool_sizes: list[int] = []
        strategy_counts: dict[str, int] = {}
        yesno_count = 0
        non_yesno_count = 0
        non_yesno_lit_hits = 0

        for sample in all_samples:
            if not sample.relevant_doc_ids:
                filtered_out.append(sample.question_id)
                continue

            selected, pool_size, strategy = select_oracle_gold_chunks(
                sample=sample,
                chunks_by_doc=chunks_by_doc,
                max_k=max_k,
            )
            if not selected:
                filtered_out.append(sample.question_id)
                continue

            is_yesno = sample.ground_truth.strip().lower() in _YESNO_VALUES
            if is_yesno:
                yesno_count += 1
            else:
                non_yesno_count += 1

            target_set = set(sample.relevant_doc_ids)
            retrieved_doc_ids = [c["doc_id"] for c in selected]
            # Chốt an toàn: tuyệt đối 0 distractor
            for did in retrieved_doc_ids:
                if did not in target_set:
                    raise RuntimeError(
                        f"Phát hiện distractor doc_id '{did}' trong Oracle Gold cho ({ds}, {sample.question_id})!"
                    )

            metrics = calc_retrieval_metrics(retrieved_doc_ids, sample.relevant_doc_ids)
            formatted_chunks: list[dict[str, Any]] = []
            titled_passages: list[str] = []
            judge_sources: list[str] = []

            for rank, c in enumerate(selected, start=1):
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

            has_lit_ans = any(ch["contains_answer"] for ch in formatted_chunks)
            if not is_yesno and has_lit_ans:
                non_yesno_lit_hits += 1

            h = float(metrics["hit_rate"])
            p = float(metrics["precision"])
            r = float(metrics["recall"])
            hits.append(h)
            precs.append(p)
            recs.append(r)
            lit_hits.append(1.0 if has_lit_ans else 0.0)
            kept_chunks_counts.append(len(formatted_chunks))
            pool_sizes.append(pool_size)
            strategy_counts[strategy] = strategy_counts.get(strategy, 0) + 1

            bundles.append(
                GoldQuestionBundle(
                    dataset=ds,
                    sample=sample,
                    is_yesno=is_yesno,
                    gold_pool_size=pool_size,
                    selection_strategy=strategy,
                    formatted_chunks=formatted_chunks,
                    has_gold_doc=True,
                    has_literal_answer=has_lit_ans,
                    # Đặt has_gold_chunk=True để eval/analyze_results.py không phân nhầm
                    # câu BioASQ yes/no (không có literal "yes"/"no") vào ERR_04_Dual_Knowledge_Gap.
                    has_gold_chunk=True,
                    ret_info={
                        "hit": bool(metrics["hit_rate"]),
                        "precision": p,
                        "recall": r,
                        "retrieved_doc_ids": retrieved_doc_ids,
                    },
                    standard_context="\n\n".join(titled_passages),
                    astute_context=titled_passages,
                    retrieval_source="\n\n".join(judge_sources),
                    judge_gt=format_ground_truth_with_aliases(sample.ground_truth, sample.aliases),
                )
            )

        n_kept = len(hits)
        denom = n_kept or 1
        retrieval_summary[ds] = {
            GOLD_RETRIEVER_NAME: {
                "hit_rate": sum(hits) / denom,
                "precision": sum(precs) / denom,
                "recall": sum(recs) / denom,
                "hit_rate_labeled": sum(hits) / denom,
                "precision_labeled": sum(precs) / denom,
                "recall_labeled": sum(recs) / denom,
                "labeled_count": n_kept,
                "total_original": len(all_samples),
                "filtered_out_count": len(filtered_out),
                "literal_answer_rate": sum(lit_hits) / denom,
                "avg_selected_chunks": sum(kept_chunks_counts) / denom,
                "avg_gold_pool_chunks": sum(pool_sizes) / denom,
            }
        }
        filtered_out_by_ds[ds] = filtered_out
        dataset_stats[ds] = {
            "display_name": cfg["display_name"],
            "total_original": len(all_samples),
            "kept_count": n_kept,
            "filtered_out_count": len(filtered_out),
            "yesno_count": yesno_count,
            "non_yesno_count": non_yesno_count,
            "non_yesno_literal_answer_hits": non_yesno_lit_hits,
            "literal_answer_hits": int(sum(lit_hits)),
            "avg_selected_chunks": round(sum(kept_chunks_counts) / denom, 3),
            "avg_gold_pool_chunks": round(sum(pool_sizes) / denom, 3),
            "strategy_counts": strategy_counts,
        }

    n_ds = len(datasets) or 1
    overall_ret_summary = {
        GOLD_RETRIEVER_NAME: {
            metric: sum(float(retrieval_summary[ds][GOLD_RETRIEVER_NAME][metric]) for ds in datasets) / n_ds
            for metric in (
                "hit_rate",
                "precision",
                "recall",
                "hit_rate_labeled",
                "precision_labeled",
                "recall_labeled",
                "literal_answer_rate",
            )
        }
    }

    meta = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "suite": suite,
        "datasets": datasets,
        "context_mode": GOLD_RETRIEVER_NAME,
        "max_k": max_k,
        "selected_overall_retriever": GOLD_RETRIEVER_NAME,
        "labeled_counts": {ds: dataset_stats[ds]["kept_count"] for ds in datasets},
        "dataset_stats": dataset_stats,
        "filtered_out_question_ids": filtered_out_by_ds,
        "overall_retrieval_summary": overall_ret_summary,
        "retrieval_summary": retrieval_summary,
    }
    return bundles, retrieval_summary, meta


# ---------------------------------------------------------------------------
# Baseline Reuse Loader (no_rag + astute_gen internal_passage)
# ---------------------------------------------------------------------------

def load_baseline_reuse_map(fullresult_path: Path | None) -> dict[tuple[str, str], dict[str, Any]]:
    """Đọc ``no_rag`` (kèm điểm Judge) và ``astute_rag.internal_passage`` từ ``fullresult.json`` cũ."""
    if fullresult_path is None:
        return {}
    if not fullresult_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file reuse baseline: '{fullresult_path}'")

    data = json.loads(fullresult_path.read_text(encoding="utf-8"))
    meta = data.get("metadata") or {}
    source_model = str(meta.get("model") or "")
    source_judge = str(meta.get("judge_model") or "")
    reuse_map: dict[tuple[str, str], dict[str, Any]] = {}

    for rec in data.get("results") or []:
        ds = str(rec.get("dataset") or "").strip().lower()
        qid = str(rec.get("question_id") or "").strip()
        preds = rec.get("predictions") or {}
        if not ds or not qid:
            continue
        no_rag = preds.get("no_rag") or {}
        astute = preds.get("astute_rag") or {}
        if "no_rag" in preds and "internal_passage" in astute:
            reuse_map[(ds, qid)] = {
                "no_rag": {
                    "answer": str(no_rag.get("answer") or ""),
                    "raw_output": str(no_rag.get("raw_output") or ""),
                    "metrics": dict(no_rag.get("metrics") or {}),
                    "judge_reasons": str(no_rag.get("judge_reasons") or ""),
                },
                "internal_passage": str(astute.get("internal_passage") or ""),
                "source_model": source_model,
                "source_judge_model": source_judge,
                "source_path": str(fullresult_path),
            }
    return reuse_map


def _make_reused_no_rag_entry(sample: EvalSample, reused_item: dict[str, Any]) -> dict[str, Any]:
    nr = reused_item["no_rag"]
    metrics_raw = nr.get("metrics") or {}
    em_val = metrics_raw.get("em")
    if em_val is None:
        em_val = float(calc_exact_match(str(nr.get("answer") or ""), sample.ground_truth, sample.aliases))
    corr_val = metrics_raw.get("correctness")
    judge_reused = corr_val is not None
    return {
        "answer": str(nr.get("answer") or ""),
        "ok": True,
        "error": "",
        "reused_from_baseline": True,
        "judge_reused": judge_reused,
        "metrics": {
            "em": float(em_val),
            "faithfulness": None,
            "correctness": None if corr_val is None else float(corr_val),
        },
        "judge_reasons": str(nr.get("judge_reasons") or ("Pending batch judge" if not judge_reused else "")),
        "raw_output": str(nr.get("raw_output") or ""),
    }


def _make_fresh_pred_entry(
    sample: EvalSample,
    mode_key: str,
    answer: str,
    raw_output: str,
    ok: bool,
    error: str = "",
    internal_passage: str | None = None,
    internal_passage_reused: bool = False,
) -> dict[str, Any]:
    em_score = float(calc_exact_match(answer, sample.ground_truth, sample.aliases) if ok else 0)
    entry: dict[str, Any] = {
        "answer": answer,
        "ok": ok,
        "error": error,
        "reused_from_baseline": False,
        "judge_reused": False,
        "metrics": {
            "em": em_score,
            "faithfulness": None,
            "correctness": None,
        },
        "judge_reasons": "Pending batch judge" if ok else f"Lỗi Generation ({mode_key}): {error}",
        "raw_output": raw_output,
    }
    if mode_key == "astute_rag":
        entry["internal_passage"] = internal_passage if internal_passage is not None else "I don't know"
        entry["internal_passage_reused"] = internal_passage_reused
    return entry


def build_gold_unjudged_record(
    branch_name: str,
    model_name: str,
    bundle: GoldQuestionBundle,
    preds_block: dict[str, dict[str, Any]],
    args: argparse.Namespace,
    reuse_source_path: str = "",
) -> dict[str, Any]:
    sample = bundle.sample
    return {
        "branch": branch_name,
        "model": model_name,
        "dataset": bundle.dataset,
        "suite": args.suite,
        "question_id": sample.question_id,
        "question": sample.question,
        "top_k": args.max_k,
        "max_k": args.max_k,
        "astute_t": 1,
        "title_aware": True,
        "context_mode": GOLD_RETRIEVER_NAME,
        "modes": list(GOLD_MODES),
        "reuse_source": reuse_source_path,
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
            "retriever_name": GOLD_RETRIEVER_NAME,
            "score_scale": SCORE_SCALE_NORMALIZED,
            "hit": bundle.ret_info["hit"],
            "precision": bundle.ret_info["precision"],
            "recall": bundle.ret_info["recall"],
            "has_gold_chunk": bundle.has_gold_chunk,
            "has_gold_doc": bundle.has_gold_doc,
            "has_literal_answer": bundle.has_literal_answer,
            "is_yesno": bundle.is_yesno,
            "gold_pool_size": bundle.gold_pool_size,
            "selection_strategy": bundle.selection_strategy,
            "chunks": bundle.formatted_chunks,
        },
        "predictions": preds_block,
    }


# ---------------------------------------------------------------------------
# Request Builders (Gemini Batch)
# ---------------------------------------------------------------------------

def build_gemini_gold_single_wave_requests(
    bundles: list[GoldQuestionBundle],
    reuse_map: dict[tuple[str, str], dict[str, Any]],
) -> list[BatchRequestItem]:
    """Build 1 wave duy nhất (``standard_rag`` + ``astute_ans``) khi 100% bundles có reuse map."""
    items: list[BatchRequestItem] = []
    for b in bundles:
        ds, qid, q = b.dataset, b.sample.question_id, b.sample.question
        reused = reuse_map[(ds, qid)]
        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, "standard_rag"),
                prompt=build_standard_rag_prompt(q, b.standard_context),
                temperature=0.0,
            )
        )
        context_init, _ = build_astute_initial_context(
            b.astute_context, reused["internal_passage"]
        )
        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, "astute_ans"),
                prompt=ASTUTE_P_ANS.format(
                    context_init=context_init,
                    consolidated_context_line="",
                    question=q,
                ),
                temperature=0.0,
                max_output_tokens=2048,
            )
        )
    return items


def build_combined_gold_judge_requests(
    unjudged_by_branch: dict[str, list[dict[str, Any]]],
) -> list[BatchRequestItem]:
    """Gom CHỈ các mode chưa được chấm Judge (``standard_rag`` + ``astute_rag``) vào 1 Batch Job."""
    items: list[BatchRequestItem] = []
    for branch_name, records in unjudged_by_branch.items():
        for rec in records:
            ds = rec["dataset"]
            qid = rec["question_id"]
            q = rec["question"]
            jctx = rec.get("judge_context") or {}
            judge_gt = str(
                jctx.get("judge_gt")
                or format_ground_truth_with_aliases(
                    rec["ground_truth"]["value"], rec["ground_truth"].get("aliases", [])
                )
            )
            ret_src = str(jctx.get("retrieval_source") or "")
            if not ret_src:
                ret_src = "\n\n".join(
                    f"[{ch['doc_id']}] {format_chunk_text_with_title(ch.get('title'), ch['text'])}"
                    for ch in rec.get("retrieval", {}).get("chunks", [])
                )
            for mode_key in GOLD_MODES:
                pred = rec["predictions"][mode_key]
                if not pred.get("ok", True):
                    continue
                if pred.get("judge_reused", False):
                    continue
                is_no_rag = mode_key == "no_rag"
                items.append(
                    BatchRequestItem(
                        key=make_combined_judge_key(branch_name, ds, qid, mode_key),
                        prompt=build_judge_prompt(
                            question=q,
                            prediction=pred["answer"],
                            ground_truth=judge_gt,
                            retrieval_source="" if is_no_rag else ret_src,
                        ),
                        temperature=0.0,
                    )
                )
    return items


def apply_combined_gold_judge_results(
    branch_name: str,
    records: list[dict[str, Any]],
    datasets: list[str],
    judge_results: dict[str, BatchItemResult] | None,
) -> tuple[dict[str, dict[str, dict[str, float | None]]], list[dict[str, Any]]]:
    """Gắn điểm Judge từ Batch Job gộp, giữ nguyên tuyệt đối điểm Judge của ``no_rag`` đã reuse."""
    final_records: list[dict[str, Any]] = []
    totals: dict[str, dict[str, dict[str, list[float]]]] = {
        ds: {m: {"em": [], "faithfulness": [], "correctness": []} for m in GOLD_MODES}
        for ds in datasets
    }

    for rec in records:
        ds = rec["dataset"]
        qid = rec["question_id"]
        out_preds: dict[str, dict[str, Any]] = {}

        for mode_key in GOLD_MODES:
            is_no_rag = mode_key == "no_rag"
            pred = rec["predictions"][mode_key]
            ok = bool(pred.get("ok", True))
            em_score = float(pred["metrics"]["em"])

            if pred.get("judge_reused", False):
                faith = None if is_no_rag else pred["metrics"].get("faithfulness")
                corr = pred["metrics"].get("correctness")
                reasons = str(pred.get("judge_reasons") or "")
            elif not ok:
                faith = None if is_no_rag else 0.0
                corr = 0.0
                reasons = f"Lỗi Generation ({mode_key}): {pred.get('error', '')}"
            elif judge_results is None:
                faith = None
                corr = None
                reasons = "Skipped (--skip-judge)"
            else:
                j_res = judge_results.get(make_combined_judge_key(branch_name, ds, qid, mode_key))
                if j_res and j_res.ok:
                    parsed = parse_judge_raw_output(j_res.text, is_no_rag=is_no_rag)
                    faith = parsed["faithfulness"]  # type: ignore[assignment]
                    corr = float(parsed["correctness"] or 0.0)
                    reasons = str(parsed["reasons"] or "")
                else:
                    faith = None if is_no_rag else 0.0
                    corr = 0.0
                    reasons = (
                        f"Lỗi Judge Batch ({mode_key}): "
                        f"{j_res.error if j_res else 'Thiếu dòng kết quả Judge Batch'}"
                    )

            entry: dict[str, Any] = {
                "answer": pred["answer"],
                "metrics": {
                    "em": em_score,
                    "faithfulness": faith,
                    "correctness": corr,
                },
                "judge_reasons": reasons,
                "raw_output": pred.get("raw_output", ""),
                "reused_from_baseline": bool(pred.get("reused_from_baseline", False)),
                "judge_reused": bool(pred.get("judge_reused", False)),
            }
            if mode_key == "astute_rag":
                entry["internal_passage"] = pred.get("internal_passage", "")
                entry["internal_passage_reused"] = bool(pred.get("internal_passage_reused", False))
            out_preds[mode_key] = entry

            if ds in totals:
                totals[ds][mode_key]["em"].append(em_score)
                if corr is not None:
                    totals[ds][mode_key]["correctness"].append(float(corr))
                if faith is not None:
                    totals[ds][mode_key]["faithfulness"].append(float(faith))

        cleaned_rec = {k: v for k, v in rec.items() if k != "judge_context"}
        cleaned_rec["predictions"] = out_preds
        final_records.append(cleaned_rec)

    generation_summary: dict[str, dict[str, dict[str, float | None]]] = {}
    for ds in datasets:
        generation_summary[ds] = {}
        for mode_key in GOLD_MODES:
            em_l = totals[ds][mode_key]["em"]
            f_l = totals[ds][mode_key]["faithfulness"]
            c_l = totals[ds][mode_key]["correctness"]
            generation_summary[ds][mode_key] = {
                "em": (sum(em_l) / len(em_l)) if em_l else None,
                "faithfulness": (sum(f_l) / len(f_l)) if f_l else None,
                "correctness": (sum(c_l) / len(c_l)) if c_l else None,
            }

    return generation_summary, final_records


# ---------------------------------------------------------------------------
# Stage 2 Runners: Gemini Gold Batch & Qwen Gold Self-Hosted
# ---------------------------------------------------------------------------

def run_gemini_gold_branch(
    bundles: list[GoldQuestionBundle],
    reuse_map: dict[tuple[str, str], dict[str, Any]],
    batch_client: GeminiBatchClient,
    output_dir: Path,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]] | None, str]:
    work_dir = output_dir / "batch_work"
    state_path = work_dir / "batch_state.json"
    unjudged_path = output_dir / "unjudged_results.jsonl"

    if args.fresh_batch and state_path.is_file():
        state_path.unlink()
        unjudged_path.unlink(missing_ok=True)
        log("  [GEMINI-GOLD] --fresh-batch: đã xóa batch_state.json & unjudged_results.jsonl cũ.")

    state = _load_batch_state(state_path)
    if args.reset_wave and args.reset_wave in state.get("waves", {}):
        del state["waves"][args.reset_wave]
        _save_batch_state(state_path, state)
        log(f"  [GEMINI-GOLD] --reset-wave: đã xóa trạng thái wave '{args.reset_wave}'.")

    all_reused = (not args.no_reuse) and all(
        (b.dataset, b.sample.question_id) in reuse_map for b in bundles
    )

    if all_reused:
        wave_items = build_gemini_gold_single_wave_requests(bundles, reuse_map)
        log(
            f"\n>>> [GEMINI-GOLD | 1 WAVE DUY NHẤT] {len(bundles)} câu × 2 (standard_rag + astute_ans) "
            f"= {len(wave_items)} requests (reuse 100% no_rag + astute_gen)"
        )
        wave_results, st = execute_or_resume_wave(
            wave_name="wave1_gold_gen",
            model=args.model,
            items=wave_items,
            batch_client=batch_client,
            work_dir=work_dir,
            state=state,
            state_path=state_path,
            poll_interval=args.poll_interval,
            no_wait=args.no_wait,
            stop_event=stop_event,
        )
        if st != "completed" or wave_results is None:
            return None, st

        records: list[dict[str, Any]] = []
        for b in bundles:
            ds, qid = b.dataset, b.sample.question_id
            reused = reuse_map[(ds, qid)]
            _, internal_passages = build_astute_initial_context(
                b.astute_context, reused["internal_passage"]
            )
            r_std = wave_results.get(make_req_key(ds, qid, "standard_rag"))
            raw_std = r_std.text if r_std and r_std.ok else ""
            r_ast = wave_results.get(make_req_key(ds, qid, "astute_ans"))
            raw_ast = r_ast.text if r_ast and r_ast.ok else ""

            preds_block = {
                "no_rag": _make_reused_no_rag_entry(b.sample, reused),
                "standard_rag": _make_fresh_pred_entry(
                    sample=b.sample,
                    mode_key="standard_rag",
                    answer=extract_answer(raw_std),
                    raw_output=raw_std,
                    ok=bool(r_std and r_std.ok),
                    error="" if (r_std and r_std.ok) else (r_std.error if r_std else "Thiếu kết quả Wave 1"),
                ),
                "astute_rag": _make_fresh_pred_entry(
                    sample=b.sample,
                    mode_key="astute_rag",
                    answer=extract_answer(raw_ast),
                    raw_output=raw_ast,
                    ok=bool(r_ast and r_ast.ok),
                    error="" if (r_ast and r_ast.ok) else (r_ast.error if r_ast else "Thiếu kết quả Wave 1"),
                    internal_passage=internal_passages[0] if internal_passages else "I don't know",
                    internal_passage_reused=True,
                ),
            }
            records.append(
                build_gold_unjudged_record(
                    branch_name="gemini",
                    model_name=args.model,
                    bundle=b,
                    preds_block=preds_block,
                    args=args,
                    reuse_source_path=reused.get("source_path", ""),
                )
            )
    else:
        # Fallback 2-wave nếu --no-reuse hoặc thiếu một phần reuse map
        w1_items: list[BatchRequestItem] = []
        for b in bundles:
            ds, qid, q = b.dataset, b.sample.question_id, b.sample.question
            w1_items.append(
                BatchRequestItem(
                    key=make_req_key(ds, qid, "standard_rag"),
                    prompt=build_standard_rag_prompt(q, b.standard_context),
                    temperature=0.0,
                )
            )
            if args.no_reuse or (ds, qid) not in reuse_map:
                w1_items.append(
                    BatchRequestItem(
                        key=make_req_key(ds, qid, "no_rag"),
                        prompt=NO_RAG_PROMPT.format(question=q),
                        temperature=0.0,
                    )
                )
                w1_items.append(
                    BatchRequestItem(
                        key=make_req_key(ds, qid, "astute_gen"),
                        prompt=ASTUTE_P_GEN.format(question=q),
                        temperature=0.0,
                        max_output_tokens=1024,
                    )
                )

        w1_res, st1 = execute_or_resume_wave(
            wave_name="wave1_gold_gen",
            model=args.model,
            items=w1_items,
            batch_client=batch_client,
            work_dir=work_dir,
            state=state,
            state_path=state_path,
            poll_interval=args.poll_interval,
            no_wait=args.no_wait,
            stop_event=stop_event,
        )
        if st1 != "completed" or w1_res is None:
            return None, st1

        w2_items: list[BatchRequestItem] = []
        resolved_ips: dict[tuple[str, str], tuple[list[str], bool]] = {}
        for b in bundles:
            ds, qid, q = b.dataset, b.sample.question_id, b.sample.question
            if (not args.no_reuse) and (ds, qid) in reuse_map:
                raw_ip = reuse_map[(ds, qid)]["internal_passage"]
                ip_reused = True
            else:
                g_res = w1_res.get(make_req_key(ds, qid, "astute_gen"))
                raw_ip = g_res.text if g_res and g_res.ok else ""
                ip_reused = False
            ctx_init, internal_passages = build_astute_initial_context(b.astute_context, raw_ip)
            resolved_ips[(ds, qid)] = (internal_passages, ip_reused)
            w2_items.append(
                BatchRequestItem(
                    key=make_req_key(ds, qid, "astute_ans"),
                    prompt=ASTUTE_P_ANS.format(
                        context_init=ctx_init,
                        consolidated_context_line="",
                        question=q,
                    ),
                    temperature=0.0,
                    max_output_tokens=2048,
                )
            )

        w2_res, st2 = execute_or_resume_wave(
            wave_name="wave2_gold_astute_ans",
            model=args.model,
            items=w2_items,
            batch_client=batch_client,
            work_dir=work_dir,
            state=state,
            state_path=state_path,
            poll_interval=args.poll_interval,
            no_wait=args.no_wait,
            stop_event=stop_event,
        )
        if st2 != "completed" or w2_res is None:
            return None, st2

        records = []
        for b in bundles:
            ds, qid = b.dataset, b.sample.question_id
            reused = None if args.no_reuse else reuse_map.get((ds, qid))
            if reused is not None:
                no_rag_entry = _make_reused_no_rag_entry(b.sample, reused)
            else:
                r_no = w1_res.get(make_req_key(ds, qid, "no_rag"))
                raw_no = r_no.text if r_no and r_no.ok else ""
                no_rag_entry = _make_fresh_pred_entry(
                    sample=b.sample,
                    mode_key="no_rag",
                    answer=extract_answer(raw_no),
                    raw_output=raw_no,
                    ok=bool(r_no and r_no.ok),
                    error="" if (r_no and r_no.ok) else (r_no.error if r_no else "Thiếu kết quả Wave 1"),
                )
            r_std = w1_res.get(make_req_key(ds, qid, "standard_rag"))
            raw_std = r_std.text if r_std and r_std.ok else ""
            r_ast = w2_res.get(make_req_key(ds, qid, "astute_ans"))
            raw_ast = r_ast.text if r_ast and r_ast.ok else ""
            internal_passages, ip_reused = resolved_ips[(ds, qid)]
            preds_block = {
                "no_rag": no_rag_entry,
                "standard_rag": _make_fresh_pred_entry(
                    sample=b.sample,
                    mode_key="standard_rag",
                    answer=extract_answer(raw_std),
                    raw_output=raw_std,
                    ok=bool(r_std and r_std.ok),
                    error="" if (r_std and r_std.ok) else (r_std.error if r_std else "Thiếu kết quả Wave 1"),
                ),
                "astute_rag": _make_fresh_pred_entry(
                    sample=b.sample,
                    mode_key="astute_rag",
                    answer=extract_answer(raw_ast),
                    raw_output=raw_ast,
                    ok=bool(r_ast and r_ast.ok),
                    error="" if (r_ast and r_ast.ok) else (r_ast.error if r_ast else "Thiếu kết quả Wave 2"),
                    internal_passage=internal_passages[0] if internal_passages else "I don't know",
                    internal_passage_reused=ip_reused,
                ),
            }
            records.append(
                build_gold_unjudged_record(
                    branch_name="gemini",
                    model_name=args.model,
                    bundle=b,
                    preds_block=preds_block,
                    args=args,
                    reuse_source_path=reused.get("source_path", "") if reused else "",
                )
            )

    _write_unjudged_jsonl(unjudged_path, records)
    ok_all = sum(1 for r in records if all(r["predictions"][m]["ok"] for m in GOLD_MODES))
    log(
        f"\n[GEMINI-GOLD GENERATION HOÀN TẤT] {ok_all}/{len(records)} câu đủ 3 chế độ OK -> '{unjudged_path}'."
    )
    return records, "completed"


def run_qwen_gold_branch(
    bundles: list[GoldQuestionBundle],
    reuse_map: dict[tuple[str, str], dict[str, Any]],
    output_dir: Path,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]], str]:
    """Chạy song song Qwen self-hosted (CHỈ gọi ``standard_rag`` và ``ASTUTE_P_ANS`` khi có reuse)."""
    unjudged_path = output_dir / "unjudged_results.jsonl"
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.fresh_qwen:
        unjudged_path.unlink(missing_ok=True)
        log("  [QWEN-GOLD] --fresh-qwen: đã xóa unjudged_results.jsonl cũ.")

    existing_map: dict[tuple[str, str], dict[str, Any]] = {}
    for row in load_jsonl_checkpoint(unjudged_path):
        ds = row.get("dataset")
        qid = row.get("question_id")
        if (
            ds
            and qid
            and row.get("retrieval", {}).get("retriever_name") == GOLD_RETRIEVER_NAME
            and row.get("max_k") == args.max_k
            and set(GOLD_MODES).issubset(row.get("predictions", {}).keys())
            and all(row["predictions"][m].get("ok", True) for m in GOLD_MODES)
        ):
            existing_map[(ds, qid)] = row

    pending = [b for b in bundles if (b.dataset, b.sample.question_id) not in existing_map]
    log(
        f"\n>>> [QWEN-GOLD GENERATION] model={args.qwen_model} | workers={args.qwen_workers} | "
        f"resume={len(existing_map)}/{len(bundles)} | cần chạy={len(pending)} câu "
        f"(no_reuse={args.no_reuse})"
    )

    write_lock = threading.Lock()
    state_lock = threading.Lock()
    done_cnt = len(existing_map)
    t_start = time.perf_counter()
    interrupted = False
    tl = threading.local()

    def _get_qwen_ai() -> QwenAIClient:
        ai = getattr(tl, "qwen_ai", None)
        if ai is None:
            ai = QwenAIClient(default_model=args.qwen_model, timeout=args.qwen_timeout)
            tl.qwen_ai = ai
        return ai

    def _process_one(bundle: GoldQuestionBundle) -> None:
        nonlocal done_cnt, interrupted
        if stop_event.is_set():
            interrupted = True
            return

        ds = bundle.dataset
        qid = bundle.sample.question_id
        q = bundle.sample.question
        ai = _get_qwen_ai()
        reused = None if args.no_reuse else reuse_map.get((ds, qid))
        preds_block: dict[str, dict[str, Any]] = {}
        any_failed = False

        # 1. no_rag (reuse hoặc gọi mới)
        if reused is not None:
            preds_block["no_rag"] = _make_reused_no_rag_entry(bundle.sample, reused)
        else:
            try:
                raw_no = _call_qwen_with_retry(
                    lambda: ai.generate(
                        prompt=NO_RAG_PROMPT.format(question=q),
                        model=args.qwen_model,
                        temperature=0.0,
                    ),
                    args.max_retries,
                    f"qwen-gold:{ds}:{qid}:no_rag",
                    stop_event,
                )
                preds_block["no_rag"] = _make_fresh_pred_entry(
                    bundle.sample, "no_rag", extract_answer(raw_no), raw_no, ok=True
                )
            except InterruptedError:
                interrupted = True
                return
            except Exception as exc:
                any_failed = True
                preds_block["no_rag"] = _make_fresh_pred_entry(
                    bundle.sample, "no_rag", "", "", ok=False, error=str(exc)
                )

        # 2. standard_rag (bắt buộc chạy mới với golden context)
        try:
            raw_std = _call_qwen_with_retry(
                lambda: ai.generate(
                    prompt=build_standard_rag_prompt(q, bundle.standard_context),
                    model=args.qwen_model,
                    temperature=0.0,
                ),
                args.max_retries,
                f"qwen-gold:{ds}:{qid}:standard_rag",
                stop_event,
            )
            preds_block["standard_rag"] = _make_fresh_pred_entry(
                bundle.sample, "standard_rag", extract_answer(raw_std), raw_std, ok=True
            )
        except InterruptedError:
            interrupted = True
            return
        except Exception as exc:
            any_failed = True
            preds_block["standard_rag"] = _make_fresh_pred_entry(
                bundle.sample, "standard_rag", "", "", ok=False, error=str(exc)
            )

        # 3. astute_rag (reuse internal_passage -> CHỈ gọi ASTUTE_P_ANS trực tiếp!)
        try:
            if reused is not None:
                raw_ip = reused["internal_passage"]
                ip_reused = True
            else:
                raw_ip = _call_qwen_with_retry(
                    lambda: ai.generate(
                        prompt=ASTUTE_P_GEN.format(question=q),
                        model=args.qwen_model,
                        temperature=0.0,
                        max_output_tokens=1024,
                    ),
                    args.max_retries,
                    f"qwen-gold:{ds}:{qid}:astute_gen",
                    stop_event,
                )
                ip_reused = False

            ctx_init, internal_passages = build_astute_initial_context(
                bundle.astute_context, raw_ip
            )
            p_ans_prompt = ASTUTE_P_ANS.format(
                context_init=ctx_init,
                consolidated_context_line="",
                question=q,
            )
            raw_ast = _call_qwen_with_retry(
                lambda: ai.generate(
                    prompt=p_ans_prompt,
                    model=args.qwen_model,
                    temperature=0.0,
                    max_output_tokens=2048,
                ),
                args.max_retries,
                f"qwen-gold:{ds}:{qid}:astute_ans",
                stop_event,
            )
            preds_block["astute_rag"] = _make_fresh_pred_entry(
                sample=bundle.sample,
                mode_key="astute_rag",
                answer=extract_answer(raw_ast),
                raw_output=raw_ast,
                ok=True,
                internal_passage=internal_passages[0] if internal_passages else "I don't know",
                internal_passage_reused=ip_reused,
            )
        except InterruptedError:
            interrupted = True
            return
        except Exception as exc:
            any_failed = True
            preds_block["astute_rag"] = _make_fresh_pred_entry(
                sample=bundle.sample,
                mode_key="astute_rag",
                answer="",
                raw_output="",
                ok=False,
                error=str(exc),
                internal_passage="",
                internal_passage_reused=(reused is not None),
            )

        rec = build_gold_unjudged_record(
            branch_name="qwen",
            model_name=args.qwen_model,
            bundle=bundle,
            preds_block=preds_block,
            args=args,
            reuse_source_path=reused.get("source_path", "") if reused else "",
        )
        with state_lock:
            existing_map[(ds, qid)] = rec
            done_cnt += 1
            local_done = done_cnt

        if not any_failed:
            append_jsonl_checkpoint(unjudged_path, rec, lock=write_lock)

        newly_done = max(1, local_done - (len(bundles) - len(pending)))
        sec_per_q = (time.perf_counter() - t_start) / newly_done
        if local_done % 10 == 0 or local_done == len(bundles) or any_failed:
            err_tag = " [API_ERROR - không ghi ckpt]" if any_failed else ""
            log(
                f"  [QWEN-GOLD | {ds.upper():<12}] {local_done}/{len(bundles)} ({qid}) "
                f"| ~{sec_per_q:.1f}s/câu{err_tag}"
            )

    if pending:
        with ThreadPoolExecutor(
            max_workers=max(1, args.qwen_workers), thread_name_prefix="qwen-gold"
        ) as pool:
            futs = [pool.submit(_process_one, b) for b in pending]
            for fut in as_completed(futs):
                fut.result()

    ordered_records = [
        existing_map[(b.dataset, b.sample.question_id)]
        for b in bundles
        if (b.dataset, b.sample.question_id) in existing_map
    ]
    all_ok = len(ordered_records) == len(bundles) and all(
        all(r["predictions"][m]["ok"] for m in GOLD_MODES) for r in ordered_records
    )
    if all_ok and not interrupted:
        _write_unjudged_jsonl(unjudged_path, ordered_records)

    status = "completed" if (all_ok and not interrupted) else "pending"
    log(
        f"\n[QWEN-GOLD GENERATION {'HOÀN TẤT' if status == 'completed' else 'TẠM DỪNG'}] "
        f"{len(ordered_records)}/{len(bundles)} câu OK tại '{unjudged_path}'."
    )
    return ordered_records, status


# ---------------------------------------------------------------------------
# Stage 3: Combined Gold Judge Batch (only standard_rag + astute_rag)
# ---------------------------------------------------------------------------

def run_combined_gold_judge_phase(
    branches: list[str],
    datasets: list[str],
    branch_dirs: dict[str, Path],
    shared_root: Path,
    batch_client: GeminiBatchClient,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> None:
    ret_meta_path = shared_root / "shared_retrieval_summary.json"
    if not ret_meta_path.is_file():
        raise FileNotFoundError(
            f"Không tìm thấy '{ret_meta_path}'. Hãy chạy '--phase generate' trước."
        )
    ret_meta = json.loads(ret_meta_path.read_text(encoding="utf-8"))
    retrieval_summary = ret_meta["retrieval_summary"]
    overall_ret_summary = ret_meta["overall_retrieval_summary"]
    labeled_counts = ret_meta.get("labeled_counts", {})

    unjudged_by_branch: dict[str, list[dict[str, Any]]] = {}
    for b_name in branches:
        u_path = branch_dirs[b_name] / "unjudged_results.jsonl"
        if not u_path.is_file():
            raise FileNotFoundError(
                f"Không tìm thấy '{u_path}' cho nhánh '{b_name}'. Hãy hoàn tất '--phase generate' trước."
            )
        rows = load_jsonl_checkpoint(u_path)
        ds_set = set(datasets)
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for r in rows:
            if r.get("dataset") in ds_set:
                dedup[(r["dataset"], r["question_id"])] = r
        unjudged_by_branch[b_name] = list(dedup.values())

    judge_items = build_combined_gold_judge_requests(unjudged_by_branch)
    log(
        f"\n==================== [PHASE JUDGE GOLD: {len(judge_items)} REQUESTS] ===================="
    )
    for b_name, recs in unjudged_by_branch.items():
        log(f"  - Nhánh {b_name.upper():<6}: {len(recs)} câu (no_rag giữ điểm Judge reuse)")

    judge_results: dict[str, BatchItemResult] | None = None
    judge_work_dir = shared_root / "judge_batch"
    judge_state_path = judge_work_dir / "batch_state.json"
    judge_state = _load_batch_state(judge_state_path)
    if args.reset_wave and args.reset_wave in judge_state.get("waves", {}):
        del judge_state["waves"][args.reset_wave]
        _save_batch_state(judge_state_path, judge_state)

    judge_wave_name = f"wave_gold_judge_{'_'.join(sorted(branches))}"
    if not args.skip_judge:
        judge_results, st_j = execute_or_resume_wave(
            wave_name=judge_wave_name,
            model=args.judge_model,
            items=judge_items,
            batch_client=batch_client,
            work_dir=judge_work_dir,
            state=judge_state,
            state_path=judge_state_path,
            poll_interval=args.poll_interval,
            no_wait=args.no_wait,
            stop_event=stop_event,
        )
        if st_j != "completed" or judge_results is None:
            return

    branch_summaries: list[tuple[str, str, Path, dict]] = []
    for b_name in branches:
        recs = unjudged_by_branch[b_name]
        model_name = (
            recs[0].get("model", args.qwen_model if b_name == "qwen" else args.model) if recs else ""
        )
        gen_sum, final_recs = apply_combined_gold_judge_results(
            branch_name=b_name,
            records=recs,
            datasets=datasets,
            judge_results=judge_results,
        )
        reuse_source = ""
        if recs:
            reuse_source = str(recs[0].get("reuse_source") or "")
        full_result = {
            "metadata": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "pipeline": "run_wiki18_gold_experiment.py",
                "suite": args.suite,
                "branch": b_name,
                "batch_backend": args.batch_backend,
                "model": model_name,
                "judge_model": None if args.skip_judge else args.judge_model,
                "skip_judge": args.skip_judge,
                "context_mode": GOLD_RETRIEVER_NAME,
                "modes": list(GOLD_MODES),
                "reused_no_rag_and_astute_gen": not args.no_reuse,
                "reuse_source": reuse_source,
                "title_aware": True,
                "retrievers": [GOLD_RETRIEVER_NAME],
                "top_k": args.max_k,
                "max_k": args.max_k,
                "astute_t": 1,
                "datasets": datasets,
                "labeled_counts": labeled_counts,
                "dataset_stats": ret_meta.get("dataset_stats", {}),
                "filtered_out_question_ids": ret_meta.get("filtered_out_question_ids", {}),
                "limit_per_dataset": args.limit,
                "selected_overall_retriever": GOLD_RETRIEVER_NAME,
                "overall_retrieval_summary": overall_ret_summary,
                "chunk_score_scale": SCORE_SCALE_NORMALIZED,
                "judge_batch_wave": judge_state.get("waves", {}).get(judge_wave_name),
            },
            "retrieval_summary": retrieval_summary,
            "generation_summary": gen_sum,
            "results": final_recs,
        }
        out_dir = branch_dirs[b_name]
        json_path = save_full_result(output_dir=out_dir, full_result=full_result)
        excel_path = save_basic_metrics_excel(
            output_dir=out_dir,
            datasets=datasets,
            retrieval_summary=retrieval_summary,
            generation_summary=gen_sum,
            retriever_keys=(GOLD_RETRIEVER_NAME,),
            mode_keys=GOLD_MODES,
        )
        console_summary = build_console_summary(
            datasets=datasets,
            retrieval_summary=retrieval_summary,
            generation_summary=gen_sum,
            retriever_keys=(GOLD_RETRIEVER_NAME,),
            mode_keys=GOLD_MODES,
        )
        paths: dict[str, Path] = {"fullresult": json_path, "basic_metrics": excel_path}
        if args.run_analysis and final_recs:
            try:
                analysis_paths, _, _ = run_offline_analysis(
                    input_json=json_path,
                    output_dir=out_dir,
                )
                paths.update(analysis_paths)
            except Exception as exc:
                log(f"  [Cảnh báo] Lỗi khi chạy offline analysis cho nhánh {b_name}: {exc}")

        log(
            f"\n================ HOÀN TẤT BÁO CÁO GOLD {b_name.upper()} ({model_name}) ================\n"
            f"{console_summary}\n"
            + "\n".join(f"  - {k}: {v}" for k, v in paths.items())
        )
        branch_summaries.append((b_name, model_name, out_dir, gen_sum))

    if len(branch_summaries) >= 2:
        lines = ["\n================ SO SÁNH OVERALL GOLD GIỮA CÁC NHÁNH MODEL ================"]
        for mode in GOLD_MODES:
            lines.append(f"\n[{GENERATION_MODE_LABELS.get(mode, mode)}]")
            for b_name, m_name, o_dir, gen_sum in branch_summaries:
                em_v = [float(gen_sum[d][mode]["em"]) for d in datasets if gen_sum[d][mode]["em"] is not None]
                c_v = [float(gen_sum[d][mode]["correctness"]) for d in datasets if gen_sum[d][mode]["correctness"] is not None]
                f_v = [float(gen_sum[d][mode]["faithfulness"]) for d in datasets if gen_sum[d][mode]["faithfulness"] is not None]
                em_s = f"{sum(em_v)/len(em_v):.4f}" if em_v else "N/A"
                f_s = f"{sum(f_v)/len(f_v):.4f}" if f_v else "N/A"
                c_s = f"{sum(c_v)/len(c_v):.4f}" if c_v else "N/A"
                lines.append(
                    f"  - {b_name.upper():<7} ({m_name:<22}) | EM: {em_s} | Faithfulness: {f_s} | Correctness: {c_s} | {o_dir}"
                )
        log("\n".join(lines))


# ---------------------------------------------------------------------------
# Dry-Run & Main
# ---------------------------------------------------------------------------

def run_dry_run(
    datasets: list[str],
    branches: list[str],
    bundles: list[GoldQuestionBundle],
    meta: dict[str, Any],
    reuse_maps: dict[str, dict[tuple[str, str], dict[str, Any]]],
    args: argparse.Namespace,
) -> None:
    log(
        f"\n==================== [GOLD DRY-RUN | phase={args.phase} | branches={','.join(branches)} "
        f"| max_k={args.max_k} | no_reuse={args.no_reuse}] ===================="
    )
    for ds in datasets:
        st = meta["dataset_stats"][ds]
        log(
            f"  - {st['display_name']:<12} | Kept={st['kept_count']:<3}/{st['total_original']} "
            f"(filtered={st['filtered_out_count']:<2}) | yesno={st['yesno_count']:<2}, non_yesno={st['non_yesno_count']:<3} "
            f"| lit_ans={st['literal_answer_hits']:<3} (non_yesno={st['non_yesno_literal_answer_hits']}/{st['non_yesno_count']}) "
            f"| avg_chunks={st['avg_selected_chunks']:.2f} (pool={st['avg_gold_pool_chunks']:.2f})"
        )

    total_q = len(bundles)
    log(f"\n  Tổng câu hỏi Oracle Gold: {total_q}")
    log("  Stage 1 Embed API calls: 0 (100% BM25 title-aware trên TargetDocIds)")
    total_judge_reqs = 0
    for b_name in branches:
        rmap = reuse_maps.get(b_name, {})
        matched = 0 if args.no_reuse else sum(1 for b in bundles if (b.dataset, b.sample.question_id) in rmap)
        if b_name == "gemini":
            if matched == total_q and not args.no_reuse:
                log(
                    f"  Nhánh GEMINI ({args.model}): reuse={matched}/{total_q} -> "
                    f"1 Wave duy nhất = {total_q * 2} reqs (standard_rag + astute_ans)"
                )
                total_judge_reqs += total_q * 2
            else:
                gen_reqs = total_q * 2 + (total_q - matched) * 2
                log(
                    f"  Nhánh GEMINI ({args.model}): reuse={matched}/{total_q} -> "
                    f"2 Waves = {gen_reqs} reqs"
                )
                total_judge_reqs += total_q * 2 + (total_q - matched)
        elif b_name == "qwen":
            qwen_calls = total_q * 2 + (total_q - matched) * 2
            log(
                f"  Nhánh QWEN ({args.qwen_model}): reuse={matched}/{total_q} -> "
                f"{qwen_calls} calls (workers={args.qwen_workers})"
            )
            total_judge_reqs += total_q * 2 + (total_q - matched)

    log(f"  Combined Judge Batch ({args.judge_model}): {total_judge_reqs} reqs (1 Batch Job)")
    log(f"  Modes: {list(GOLD_MODES)} (đã bỏ answer_refinement)")
    log("\n[DRY-RUN HOÀN TẤT] Không gọi bất kỳ API nào.")


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    supported = list_supported_datasets(args.suite)
    datasets = [ds.strip().lower() for ds in args.datasets]
    invalid = [ds for ds in datasets if ds not in supported]
    if invalid:
        raise ValueError(f"Dataset không hợp lệ cho suite '{args.suite}': {invalid}. Hỗ trợ: {supported}")

    branches = list(dict.fromkeys(args.branches))
    shared_root = Path(args.shared_root)
    branch_dirs = {
        "gemini": Path(args.output_dir),
        "qwen": Path(args.qwen_output_dir),
    }

    log("=== KHỞI ĐỘNG THỬ NGHIỆM ORACLE GOLD (run_wiki18_gold_experiment.py) ===")
    log(
        f"  Phase={args.phase} | Branches={','.join(branches)} | Datasets={','.join(datasets)} "
        f"| max_k={args.max_k} | Modes={','.join(GOLD_MODES)} | no_reuse={args.no_reuse}"
    )

    stop_event = threading.Event()

    def _handle_signal(signum: int, _frame: object) -> None:
        if not stop_event.is_set():
            log(f"\n[SIGNAL {signum}] Dừng mềm — các checkpoint Qwen và Batch Job đã nộp đều được bảo toàn.")
            stop_event.set()

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    limiter = configure_global_vertex_limiter(
        RateLimitConfig(max_rpm=20.0, max_concurrency=1, min_interval_seconds=1.5),
        log_fn=log,
    )

    def _make_batch_client(role: str) -> GeminiBatchClient:
        return GeminiBatchClient(
            backend=args.batch_backend,
            gcs_bucket=args.gcs_bucket,
            gcs_prefix=args.gcs_prefix,
            project=args.project,
            location=args.location,
            rate_limiter=limiter,
            role=role,
        )

    if args.phase == "judge":
        judge_batch_client = _make_batch_client("judge")
        run_combined_gold_judge_phase(
            branches=branches,
            datasets=datasets,
            branch_dirs=branch_dirs,
            shared_root=shared_root,
            batch_client=judge_batch_client,
            stop_event=stop_event,
            args=args,
        )
        return

    bundles, _, meta = prepare_oracle_gold_datasets(
        datasets=datasets,
        suite=args.suite,
        index_root=args.index_root,
        max_k=args.max_k,
        limit=args.limit,
    )

    reuse_maps: dict[str, dict[tuple[str, str], dict[str, Any]]] = {"gemini": {}, "qwen": {}}
    if not args.no_reuse:
        if "gemini" in branches and args.reuse_gemini:
            reuse_maps["gemini"] = load_baseline_reuse_map(Path(args.reuse_gemini))
        if "qwen" in branches and args.reuse_qwen:
            reuse_maps["qwen"] = load_baseline_reuse_map(Path(args.reuse_qwen))

    if args.dry_run:
        run_dry_run(
            datasets=datasets,
            branches=branches,
            bundles=bundles,
            meta=meta,
            reuse_maps=reuse_maps,
            args=args,
        )
        return

    shared_root.mkdir(parents=True, exist_ok=True)
    shared_ret_path = shared_root / "shared_retrieval_summary.json"
    shared_ret_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"[Stage 1] Đã chuẩn bị {len(bundles)} câu Oracle Gold (0 API calls) -> '{shared_ret_path}'.")

    gen_batch_client = _make_batch_client("gen") if "gemini" in branches else None
    judge_batch_client = _make_batch_client("judge") if args.phase == "all" else None

    branch_gen_statuses: dict[str, str] = {}

    def _run_branch_gen(b_name: str) -> tuple[str, str]:
        try:
            if b_name == "gemini":
                assert gen_batch_client is not None
                _, st = run_gemini_gold_branch(
                    bundles=bundles,
                    reuse_map=reuse_maps["gemini"],
                    batch_client=gen_batch_client,
                    output_dir=branch_dirs["gemini"],
                    stop_event=stop_event,
                    args=args,
                )
                return b_name, st
            if b_name == "qwen":
                _, st = run_qwen_gold_branch(
                    bundles=bundles,
                    reuse_map=reuse_maps["qwen"],
                    output_dir=branch_dirs["qwen"],
                    stop_event=stop_event,
                    args=args,
                )
                return b_name, st
            raise ValueError(f"Nhánh không hợp lệ: {b_name}")
        except Exception as exc:
            log(f"\n[LỖI NHÁNH {b_name.upper()}] {type(exc).__name__}: {exc}")
            return b_name, "failed"

    if len(branches) == 1:
        b_name, st = _run_branch_gen(branches[0])
        branch_gen_statuses[b_name] = st
    else:
        with ThreadPoolExecutor(max_workers=len(branches), thread_name_prefix="gold-gen") as pool:
            futs = [pool.submit(_run_branch_gen, b_name) for b_name in branches]
            for fut in as_completed(futs):
                b_name, st = fut.result()
                branch_gen_statuses[b_name] = st

    log(f"\n[KẾT THÚC STAGE 2 GOLD GENERATION] Trạng thái: {branch_gen_statuses}")
    if args.phase == "generate":
        log(
            "[--phase generate HOÀN TẤT] Chưa chấm Judge. Chạy:\n"
            f"  python run_wiki18_gold_experiment.py --phase judge --branches {' '.join(branches)} --run-analysis"
        )
        return

    if any(st != "completed" for st in branch_gen_statuses.values()):
        log("[DỪNG TRƯỚC PHASE JUDGE] Có nhánh chưa hoàn tất Generation -> chạy lại để tiếp tục.")
        return

    assert judge_batch_client is not None
    run_combined_gold_judge_phase(
        branches=branches,
        datasets=datasets,
        branch_dirs=branch_dirs,
        shared_root=shared_root,
        batch_client=judge_batch_client,
        stop_event=stop_event,
        args=args,
    )


if __name__ == "__main__":
    main()

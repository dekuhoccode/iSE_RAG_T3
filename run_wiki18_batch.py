from __future__ import annotations

import argparse
import json
import math
import os
import random
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from ai_client import (
    BatchItemResult,
    BatchRequestItem,
    FatalAPIError,
    GeminiBatchClient,
    QwenAIClient,
    RateLimitConfig,
    SUCCESS_JOB_STATES,
    TERMINAL_JOB_STATES,
    VertexRateLimiter,
    configure_global_vertex_limiter,
    parse_batch_output_jsonl,
    write_batch_input_jsonl,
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
from generation.generation_client import (
    ANSWER_REFINEMENT_P_INIT,
    ANSWER_REFINEMENT_P_REFINE,
    ASTUTE_P_ANS,
    ASTUTE_P_CON,
    ASTUTE_P_GEN,
    GenerationClient,
    LLM_JUDGE_PROMPT,
    NAIVE_RAG_PROMPT,
    NO_RAG_PROMPT,
    _extract_answer_tag,
    _format_astute_context,
    _format_retrieved_context,
    _is_unknown_internal_passage,
    parse_llm_judge_output,
)
from indexing import IndexStore
from retrieval.retrieval_client import SCORE_SCALE_NORMALIZED
from run_wiki18_pipeline import (
    DEFAULT_DATASETS,
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_INDEX_ROOT,
    DEFAULT_SUITE,
    DEFAULT_VERTEX_JUDGE_MODEL,
    GENERATION_MODES,
    RETRIEVERS,
    PreparedDataset,
    TitleAwareFastRetriever,
    append_jsonl_checkpoint,
    compute_overall_retrieval_summary,
    format_ground_truth_with_aliases,
    load_jsonl_checkpoint,
    pick_best_overall_retrieval_method,
)
from schema import EvalSample, RetrievedChunk, format_chunk_text_with_title

DEFAULT_GEMINI_BATCH_OUTPUT_DIR = "outputs_wiki18/gemini_batch"
DEFAULT_QWEN_OUTPUT_DIR = "outputs_wiki18/qwen"
DEFAULT_SHARED_ROOT = "outputs_wiki18"

_PRINT_LOCK = threading.Lock()


def log(message: str) -> None:
    """In log an toàn đa luồng, tự flush ngay lập tức."""
    with _PRINT_LOCK:
        print(message, flush=True)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Đọc tham số dòng lệnh cho pipeline Batch Inference song song (Gemini Batch + Qwen) trên wiki18_benchmarks."""
    parser = argparse.ArgumentParser(
        description=(
            "Pipeline đánh giá RAG 2 pha cho wiki18_benchmarks: "
            "(--phase generate) chạy song song Generation + toàn bộ extra steps (ASTUTE RAG & Answer Refinement) "
            "cho cả Gemini (Vertex Batch Wave 1+2) lẫn Qwen self-hosted, chưa chấm/chưa báo cáo; "
            "(--phase judge) gom toàn bộ 800 câu (400 Gemini + 400 Qwen = 3,200 prompts) vào 1 Batch Job Judge duy nhất "
            "rồi xuất fullresult.json + Excel báo cáo cho từng nhánh."
        )
    )
    # --- Điều khiển Pha & Nhánh ---
    parser.add_argument(
        "--phase",
        default="all",
        choices=["generate", "judge", "all"],
        help=(
            "Giai đoạn cần chạy (mặc định: all): "
            "'generate' = Retrieval + Generation song song (Qwen + Gemini), lưu unjudged_results.jsonl, CHƯA chấm & CHƯA báo cáo; "
            "'judge' = Gom tất cả nhánh đã sinh xong vào 1 Batch Judge duy nhất rồi xuất báo cáo; "
            "'all' = Chạy trọn gói generate -> judge."
        ),
    )
    parser.add_argument(
        "--branches",
        nargs="+",
        default=["gemini"],
        choices=["qwen", "gemini"],
        help="Các nhánh model cần chạy (mặc định: gemini; truyền 'qwen gemini' để chạy song song cả 2).",
    )

    # --- Bộ dữ liệu & Retrieval ---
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
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số câu hỏi mỗi dataset (ví dụ: --limit 5 để smoke test).",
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
        help="Tiêu chí chọn retriever Overall khi --rag-retriever=auto ('all' hoặc 'labeled').",
    )
    parser.add_argument(
        "--astute-t",
        type=int,
        default=1,
        help="Số vòng lặp hợp nhất t của ASTUTE RAG (mặc định: 1).",
    )

    # --- Cấu hình Batch Backend ---
    parser.add_argument(
        "--batch-backend",
        default="gemini_api",
        choices=["vertex_gcs", "gemini_api"],
        help=(
            "Backend Batch Inference (mặc định: 'gemini_api'): "
            "'gemini_api' = Gemini Developer API (Google AI Studio, tách key GEMINI_GEN_API_KEY / GEMINI_JUDGE_API_KEY); "
            "'vertex_gcs' = Vertex AI Batch (xác thực gcloud CLI ADC + GCS bucket gs://...)."
        ),
    )
    parser.add_argument(
        "--project",
        default=None,
        help="GCP Project ID cho vertex_gcs (mặc định đọc PLATFORM_PROJECT / GOOGLE_CLOUD_PROJECT trong .env).",
    )
    parser.add_argument(
        "--location",
        default=None,
        help="GCP Region cho vertex_gcs (mặc định đọc VERTEX_LOCATION trong .env hoặc 'us-central1').",
    )
    parser.add_argument(
        "--gcs-bucket",
        default=None,
        help="GCS bucket lưu JSONL cho vertex_gcs (mặc định đọc GCS_BATCH_BUCKET trong .env).",
    )
    parser.add_argument(
        "--gcs-prefix",
        default="wiki18_batch",
        help="Tiền tố thư mục trên GCS bucket (mặc định: 'wiki18_batch').",
    )

    # --- Models & Thư mục ---
    parser.add_argument(
        "--model",
        default=DEFAULT_GEMINI_MODEL,
        help=f"Tên model Gemini dùng cho Generation Batch (mặc định: {DEFAULT_GEMINI_MODEL}).",
    )
    parser.add_argument(
        "--qwen-model",
        default=QwenAIClient.DEFAULT_MODEL,
        help=f"Tên model Qwen self-hosted (mặc định: {QwenAIClient.DEFAULT_MODEL}).",
    )
    parser.add_argument(
        "--qwen-workers",
        type=int,
        default=1,
        help="Số luồng gọi Generation cho nhánh Qwen self-hosted (mặc định: 1).",
    )
    parser.add_argument(
        "--qwen-timeout",
        type=float,
        default=180.0,
        help="HTTP timeout (giây) cho mỗi lời gọi Qwen self-hosted (mặc định: 180s).",
    )
    parser.add_argument(
        "--judge-model",
        default=DEFAULT_VERTEX_JUDGE_MODEL,
        help=f"Tên model Gemini dùng cho Judge Batch gộp (mặc định: {DEFAULT_VERTEX_JUDGE_MODEL}).",
    )
    parser.add_argument(
        "--embedding-model",
        default=DEFAULT_EMBEDDING_MODEL,
        help=f"Tên model embedding cho Stage 1 Retrieval (mặc định: {DEFAULT_EMBEDDING_MODEL}).",
    )
    parser.add_argument(
        "--index-root",
        default=DEFAULT_INDEX_ROOT,
        help=f"Thư mục gốc lưu IndexStore dùng chung (mặc định: '{DEFAULT_INDEX_ROOT}').",
    )
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_GEMINI_BATCH_OUTPUT_DIR,
        help=f"Thư mục output cho nhánh Gemini Batch (mặc định: '{DEFAULT_GEMINI_BATCH_OUTPUT_DIR}').",
    )
    parser.add_argument(
        "--qwen-output-dir",
        default=DEFAULT_QWEN_OUTPUT_DIR,
        help=f"Thư mục output cho nhánh Qwen (mặc định: '{DEFAULT_QWEN_OUTPUT_DIR}').",
    )
    parser.add_argument(
        "--shared-root",
        default=DEFAULT_SHARED_ROOT,
        help=f"Thư mục gốc lưu shared_retrieval_summary.json & judge_batch/ (mặc định: '{DEFAULT_SHARED_ROOT}').",
    )

    # --- Điều khiển Embed & Batch Polling ---
    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="Kích thước batch gọi API embedding ở Stage 1 (mặc định: 50).",
    )
    parser.add_argument(
        "--embed-rpm",
        type=float,
        default=20.0,
        help="Giới hạn RPM khi chạy online embedding ở Stage 1 (mặc định: 20.0).",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=30.0,
        help="Chu kỳ kiểm tra trạng thái Batch Job tính bằng giây (mặc định: 30s).",
    )
    parser.add_argument(
        "--no-wait",
        action="store_true",
        help="Chế độ bất đồng bộ cho Batch Job: submit hoặc kiểm tra trạng thái rồi thoát ngay.",
    )
    parser.add_argument(
        "--skip-judge",
        action="store_true",
        help="Bỏ qua bước chấm Judge (tương đương chỉ xuất EM nếu chạy --phase all).",
    )
    parser.add_argument(
        "--run-analysis",
        action="store_true",
        help="Tự động chạy eval/analyze_results.py sau khi hoàn tất pha Judge để xuất 3 file Excel phân tích lỗi.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ kiểm tra dữ liệu + cấu hình + dự toán kế hoạch, KHÔNG gọi bất kỳ API nào.",
    )
    parser.add_argument(
        "--retrieval-only",
        action="store_true",
        help="Chỉ chạy Stage 1 (IndexStore + Retrieval BM25/Dense/Hybrid), chưa chạy Generation.",
    )
    parser.add_argument(
        "--fresh-batch",
        action="store_true",
        help="Xóa batch_state.json cũ của nhánh Gemini để nộp lại từ đầu.",
    )
    parser.add_argument(
        "--fresh-qwen",
        action="store_true",
        help="Xóa unjudged_results.jsonl cũ của nhánh Qwen để sinh lại từ đầu.",
    )
    parser.add_argument(
        "--reset-wave",
        default=None,
        help="Xóa trạng thái 1 wave cụ thể (vd: wave1_gen, wave2_final, wave3_judge_combined) để nộp lại riêng wave đó.",
    )
    parser.add_argument(
        "--no-resume-retrieval",
        action="store_true",
        help="Bỏ qua checkpoint Retrieval cũ và tính lại Retrieval từ đầu.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=3,
        help="Số lần thử lại khi gọi embedding hoặc Qwen self-hosted (mặc định: 3).",
    )
    return parser.parse_args(argv)


# ---------------------------------------------------------------------------
# Prompt builders — Import trực tiếp từ generation/generation_client.py
# ---------------------------------------------------------------------------

def build_no_rag_prompt(question: str) -> str:
    return NO_RAG_PROMPT.format(question=question)


def build_standard_rag_prompt(question: str, standard_context: str) -> str:
    return NAIVE_RAG_PROMPT.format(context=standard_context, question=question)


def build_judge_prompt(
    question: str,
    prediction: str,
    ground_truth: str,
    retrieval_source: str = "",
) -> str:
    return LLM_JUDGE_PROMPT.format(
        question=question,
        ground_truth=ground_truth,
        prediction=prediction,
        retrieval_source=retrieval_source,
    )


def parse_judge_raw_output(raw_output: str, is_no_rag: bool) -> dict[str, float | str | None]:
    """Giải mã thẻ <FAITHFULNESS>, <CORRECTNESS>, <REASONS> dùng chung với GenerationClient."""
    parsed = parse_llm_judge_output(raw_output)
    return {
        "faithfulness": None if is_no_rag else float(parsed["faithfulness"]),
        "correctness": float(parsed["correctness"]),
        "reasons": str(parsed["reasons"]),
    }


def make_req_key(dataset: str, qid: str, stage: str) -> str:
    return f"{dataset}::{qid}::{stage}"


def make_combined_judge_key(branch: str, dataset: str, qid: str, mode_key: str) -> str:
    return f"{branch}::{dataset}::{qid}::judge::{mode_key}"


@dataclass
class QuestionContextBundle:
    """Đóng gói ngữ cảnh truy xuất title-aware đã chuẩn hóa cho 1 câu hỏi."""

    dataset: str
    sample: EvalSample
    formatted_chunks: list[dict[str, Any]]
    has_gold_chunk: bool
    ret_info: dict[str, Any]
    all_methods_info: dict[str, Any]
    standard_context: str
    astute_context: list[str]
    retrieval_source: str
    judge_gt: str


def build_question_bundles(
    prepared_datasets: list[PreparedDataset],
) -> list[QuestionContextBundle]:
    """Chuẩn bị danh sách ngữ cảnh title-aware đồng bộ cho tất cả câu hỏi của mọi dataset."""
    bundles: list[QuestionContextBundle] = []
    for prepared in prepared_datasets:
        rag_method = prepared.rag_method
        for sample in prepared.samples:
            retrieved_chunks = prepared.retrieved_for_rag[sample.question_id]
            formatted_chunks: list[dict[str, Any]] = []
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

            bundles.append(
                QuestionContextBundle(
                    dataset=prepared.name,
                    sample=sample,
                    formatted_chunks=formatted_chunks,
                    has_gold_chunk=any(ch["contains_answer"] for ch in formatted_chunks),
                    ret_info=prepared.retrieval_per_question[sample.question_id][rag_method],
                    all_methods_info=prepared.retrieval_per_question[sample.question_id],
                    standard_context="\n\n".join(titled_passages),
                    astute_context=titled_passages,
                    retrieval_source="\n\n".join(judge_sources),
                    judge_gt=format_ground_truth_with_aliases(sample.ground_truth, sample.aliases),
                )
            )
    return bundles


# ---------------------------------------------------------------------------
# Wave Prompt Assembly (Gemini Batch)
# ---------------------------------------------------------------------------

def build_wave1_requests(bundles: list[QuestionContextBundle]) -> list[BatchRequestItem]:
    """Wave 1: gom toàn bộ prompt độc lập (no_rag, standard_rag, ar_init, astute_gen)."""
    items: list[BatchRequestItem] = []
    for b in bundles:
        ds, qid, q = b.dataset, b.sample.question_id, b.sample.question
        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, "no_rag"),
                prompt=build_no_rag_prompt(q),
                temperature=0.0,
            )
        )
        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, "standard_rag"),
                prompt=build_standard_rag_prompt(q, b.standard_context),
                temperature=0.0,
            )
        )
        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, "ar_init"),
                prompt=ANSWER_REFINEMENT_P_INIT.format(question=q),
                temperature=0.0,
                max_output_tokens=1024,
            )
        )
        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, "astute_gen"),
                prompt=ASTUTE_P_GEN.format(question=q),
                temperature=0.0,
                max_output_tokens=1024,
            )
        )
    return items


def build_astute_initial_context(
    astute_context: list[str],
    generated_passage: str,
) -> tuple[str, list[str]]:
    """Tạo ``context_init`` và danh sách ``internal_passages`` khớp thuật toán Astute RAG."""
    cleaned = (generated_passage or "").strip()
    internal_passages = [] if _is_unknown_internal_passage(cleaned) else [cleaned]
    d_0 = list(astute_context) + internal_passages
    s_0 = [1] * len(astute_context) + [0] * len(internal_passages)
    return _format_astute_context(d_0, s_0), internal_passages


def build_astute_consolidation_requests(
    bundles: list[QuestionContextBundle],
    wave1_results: dict[str, BatchItemResult],
    prev_con_results: dict[str, BatchItemResult] | None,
    step_idx: int,
) -> list[BatchRequestItem]:
    """Wave trung gian (chỉ chạy khi astute_t > 1): hợp nhất tri thức bước ``step_idx``."""
    items: list[BatchRequestItem] = []
    for b in bundles:
        ds, qid, q = b.dataset, b.sample.question_id, b.sample.question
        gen_res = wave1_results.get(make_req_key(ds, qid, "astute_gen"))
        gen_text = gen_res.text if gen_res and gen_res.ok else ""
        context_init, _ = build_astute_initial_context(b.astute_context, gen_text)

        if step_idx == 1 or prev_con_results is None:
            last_context = context_init
        else:
            prev_res = prev_con_results.get(make_req_key(ds, qid, f"astute_con_{step_idx - 1}"))
            last_context = (prev_res.text if prev_res and prev_res.ok else "").strip() or context_init

        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, f"astute_con_{step_idx}"),
                prompt=ASTUTE_P_CON.format(
                    context_init=context_init,
                    last_context=last_context,
                    question=q,
                ),
                temperature=0.0,
                max_output_tokens=1024,
            )
        )
    return items


def build_wave2_final_requests(
    bundles: list[QuestionContextBundle],
    wave1_results: dict[str, BatchItemResult],
    last_con_results: dict[str, BatchItemResult] | None = None,
    astute_t: int = 1,
) -> list[BatchRequestItem]:
    """Wave 2: tạo prompt bước cuối cho ``answer_refinement`` và ``astute_rag``."""
    items: list[BatchRequestItem] = []
    for b in bundles:
        ds, qid, q = b.dataset, b.sample.question_id, b.sample.question

        # 1. Answer Refinement bước 2
        retrieved_ctx = _format_retrieved_context(b.astute_context)
        if retrieved_ctx:
            ar_init_res = wave1_results.get(make_req_key(ds, qid, "ar_init"))
            init_raw = ar_init_res.text if ar_init_res and ar_init_res.ok else ""
            initial_answer = _extract_answer_tag(init_raw) or "I don't know"
            items.append(
                BatchRequestItem(
                    key=make_req_key(ds, qid, "ar_refine"),
                    prompt=ANSWER_REFINEMENT_P_REFINE.format(
                        question=q,
                        initial_answer=initial_answer,
                        retrieved_context=retrieved_ctx,
                    ),
                    temperature=0.0,
                    max_output_tokens=1024,
                )
            )

        # 2. ASTUTE RAG bước cuối (P_ANS)
        gen_res = wave1_results.get(make_req_key(ds, qid, "astute_gen"))
        gen_text = gen_res.text if gen_res and gen_res.ok else ""
        context_init, _ = build_astute_initial_context(b.astute_context, gen_text)

        consolidated_line = ""
        if astute_t > 1 and last_con_results is not None:
            con_res = last_con_results.get(make_req_key(ds, qid, f"astute_con_{astute_t - 1}"))
            last_ctx = (con_res.text if con_res and con_res.ok else "").strip()
            if last_ctx:
                consolidated_line = f"Consolidated Context: {last_ctx}\n"

        items.append(
            BatchRequestItem(
                key=make_req_key(ds, qid, "astute_ans"),
                prompt=ASTUTE_P_ANS.format(
                    context_init=context_init,
                    consolidated_context_line=consolidated_line,
                    question=q,
                ),
                temperature=0.0,
                max_output_tokens=2048,
            )
        )
    return items


def assemble_generation_outputs(
    bundles: list[QuestionContextBundle],
    wave1_results: dict[str, BatchItemResult],
    wave2_results: dict[str, BatchItemResult],
    last_con_results: dict[str, BatchItemResult] | None = None,
    astute_t: int = 1,
) -> dict[tuple[str, str], dict[str, dict[str, Any]]]:
    """Gom đầu ra của 4 chế độ Generation theo ``(dataset, question_id)`` cho nhánh Gemini Batch."""
    per_q: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for b in bundles:
        ds, qid = b.dataset, b.sample.question_id

        r_no = wave1_results.get(make_req_key(ds, qid, "no_rag"))
        raw_no = r_no.text if r_no and r_no.ok else ""
        ans_no = extract_answer(raw_no)

        r_std = wave1_results.get(make_req_key(ds, qid, "standard_rag"))
        raw_std = r_std.text if r_std and r_std.ok else ""
        ans_std = extract_answer(raw_std)

        r_ar_init = wave1_results.get(make_req_key(ds, qid, "ar_init"))
        init_ans_ar = _extract_answer_tag(r_ar_init.text if r_ar_init and r_ar_init.ok else "") or "I don't know"
        retrieved_ctx = _format_retrieved_context(b.astute_context)
        r_ar = wave2_results.get(make_req_key(ds, qid, "ar_refine")) if retrieved_ctx else r_ar_init
        raw_ar = r_ar.text if r_ar and r_ar.ok else ""
        ans_ar = extract_answer(raw_ar)

        r_gen = wave1_results.get(make_req_key(ds, qid, "astute_gen"))
        gen_text = r_gen.text if r_gen and r_gen.ok else ""
        _, internal_passages = build_astute_initial_context(b.astute_context, gen_text)
        r_ast = wave2_results.get(make_req_key(ds, qid, "astute_ans"))
        raw_ast = r_ast.text if r_ast and r_ast.ok else ""
        ans_ast = extract_answer(raw_ast)

        ast_extra: dict[str, Any] = {
            "raw_output": raw_ast,
            "internal_passage": internal_passages[0] if internal_passages else "I don't know",
        }
        if astute_t > 1 and last_con_results is not None:
            r_con = last_con_results.get(make_req_key(ds, qid, f"astute_con_{astute_t - 1}"))
            if r_con and r_con.ok:
                ast_extra["consolidated_context"] = r_con.text

        per_q[(ds, qid)] = {
            "no_rag": {
                "answer": ans_no,
                "raw_output": raw_no,
                "ok": bool(r_no and r_no.ok),
                "error": "" if (r_no and r_no.ok) else (r_no.error if r_no else "Thiếu kết quả Wave 1"),
            },
            "standard_rag": {
                "answer": ans_std,
                "raw_output": raw_std,
                "ok": bool(r_std and r_std.ok),
                "error": "" if (r_std and r_std.ok) else (r_std.error if r_std else "Thiếu kết quả Wave 1"),
            },
            "answer_refinement": {
                "answer": ans_ar,
                "initial_answer": init_ans_ar,
                "raw_output": raw_ar,
                "ok": bool(r_ar and r_ar.ok),
                "error": "" if (r_ar and r_ar.ok) else (r_ar.error if r_ar else "Thiếu kết quả Wave 2"),
            },
            "astute_rag": {
                "answer": ans_ast,
                **ast_extra,
                "ok": bool(r_ast and r_ast.ok),
                "error": "" if (r_ast and r_ast.ok) else (r_ast.error if r_ast else "Thiếu kết quả Wave 2"),
            },
        }
    return per_q


def build_unjudged_record(
    branch_name: str,
    model_name: str,
    bundle: QuestionContextBundle,
    rag_method: str,
    q_gens: dict[str, dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    """Đóng gói 1 bản ghi câu hỏi đã xong toàn bộ Generation + extra steps, sẵn sàng cho Judge Batch."""
    sample = bundle.sample
    preds_block: dict[str, dict[str, Any]] = {}
    for mode_key in GENERATION_MODES:
        p = q_gens[mode_key]
        ans = str(p.get("answer") or "")
        ok = bool(p.get("ok", True))
        em_score = float(calc_exact_match(ans, sample.ground_truth, sample.aliases) if ok else 0)
        entry: dict[str, Any] = {
            "answer": ans,
            "ok": ok,
            "error": str(p.get("error") or ""),
            "metrics": {
                "em": em_score,
                "faithfulness": None,
                "correctness": None,
            },
            "judge_reasons": "Pending batch judge",
            "raw_output": str(p.get("raw_output") or ""),
        }
        if mode_key == "answer_refinement" and "initial_answer" in p:
            entry["initial_answer"] = str(p["initial_answer"])
        if mode_key == "astute_rag":
            entry["internal_passage"] = str(p.get("internal_passage") or "")
            if "consolidated_context" in p:
                entry["consolidated_context"] = str(p["consolidated_context"])
        preds_block[mode_key] = entry

    return {
        "branch": branch_name,
        "model": model_name,
        "dataset": bundle.dataset,
        "suite": args.suite,
        "question_id": sample.question_id,
        "question": sample.question,
        "top_k": args.top_k,
        "astute_t": args.astute_t,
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
            "retriever_name": rag_method,
            "score_scale": SCORE_SCALE_NORMALIZED,
            "hit": bundle.ret_info["hit"],
            "precision": bundle.ret_info["precision"],
            "recall": bundle.ret_info["recall"],
            "has_gold_chunk": bundle.has_gold_chunk,
            "chunks": bundle.formatted_chunks,
            "all_methods": bundle.all_methods_info,
        },
        "predictions": preds_block,
    }


def build_wave3_judge_requests(
    bundles: list[QuestionContextBundle],
    gen_outputs: dict[tuple[str, str], dict[str, dict[str, Any]]],
) -> list[BatchRequestItem]:
    """Wave 3 đơn nhánh (giữ tương thích unit test cũ)."""
    items: list[BatchRequestItem] = []
    for b in bundles:
        ds, qid, q = b.dataset, b.sample.question_id, b.sample.question
        q_gens = gen_outputs[(ds, qid)]
        for mode_key in GENERATION_MODES:
            pred = q_gens[mode_key]
            if not pred["ok"]:
                continue
            is_no_rag = mode_key == "no_rag"
            items.append(
                BatchRequestItem(
                    key=make_req_key(ds, qid, f"judge::{mode_key}"),
                    prompt=build_judge_prompt(
                        question=q,
                        prediction=pred["answer"],
                        ground_truth=b.judge_gt,
                        retrieval_source="" if is_no_rag else b.retrieval_source,
                    ),
                    temperature=0.0,
                )
            )
    return items


def build_combined_judge_requests(
    unjudged_by_branch: dict[str, list[dict[str, Any]]],
) -> list[BatchRequestItem]:
    """Gom toàn bộ câu hỏi của mọi nhánh (vd: 400 Qwen + 400 Gemini = 800 câu × 4 modes = 3,200 reqs) vào 1 Batch Job."""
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
            for mode_key in GENERATION_MODES:
                pred = rec["predictions"][mode_key]
                if not pred.get("ok", True):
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


def apply_combined_judge_results(
    branch_name: str,
    records: list[dict[str, Any]],
    datasets: list[str],
    judge_results: dict[str, BatchItemResult] | None,
) -> tuple[dict[str, dict[str, dict[str, float | None]]], list[dict[str, Any]]]:
    """Gắn kết quả chấm Judge từ Batch Job gộp vào từng bản ghi của 1 nhánh và tính summary."""
    final_records: list[dict[str, Any]] = []
    gen_totals_by_ds: dict[str, dict[str, dict[str, list[float]]]] = {
        ds: {m: {"em": [], "faithfulness": [], "correctness": []} for m in GENERATION_MODES}
        for ds in datasets
    }

    for rec in records:
        ds = rec["dataset"]
        qid = rec["question_id"]
        out_preds: dict[str, dict[str, Any]] = {}

        for mode_key in GENERATION_MODES:
            is_no_rag = mode_key == "no_rag"
            pred = rec["predictions"][mode_key]
            ok = bool(pred.get("ok", True))
            em_score = float(pred["metrics"]["em"])

            if not ok:
                faith: float | None = None if is_no_rag else 0.0
                corr: float | None = 0.0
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
            }
            if mode_key == "answer_refinement" and "initial_answer" in pred:
                entry["initial_answer"] = pred["initial_answer"]
            if mode_key == "astute_rag":
                entry["internal_passage"] = pred.get("internal_passage", "")
                if "consolidated_context" in pred:
                    entry["consolidated_context"] = pred["consolidated_context"]
            out_preds[mode_key] = entry

            if ds in gen_totals_by_ds:
                gen_totals_by_ds[ds][mode_key]["em"].append(em_score)
                if corr is not None:
                    gen_totals_by_ds[ds][mode_key]["correctness"].append(corr)
                if faith is not None:
                    gen_totals_by_ds[ds][mode_key]["faithfulness"].append(faith)

        cleaned_rec = {k: v for k, v in rec.items() if k != "judge_context"}
        cleaned_rec["predictions"] = out_preds
        final_records.append(cleaned_rec)

    generation_summary: dict[str, dict[str, dict[str, float | None]]] = {}
    for ds in datasets:
        generation_summary[ds] = {}
        for mode_key in GENERATION_MODES:
            em_l = gen_totals_by_ds[ds][mode_key]["em"]
            f_l = gen_totals_by_ds[ds][mode_key]["faithfulness"]
            c_l = gen_totals_by_ds[ds][mode_key]["correctness"]
            generation_summary[ds][mode_key] = {
                "em": (sum(em_l) / len(em_l)) if em_l else None,
                "faithfulness": (sum(f_l) / len(f_l)) if f_l else None,
                "correctness": (sum(c_l) / len(c_l)) if c_l else None,
            }

    return generation_summary, final_records


def build_final_records_and_summary(
    prepared_datasets: list[PreparedDataset],
    bundles: list[QuestionContextBundle],
    gen_outputs: dict[tuple[str, str], dict[str, dict[str, Any]]],
    judge_results: dict[str, BatchItemResult] | None,
    args: argparse.Namespace,
) -> tuple[dict[str, dict[str, dict[str, float | None]]], list[dict[str, Any]]]:
    """Lắp hoàn chỉnh danh sách ``results`` và ``generation_summary`` (tương thích unit test đơn nhánh)."""
    rag_method_by_ds = {p.name: p.rag_method for p in prepared_datasets}
    unjudged = [
        build_unjudged_record("gemini", args.model, b, rag_method_by_ds[b.dataset], gen_outputs[(b.dataset, b.sample.question_id)], args)
        for b in bundles
    ]
    remapped_judge: dict[str, BatchItemResult] | None = None
    if judge_results is not None:
        remapped_judge = {}
        for k, v in judge_results.items():
            remapped_judge[k if k.startswith("gemini::") else f"gemini::{k}"] = v
    return apply_combined_judge_results("gemini", unjudged, [p.name for p in prepared_datasets], remapped_judge)


# ---------------------------------------------------------------------------
# Stage 1: Shared Retrieval & IndexStore
# ---------------------------------------------------------------------------

def _embed_with_batch_client(
    texts: list[str],
    batch_client: GeminiBatchClient,
    vertex_limiter: VertexRateLimiter,
    embedding_model: str,
    batch_size: int,
    max_retries: int,
    label: str,
    existing_vectors: np.ndarray | None = None,
    ckpt_vec_path: Path | None = None,
    ckpt_ids_path: Path | None = None,
    all_chunk_ids: list[str] | None = None,
) -> np.ndarray:
    """Embed tuần tự theo batch 50 văn bản qua limiter, lưu checkpoint ngay sau mỗi batch."""
    if not texts:
        return (
            existing_vectors
            if existing_vectors is not None
            else np.empty((0, 0), dtype=np.float32)
        )

    if ckpt_ids_path is not None and all_chunk_ids is not None:
        ckpt_ids_path.parent.mkdir(parents=True, exist_ok=True)
        ckpt_ids_path.write_text("\n".join(all_chunk_ids), encoding="utf-8")

    vecs_list: list[list[float]] = (
        existing_vectors.tolist()
        if existing_vectors is not None and len(existing_vectors) > 0
        else []
    )
    total_target = len(vecs_list) + len(texts)
    n_batches = math.ceil(len(texts) / max(1, batch_size))

    for b_idx, start in enumerate(range(0, len(texts), batch_size), start=1):
        batch = texts[start : start + batch_size]
        embs = vertex_limiter.execute(
            fn=lambda b=batch: batch_client.embed(b, model=embedding_model),
            kind="embed",
            max_retries=max_retries,
            label=f"{label} batch {b_idx}/{n_batches}",
        )
        vecs_list.extend(embs)
        if ckpt_vec_path is not None:
            ckpt_vec_path.parent.mkdir(parents=True, exist_ok=True)
            np.save(ckpt_vec_path, np.asarray(vecs_list, dtype=np.float32))
        if b_idx % 5 == 0 or b_idx == n_batches:
            log(f"    [{label}] Đã embed {len(vecs_list)}/{total_target} (batch {b_idx}/{n_batches})")

    return np.asarray(vecs_list, dtype=np.float32)


def prepare_dataset_for_batch(
    dataset_name: str,
    branch_output_dirs: list[Path],
    batch_client: GeminiBatchClient,
    vertex_limiter: VertexRateLimiter,
    args: argparse.Namespace,
) -> PreparedDataset:
    """Stage 1: Nạp hoặc dựng IndexStore (title-aware) + tính Retrieval BM25/Dense/Hybrid dùng chung."""
    cfg = get_dataset_config(dataset_name, suite=args.suite)
    resume = not args.no_resume_retrieval

    ckpt_dirs = [d / "checkpoints" / dataset_name for d in branch_output_dirs]
    for d in ckpt_dirs:
        d.mkdir(parents=True, exist_ok=True)
        if not resume:
            (d / "checkpoint_retrieval.jsonl").unlink(missing_ok=True)

    log(f"\n==================== [STAGE 1: RETRIEVAL] {cfg['display_name']} ====================")
    samples = load_test_samples(cfg["eval_path"], max_samples=args.limit)
    labeled_count = sum(1 for s in samples if s.relevant_doc_ids)
    log(f"[1/2] Nạp {len(samples)} câu hỏi ({labeled_count} câu có TargetDocIds).")

    retrieval_ckpt: dict[tuple[str, str], dict[str, Any]] = {}
    if resume:
        for d in ckpt_dirs:
            for row in load_jsonl_checkpoint(d / "checkpoint_retrieval.jsonl"):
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
        index_dir = Path(args.index_root) / dataset_name
        store = IndexStore(index_dir=str(index_dir))
        if store.chunk_path.is_file() and store.embed_path.is_file():
            log(f"  [IndexStore] Tái sử dụng 100% chunks & embeddings từ '{index_dir}' (0 API calls).")
            chunks, vectors = store.load_all()
        else:
            chunks = load_chunks(index_dir=str(index_dir), corpus_dir=cfg["corpus_dir"])
            chunk_ids = [c.chunk_id for c in chunks]
            store.save_chunks(chunks)

            emb_ckpt_dir = index_dir / "_embed_ckpt"
            best_vecs: np.ndarray | None = None
            vec_p = emb_ckpt_dir / "checkpoint_embeddings.npy"
            ids_p = emb_ckpt_dir / "checkpoint_chunk_ids.txt"
            if vec_p.is_file() and ids_p.is_file():
                if ids_p.read_text(encoding="utf-8").splitlines() == chunk_ids:
                    arr = np.load(vec_p)
                    if arr.ndim == 2 and len(arr) <= len(chunks):
                        best_vecs = np.asarray(arr, dtype=np.float32)

            start_idx = len(best_vecs) if best_vecs is not None else 0
            rem_texts = [
                format_chunk_text_with_title(c.title, c.text) for c in chunks[start_idx:]
            ]
            vectors = _embed_with_batch_client(
                texts=rem_texts,
                batch_client=batch_client,
                vertex_limiter=vertex_limiter,
                embedding_model=args.embedding_model,
                batch_size=args.batch_size,
                max_retries=args.max_retries,
                label=f"{dataset_name.upper()} chunks",
                existing_vectors=best_vecs,
                ckpt_vec_path=vec_p,
                ckpt_ids_path=ids_p,
                all_chunk_ids=chunk_ids,
            )
            store.save_embeddings(chunk_ids=chunk_ids, vectors=vectors)
            chunks, vectors = store.load_all()

        log(
            f"[2/2] Tính Retrieval (BM25/Dense/Hybrid, top_k={args.top_k}, title-aware) "
            f"cho {len(missing_samples)}/{len(samples)} câu..."
        )
        retriever = TitleAwareFastRetriever(chunks=chunks, vectors=vectors)
        query_vecs = _embed_with_batch_client(
            texts=[s.question for s in missing_samples],
            batch_client=batch_client,
            vertex_limiter=vertex_limiter,
            embedding_model=args.embedding_model,
            batch_size=args.batch_size,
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
        log(f"[2/2] Tái sử dụng 100% checkpoint Retrieval cho {cfg['display_name']} (0 API calls).")

    # Đồng bộ checkpoint_retrieval.jsonl đầy đủ về mọi nhánh
    for d in ckpt_dirs:
        ret_path = d / "checkpoint_retrieval.jsonl"
        existing = {
            (r["method"], r["question_id"])
            for r in load_jsonl_checkpoint(ret_path)
            if r.get("top_k") == args.top_k
            and r.get("score_scale") == SCORE_SCALE_NORMALIZED
            and r.get("title_aware") is True
        }
        for method in RETRIEVERS:
            for sample in samples:
                key = (method, sample.question_id)
                if key not in existing:
                    append_jsonl_checkpoint(ret_path, retrieval_ckpt[key])

    retrieved_cache: dict[str, dict[str, list[RetrievedChunk]]] = {m: {} for m in RETRIEVERS}
    retrieval_per_question: dict[str, dict[str, dict[str, Any]]] = {
        s.question_id: {} for s in samples
    }
    dataset_ret_summary: dict[str, dict[str, float | int]] = {}
    n_all = len(samples) or 1
    n_lbl = labeled_count or 1

    for method in RETRIEVERS:
        hits_all, precs_all, recs_all = [], [], []
        hits_lbl, precs_lbl, recs_lbl = [], [], []
        for sample in samples:
            saved = retrieval_ckpt[(method, sample.question_id)]
            retrieved = saved["retrieved_chunks"]
            metrics = saved["metrics"]
            retrieved_doc_ids = saved["retrieved_doc_ids"]

            retrieved_cache[method][sample.question_id] = retrieved
            h, p, r = float(metrics["hit_rate"]), float(metrics["precision"]), float(metrics["recall"])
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
            f"{m.upper()} All(H={dataset_ret_summary[m]['hit_rate']:.2f}) Lbl(H={dataset_ret_summary[m]['hit_rate_labeled']:.2f})"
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


# ---------------------------------------------------------------------------
# Persistent Wave State Runner
# ---------------------------------------------------------------------------

def _load_batch_state(state_path: Path) -> dict[str, Any]:
    if not state_path.is_file():
        return {"waves": {}}
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("waves", {})
            return data
    except json.JSONDecodeError:
        pass
    return {"waves": {}}


def _save_batch_state(state_path: Path, state: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(state_path)


def execute_or_resume_wave(
    wave_name: str,
    model: str,
    items: list[BatchRequestItem],
    batch_client: GeminiBatchClient,
    work_dir: Path,
    state: dict[str, Any],
    state_path: Path,
    poll_interval: float,
    no_wait: bool,
    stop_event: threading.Event,
) -> tuple[dict[str, BatchItemResult] | None, str]:
    """Thực thi hoặc resume 1 Wave Batch Job. Trả về ``(results_dict, 'completed'|'pending'|'failed')``."""
    wave_dir = work_dir / wave_name
    wave_dir.mkdir(parents=True, exist_ok=True)
    waves_map: dict[str, Any] = state.setdefault("waves", {})
    w_state: dict[str, Any] = waves_map.get(wave_name, {})

    if w_state.get("status") == "completed":
        out_files = [Path(p) for p in w_state.get("output_files", []) if Path(p).is_file()]
        if out_files:
            results = parse_batch_output_jsonl(out_files)
            log(
                f"  [{wave_name}] Tái sử dụng kết quả đã hoàn tất cục bộ "
                f"({len(results)}/{w_state.get('num_requests', len(items))} dòng, 0 API calls)."
            )
            return results, "completed"

    if not items:
        log(f"  [{wave_name}] Không có request nào cần gửi -> bỏ qua.")
        return {}, "completed"

    if not w_state.get("job_name"):
        input_jsonl = wave_dir / "input.jsonl"
        write_batch_input_jsonl(items, input_jsonl, backend=batch_client.backend)
        size_mb = input_jsonl.stat().st_size / (1024 * 1024)
        log(
            f"\n>>> [SUBMIT {wave_name}] Đang gửi {len(items)} requests ({size_mb:.2f} MB) "
            f"tới {batch_client.backend} | model={model}..."
        )
        run_id = state.setdefault("run_id", datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S"))
        job_meta = batch_client.submit_batch_job(
            model=model,
            local_input_jsonl=input_jsonl,
            job_tag=f"{run_id}_{wave_name}",
        )
        w_state = {
            "status": "submitted",
            "job_name": job_meta["job_name"],
            "job_meta": job_meta,
            "model": model,
            "backend": batch_client.backend,
            "num_requests": len(items),
            "input_jsonl": str(input_jsonl),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        waves_map[wave_name] = w_state
        _save_batch_state(state_path, state)
        log(f"  [{wave_name}] Đã tạo Batch Job thành công: {w_state['job_name']} (state={job_meta['state']})")
        if no_wait:
            log(f"  [{wave_name}] Chế độ --no-wait: thoát ngay. Chạy lại cùng lệnh sau để kiểm tra & tải kết quả.")
            return None, "pending"
    else:
        log(f"\n>>> [RESUME {wave_name}] Đang kiểm tra Batch Job đã nộp: {w_state['job_name']}")

    if no_wait:
        info = batch_client.get_job_status(w_state["job_name"])
        log(f"  [{wave_name}] Trạng thái hiện tại: {info['state']}")
        if info["state"] not in TERMINAL_JOB_STATES:
            return None, "pending"
    else:
        info = batch_client.wait_for_job(
            job_name=w_state["job_name"],
            poll_interval=poll_interval,
            log_fn=log,
            stop_event=stop_event,
        )
        if info["state"] not in TERMINAL_JOB_STATES:
            log(
                f"  [{wave_name}] Đã dừng poll do tín hiệu người dùng. "
                f"Job '{w_state['job_name']}' vẫn chạy trên cloud — chạy lại lệnh này để resume."
            )
            return None, "pending"

    if info["state"] not in SUCCESS_JOB_STATES:
        w_state["status"] = "failed"
        w_state["final_state"] = info["state"]
        w_state["error"] = info.get("error", "")
        _save_batch_state(state_path, state)
        log(
            f"  [{wave_name}] THẤT BẠI: state={info['state']} | error={info.get('error', '')}\n"
            f"  Gợi ý: chạy lại với --reset-wave {wave_name} sau khi khắc phục lỗi."
        )
        return None, "failed"

    out_dir = wave_dir / "outputs"
    downloaded_files = batch_client.download_job_outputs(
        job_meta=w_state.get("job_meta", {}),
        job_status_info=info,
        local_output_dir=out_dir,
    )
    results = parse_batch_output_jsonl(downloaded_files)
    ok_cnt = sum(1 for r in results.values() if r.ok)
    w_state["status"] = "completed"
    w_state["final_state"] = info["state"]
    w_state["output_files"] = [str(p) for p in downloaded_files]
    w_state["completed_at"] = datetime.now(timezone.utc).isoformat()
    w_state["parsed_total"] = len(results)
    w_state["parsed_ok"] = ok_cnt
    _save_batch_state(state_path, state)

    log(
        f"  [{wave_name}] HOÀN TẤT! Tải {len(downloaded_files)} file output -> "
        f"{ok_cnt}/{len(results)} dòng thành công."
    )
    return results, "completed"


# ---------------------------------------------------------------------------
# Stage 2 Runners: Gemini Batch Generation & Qwen Self-Hosted Generation
# ---------------------------------------------------------------------------

def _write_unjudged_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    tmp.replace(path)


def run_gemini_generation_branch(
    prepared_datasets: list[PreparedDataset],
    bundles: list[QuestionContextBundle],
    batch_client: GeminiBatchClient,
    output_dir: Path,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]] | None, str]:
    """Chạy toàn bộ Generation + extra steps cho nhánh Gemini qua Vertex/Gemini Batch (Wave 1 -> Wave 2)."""
    work_dir = output_dir / "batch_work"
    state_path = work_dir / "batch_state.json"
    unjudged_path = output_dir / "unjudged_results.jsonl"

    if args.fresh_batch and state_path.is_file():
        state_path.unlink()
        unjudged_path.unlink(missing_ok=True)
        log("  [GEMINI] --fresh-batch: đã xóa batch_state.json & unjudged_results.jsonl cũ.")

    state = _load_batch_state(state_path)
    if args.reset_wave and args.reset_wave in state.get("waves", {}):
        del state["waves"][args.reset_wave]
        _save_batch_state(state_path, state)
        log(f"  [GEMINI] --reset-wave: đã xóa trạng thái wave '{args.reset_wave}'.")

    # Wave 1
    wave1_items = build_wave1_requests(bundles)
    wave1_results, st1 = execute_or_resume_wave(
        wave_name="wave1_gen",
        model=args.model,
        items=wave1_items,
        batch_client=batch_client,
        work_dir=work_dir,
        state=state,
        state_path=state_path,
        poll_interval=args.poll_interval,
        no_wait=args.no_wait,
        stop_event=stop_event,
    )
    if st1 != "completed" or wave1_results is None:
        return None, st1

    # Optional consolidation waves (if astute_t > 1)
    last_con_results: dict[str, BatchItemResult] | None = None
    for step_idx in range(1, max(1, args.astute_t)):
        con_items = build_astute_consolidation_requests(
            bundles=bundles,
            wave1_results=wave1_results,
            prev_con_results=last_con_results,
            step_idx=step_idx,
        )
        last_con_results, st_con = execute_or_resume_wave(
            wave_name=f"wave2_con_{step_idx}",
            model=args.model,
            items=con_items,
            batch_client=batch_client,
            work_dir=work_dir,
            state=state,
            state_path=state_path,
            poll_interval=args.poll_interval,
            no_wait=args.no_wait,
            stop_event=stop_event,
        )
        if st_con != "completed" or last_con_results is None:
            return None, st_con

    # Wave 2 Final (ar_refine + astute_ans)
    wave2_items = build_wave2_final_requests(
        bundles=bundles,
        wave1_results=wave1_results,
        last_con_results=last_con_results,
        astute_t=args.astute_t,
    )
    wave2_results, st2 = execute_or_resume_wave(
        wave_name="wave2_final",
        model=args.model,
        items=wave2_items,
        batch_client=batch_client,
        work_dir=work_dir,
        state=state,
        state_path=state_path,
        poll_interval=args.poll_interval,
        no_wait=args.no_wait,
        stop_event=stop_event,
    )
    if st2 != "completed" or wave2_results is None:
        return None, st2

    gen_outputs = assemble_generation_outputs(
        bundles=bundles,
        wave1_results=wave1_results,
        wave2_results=wave2_results,
        last_con_results=last_con_results,
        astute_t=args.astute_t,
    )
    rag_method_by_ds = {p.name: p.rag_method for p in prepared_datasets}
    records = [
        build_unjudged_record(
            branch_name="gemini",
            model_name=args.model,
            bundle=b,
            rag_method=rag_method_by_ds[b.dataset],
            q_gens=gen_outputs[(b.dataset, b.sample.question_id)],
            args=args,
        )
        for b in bundles
    ]
    _write_unjudged_jsonl(unjudged_path, records)
    ok_all = sum(
        1 for r in records if all(r["predictions"][m]["ok"] for m in GENERATION_MODES)
    )
    log(
        f"\n[GEMINI GENERATION HOÀN TẤT] Đã lưu {len(records)} câu ({ok_all}/{len(records)} câu đủ 4 chế độ OK) "
        f"vào '{unjudged_path}'."
    )
    return records, "completed"


def _call_qwen_with_retry(
    fn,
    max_retries: int,
    label: str,
    stop_event: threading.Event,
):
    last_exc: Exception | None = None
    for attempt in range(max(1, max_retries + 1)):
        if stop_event.is_set():
            raise InterruptedError("Đã nhận tín hiệu dừng.")
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if attempt + 1 >= max(1, max_retries + 1):
                break
            wait_s = 2.0 * (2**attempt) + random.uniform(0.2, 1.0)
            log(f"  [Qwen Retry {attempt + 1}/{max_retries}] {label}: {type(exc).__name__}: {str(exc)[:140]} (chờ {wait_s:.1f}s)")
            if stop_event.wait(timeout=wait_s):
                raise InterruptedError("Đã nhận tín hiệu dừng.")
    assert last_exc is not None
    raise last_exc


def run_qwen_generation_branch(
    prepared_datasets: list[PreparedDataset],
    bundles: list[QuestionContextBundle],
    output_dir: Path,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> tuple[list[dict[str, Any]], str]:
    """Chạy song song toàn bộ 4 chế độ + extra steps của Qwen self-hosted (không chấm Judge), ghi checkpoint từng câu."""
    unjudged_path = output_dir / "unjudged_results.jsonl"
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.fresh_qwen:
        unjudged_path.unlink(missing_ok=True)
        log("  [QWEN] --fresh-qwen: đã xóa unjudged_results.jsonl cũ.")

    rag_method_by_ds = {p.name: p.rag_method for p in prepared_datasets}
    existing_map: dict[tuple[str, str], dict[str, Any]] = {}
    for row in load_jsonl_checkpoint(unjudged_path):
        ds = row.get("dataset")
        qid = row.get("question_id")
        if (
            ds
            and qid
            and row.get("retrieval", {}).get("retriever_name") == rag_method_by_ds.get(ds)
            and row.get("top_k") == args.top_k
            and row.get("astute_t") == args.astute_t
            and row.get("title_aware") is True
            and set(GENERATION_MODES).issubset(row.get("predictions", {}).keys())
            and all(row["predictions"][m].get("ok", True) for m in GENERATION_MODES)
        ):
            existing_map[(ds, qid)] = row

    pending = [b for b in bundles if (b.dataset, b.sample.question_id) not in existing_map]
    log(
        f"\n>>> [QWEN GENERATION] model={args.qwen_model} | workers={args.qwen_workers} | "
        f"resume={len(existing_map)}/{len(bundles)} | cần chạy={len(pending)} câu (4 modes + extra steps, chưa Judge)"
    )

    write_lock = threading.Lock()
    state_lock = threading.Lock()
    done_cnt = len(existing_map)
    t_start = time.perf_counter()
    interrupted = False
    tl = threading.local()

    def _get_qwen_gen_client() -> GenerationClient:
        gc = getattr(tl, "gen_client", None)
        if gc is None:
            ai = QwenAIClient(default_model=args.qwen_model, timeout=args.qwen_timeout)
            gc = GenerationClient(ai_client=ai, model=args.qwen_model, judge_model=args.qwen_model)
            tl.gen_client = gc
        return gc

    def _process_one(bundle: QuestionContextBundle) -> None:
        nonlocal done_cnt, interrupted
        if stop_event.is_set():
            interrupted = True
            return

        ds = bundle.dataset
        qid = bundle.sample.question_id
        q = bundle.sample.question
        gc = _get_qwen_gen_client()
        q_gens: dict[str, dict[str, Any]] = {}
        any_failed = False

        # 1. no_rag
        try:
            raw = _call_qwen_with_retry(
                lambda: gc.no_rag_generation(query=q),
                args.max_retries,
                f"qwen:{ds}:{qid}:no_rag",
                stop_event,
            )
            q_gens["no_rag"] = {"answer": extract_answer(raw), "raw_output": raw, "ok": True, "error": ""}
        except InterruptedError:
            interrupted = True
            return
        except Exception as exc:
            any_failed = True
            q_gens["no_rag"] = {"answer": "", "raw_output": "", "ok": False, "error": str(exc)}

        # 2. standard_rag
        try:
            raw = _call_qwen_with_retry(
                lambda: gc.naive_rag_generation(prompt=q, context=bundle.standard_context),
                args.max_retries,
                f"qwen:{ds}:{qid}:standard_rag",
                stop_event,
            )
            q_gens["standard_rag"] = {"answer": extract_answer(raw), "raw_output": raw, "ok": True, "error": ""}
        except InterruptedError:
            interrupted = True
            return
        except Exception as exc:
            any_failed = True
            q_gens["standard_rag"] = {"answer": "", "raw_output": "", "ok": False, "error": str(exc)}

        # 3. answer_refinement (đủ 2 bước: P_INIT -> P_REFINE)
        try:
            det = _call_qwen_with_retry(
                lambda: gc.answer_refinement_generation(
                    prompt=q, context=bundle.astute_context, return_details=True
                ),
                args.max_retries,
                f"qwen:{ds}:{qid}:answer_refinement",
                stop_event,
            )
            assert isinstance(det, dict)
            q_gens["answer_refinement"] = {
                "answer": det["answer"],
                "initial_answer": det.get("initial_answer", ""),
                "raw_output": det["raw_output"],
                "ok": True,
                "error": "",
            }
        except InterruptedError:
            interrupted = True
            return
        except Exception as exc:
            any_failed = True
            q_gens["answer_refinement"] = {"answer": "", "raw_output": "", "ok": False, "error": str(exc)}

        # 4. astute_rag (đủ P_GEN -> [P_CON] -> P_ANS)
        try:
            det = _call_qwen_with_retry(
                lambda: gc.astute_generation(
                    prompt=q, context=bundle.astute_context, t=args.astute_t, return_details=True
                ),
                args.max_retries,
                f"qwen:{ds}:{qid}:astute_rag",
                stop_event,
            )
            assert isinstance(det, dict)
            q_gens["astute_rag"] = {
                "answer": det["answer"],
                "internal_passage": det.get("internal_passage", ""),
                "raw_output": det["raw_output"],
                "ok": True,
                "error": "",
                **({"consolidated_context": det["consolidated_context"]} if "consolidated_context" in det else {}),
            }
        except InterruptedError:
            interrupted = True
            return
        except Exception as exc:
            any_failed = True
            q_gens["astute_rag"] = {"answer": "", "internal_passage": "", "raw_output": "", "ok": False, "error": str(exc)}

        rec = build_unjudged_record(
            branch_name="qwen",
            model_name=args.qwen_model,
            bundle=bundle,
            rag_method=rag_method_by_ds[ds],
            q_gens=q_gens,
            args=args,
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
                f"  [QWEN | {ds.upper():<8}] {local_done}/{len(bundles)} ({qid}) "
                f"| ~{sec_per_q:.1f}s/câu{err_tag}"
            )

    if pending:
        with ThreadPoolExecutor(max_workers=max(1, args.qwen_workers), thread_name_prefix="qwen-gen") as pool:
            futs = [pool.submit(_process_one, b) for b in pending]
            for fut in as_completed(futs):
                fut.result()

    ordered_records = [
        existing_map[(b.dataset, b.sample.question_id)]
        for b in bundles
        if (b.dataset, b.sample.question_id) in existing_map
    ]
    # Ghi gọn lại đúng thứ tự nếu đã xong 100% không lỗi
    if len(ordered_records) == len(bundles) and not interrupted:
        _write_unjudged_jsonl(unjudged_path, ordered_records)

    status = "pending" if interrupted or len(ordered_records) < len(bundles) else "completed"
    log(
        f"\n[QWEN GENERATION {'HOÀN TẤT' if status == 'completed' else 'TẠM DỪNG'}] "
        f"{len(ordered_records)}/{len(bundles)} câu đã lưu tại '{unjudged_path}'."
    )
    return ordered_records, status


# ---------------------------------------------------------------------------
# Stage 3: Combined Batch Judge (e.g. 800 câu = 3,200 reqs trong 1 Batch Job!)
# ---------------------------------------------------------------------------

def run_combined_judge_phase(
    branches: list[str],
    datasets: list[str],
    branch_dirs: dict[str, Path],
    shared_root: Path,
    batch_client: GeminiBatchClient,
    stop_event: threading.Event,
    args: argparse.Namespace,
) -> None:
    """Đọc unjudged_results.jsonl của mọi nhánh -> chấm 1 thể trong 1 Batch Job -> xuất fullresult.json & Excel."""
    ret_meta_path = shared_root / "shared_retrieval_summary.json"
    if not ret_meta_path.is_file():
        raise FileNotFoundError(
            f"Không tìm thấy '{ret_meta_path}'. Hãy chạy '--phase generate' trước khi chạy '--phase judge'."
        )
    ret_meta = json.loads(ret_meta_path.read_text(encoding="utf-8"))
    retrieval_summary = ret_meta["retrieval_summary"]
    overall_ret_summary = ret_meta["overall_retrieval_summary"]
    selected_rag_method = ret_meta["selected_overall_retriever"]
    labeled_counts = ret_meta.get("labeled_counts", {})

    unjudged_by_branch: dict[str, list[dict[str, Any]]] = {}
    for b_name in branches:
        u_path = branch_dirs[b_name] / "unjudged_results.jsonl"
        if not u_path.is_file():
            raise FileNotFoundError(
                f"Không tìm thấy '{u_path}' cho nhánh '{b_name}'. Hãy hoàn tất '--phase generate' trước."
            )
        rows = load_jsonl_checkpoint(u_path)
        # Khử trùng theo (dataset, question_id), giữ bản ghi mới nhất và lọc đúng datasets
        ds_set = set(datasets)
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for r in rows:
            if r.get("dataset") in ds_set:
                dedup[(r["dataset"], r["question_id"])] = r
        unjudged_by_branch[b_name] = list(dedup.values())

    total_qs = sum(len(v) for v in unjudged_by_branch.values())
    log(
        f"\n==================== [PHASE JUDGE: GOM {total_qs} CÂU VÀO 1 BATCH JOB] ===================="
    )
    for b_name, recs in unjudged_by_branch.items():
        log(f"  - Nhánh {b_name.upper():<6}: {len(recs)} câu (từ '{branch_dirs[b_name] / 'unjudged_results.jsonl'}')")

    judge_results: dict[str, BatchItemResult] | None = None
    judge_work_dir = shared_root / "judge_batch"
    judge_state_path = judge_work_dir / "batch_state.json"
    judge_state = _load_batch_state(judge_state_path)
    if args.reset_wave and args.reset_wave in judge_state.get("waves", {}):
        del judge_state["waves"][args.reset_wave]
        _save_batch_state(judge_state_path, judge_state)

    if not args.skip_judge:
        judge_items = build_combined_judge_requests(unjudged_by_branch)
        judge_results, st_j = execute_or_resume_wave(
            wave_name="wave3_judge_combined",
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
        model_name = recs[0].get("model", args.qwen_model if b_name == "qwen" else args.model) if recs else ""
        gen_sum, final_recs = apply_combined_judge_results(
            branch_name=b_name,
            records=recs,
            datasets=datasets,
            judge_results=judge_results,
        )
        full_result = {
            "metadata": {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "pipeline": "run_wiki18_batch.py",
                "suite": args.suite,
                "branch": b_name,
                "batch_backend": args.batch_backend,
                "model": model_name,
                "judge_model": None if args.skip_judge else args.judge_model,
                "skip_judge": args.skip_judge,
                "embedding_model": args.embedding_model,
                "title_aware": True,
                "retrievers": list(RETRIEVERS),
                "top_k": args.top_k,
                "astute_t": args.astute_t,
                "datasets": datasets,
                "labeled_counts": labeled_counts,
                "limit_per_dataset": args.limit,
                "selected_overall_retriever": selected_rag_method,
                "overall_retrieval_summary": overall_ret_summary,
                "chunk_score_scale": SCORE_SCALE_NORMALIZED,
                "judge_batch_wave": judge_state.get("waves", {}).get("wave3_judge_combined"),
            },
            "retrieval_summary": retrieval_summary,
            "generation_summary": gen_sum,
            "results": final_recs,
        }
        out_dir = branch_dirs[b_name]
        paths, console_summary = export_evaluation_outputs(
            output_dir=out_dir,
            full_result=full_result,
            datasets=datasets,
            retrieval_summary=retrieval_summary,
            generation_summary=gen_sum,
        )
        if args.run_analysis and final_recs:
            try:
                analysis_paths, _, _ = run_offline_analysis(
                    input_json=paths["fullresult"],
                    output_dir=out_dir,
                )
                paths.update(analysis_paths)
            except Exception as exc:
                log(f"  [Cảnh báo] Lỗi khi chạy offline analysis cho nhánh {b_name}: {exc}")

        log(
            f"\n================ HOÀN TẤT BÁO CÁO NHÁNH {b_name.upper()} ({model_name}) ================\n"
            f"{console_summary}\n"
            + "\n".join(f"  - {k}: {v}" for k, v in paths.items())
        )
        branch_summaries.append((b_name, model_name, out_dir, gen_sum))

    if len(branch_summaries) >= 2:
        lines = ["\n================ SO SÁNH OVERALL GIỮA CÁC NHÁNH MODEL ================"]
        for mode in GENERATION_MODES:
            lines.append(f"\n[{GENERATION_MODE_LABELS.get(mode, mode)}]")
            for b_name, m_name, o_dir, gen_sum in branch_summaries:
                em_v = [float(gen_sum[d][mode]["em"]) for d in datasets if gen_sum[d][mode]["em"] is not None]
                c_v = [float(gen_sum[d][mode]["correctness"]) for d in datasets if gen_sum[d][mode]["correctness"] is not None]
                f_v = [float(gen_sum[d][mode]["faithfulness"]) for d in datasets if gen_sum[d][mode]["faithfulness"] is not None]
                em_s = f"{sum(em_v)/len(em_v):.2f}" if em_v else "N/A"
                f_s = f"{sum(f_v)/len(f_v):.2f}" if f_v else "N/A"
                c_s = f"{sum(c_v)/len(c_v):.2f}" if c_v else "N/A"
                lines.append(
                    f"  - {b_name.upper():<7} ({m_name:<22}) | EM: {em_s:<4} | Faithfulness: {f_s:<4} | Correctness: {c_s:<4} | {o_dir}"
                )
        log("\n".join(lines))


# ---------------------------------------------------------------------------
# Dry-Run & Main Entrypoint
# ---------------------------------------------------------------------------

def run_batch_dry_run(datasets: list[str], branches: list[str], args: argparse.Namespace) -> None:
    """Chế độ --dry-run (0 API calls): kiểm tra dữ liệu, hạ tầng và dự toán kế hoạch."""
    log(
        f"\n==================== [BATCH DRY-RUN | suite={args.suite} | phase={args.phase} | "
        f"branches={','.join(branches)} | backend={args.batch_backend}] ===================="
    )
    if args.batch_backend == "gemini_api":
        from ai_client.vertex_client import _load_env, _resolve_ai_studio_api_key

        env = _load_env(".env")
        has_gen = "ĐÃ KHAI BÁO" if _resolve_ai_studio_api_key("gen", env) else "CHƯA KHAI BÁO"
        has_judge = "ĐÃ KHAI BÁO" if _resolve_ai_studio_api_key("judge", env) else "CHƯA KHAI BÁO"
        log(
            f"  [Check gemini_api] GEMINI_GEN_API_KEY={has_gen} | GEMINI_JUDGE_API_KEY={has_judge}"
        )
    elif args.batch_backend == "vertex_gcs":
        from ai_client.vertex_client import _load_env

        env = _load_env(".env")
        try:
            import google.cloud.storage  # noqa: F401
            gcs_pkg = "ĐÃ CÀI"
        except ImportError:
            gcs_pkg = "CHƯA CÀI -> chạy: pip install google-cloud-storage"
        proj = args.project or os.environ.get("GOOGLE_CLOUD_PROJECT") or os.environ.get("PLATFORM_PROJECT") or env.get("PLATFORM_PROJECT") or "CHƯA KHAI BÁO"
        loc = args.location or os.environ.get("GOOGLE_CLOUD_LOCATION") or os.environ.get("VERTEX_LOCATION") or env.get("VERTEX_LOCATION") or "us-central1"
        bucket = args.gcs_bucket or os.environ.get("GCS_BATCH_BUCKET") or env.get("GCS_BATCH_BUCKET") or "CHƯA KHAI BÁO"
        log(f"  [Check vertex_gcs] google-cloud-storage={gcs_pkg} | project={proj} | location={loc} | bucket={bucket}")

    total_q = 0
    total_embed_calls = 0
    for ds in datasets:
        cfg = get_dataset_config(ds, suite=args.suite)
        samples = load_test_samples(cfg["eval_path"], max_samples=args.limit)
        labeled = sum(1 for s in samples if s.relevant_doc_ids)
        index_dir = Path(args.index_root) / ds
        store = IndexStore(index_dir=str(index_dir))
        chunks = load_chunks(index_dir=str(index_dir), corpus_dir=cfg["corpus_dir"])
        has_idx = store.chunk_path.is_file() and store.embed_path.is_file()
        emb_calls = (0 if has_idx else math.ceil(len(chunks) / max(1, args.batch_size))) + math.ceil(
            len(samples) / max(1, args.batch_size)
        )
        total_embed_calls += emb_calls
        total_q += len(samples)
        log(
            f"  - {cfg['display_name']:<8} | Q={len(samples)} (labeled={labeled}) | "
            f"Chunks={len(chunks)} | Stage1 EmbedCalls≈{emb_calls} ({'cached' if has_idx else 'new'})"
        )

    log("\n--- KẾ HOẠCH THỰC THI ---")
    log(f"  Stage 1 (Shared Embed & Retrieval): ~{total_embed_calls} calls (batch_size={args.batch_size})")
    if "gemini" in branches:
        log(f"  Nhánh GEMINI (Batch): Wave 1 = {total_q * 4} reqs, Wave 2 = {total_q * 2} reqs (model={args.model})")
    if "qwen" in branches:
        log(f"  Nhánh QWEN (Song song): {total_q} câu × 4 modes + extra steps (model={args.qwen_model}, workers={args.qwen_workers})")
    if args.phase == "generate":
        log("  Pha Judge: CHƯA CHẠY (--phase generate) — sẽ gom toàn bộ sang 1 Batch Judge duy nhất khi chạy --phase judge.")
    else:
        log(f"  Wave 3 Judge gộp ({total_q * len(branches)} câu): {total_q * len(branches) * 4} reqs (1 Batch Job, model={args.judge_model})")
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

    log("=== KHỞI ĐỘNG PIPELINE BATCH SONG SONG (run_wiki18_batch.py) ===")
    log(
        f"  Phase={args.phase} | Suite={args.suite} | Branches={','.join(branches)} | "
        f"Datasets={','.join(datasets)} (limit={args.limit}, top_k={args.top_k})"
    )
    log(
        f"  Backend={args.batch_backend} | Gemini={args.model} | Qwen={args.qwen_model} | "
        f"Judge={args.judge_model} | Embed={args.embedding_model}"
    )

    if args.dry_run:
        run_batch_dry_run(datasets=datasets, branches=branches, args=args)
        return

    embed_limiter = configure_global_vertex_limiter(
        RateLimitConfig(
            max_rpm=args.embed_rpm,
            max_concurrency=1,
            min_interval_seconds=max(0.8, 60.0 / max(1.0, args.embed_rpm) * 0.5),
        ),
        log_fn=log,
    )
    assert embed_limiter is not None

    stop_event = threading.Event()

    def _handle_signal(signum: int, _frame: object) -> None:
        if not stop_event.is_set():
            log(f"\n[SIGNAL {signum}] Dừng mềm — các checkpoint Qwen và Batch Job đã nộp đều được bảo toàn.")
            stop_event.set()
            embed_limiter.stop(f"Nhận tín hiệu dừng ({signum}).")

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    def _make_batch_client(role: str) -> GeminiBatchClient:
        return GeminiBatchClient(
            backend=args.batch_backend,
            gcs_bucket=args.gcs_bucket,
            gcs_prefix=args.gcs_prefix,
            project=args.project,
            location=args.location,
            rate_limiter=embed_limiter,
            role=role,
        )

    # Nếu chỉ chạy --phase judge: đọc thẳng unjudged_results.jsonl của các nhánh rồi chấm 1 thể
    if args.phase == "judge":
        judge_batch_client = _make_batch_client("judge")
        run_combined_judge_phase(
            branches=branches,
            datasets=datasets,
            branch_dirs=branch_dirs,
            shared_root=shared_root,
            batch_client=judge_batch_client,
            stop_event=stop_event,
            args=args,
        )
        return

    embed_batch_client = _make_batch_client("embed")
    gen_batch_client = _make_batch_client("gen") if "gemini" in branches else None
    judge_batch_client = _make_batch_client("judge") if args.phase == "all" else None

    # ---------------- STAGE 1: SHARED RETRIEVAL ----------------
    t0 = time.perf_counter()
    active_dirs = [branch_dirs[b] for b in branches]
    prepared_datasets: list[PreparedDataset] = []
    try:
        for ds in datasets:
            if stop_event.is_set():
                return
            prepared_datasets.append(
                prepare_dataset_for_batch(
                    dataset_name=ds,
                    branch_output_dirs=active_dirs,
                    batch_client=embed_batch_client,
                    vertex_limiter=embed_limiter,
                    args=args,
                )
            )
    except FatalAPIError as exc:
        log(f"\n[DỪNG AN TOÀN Ở STAGE 1] {exc}")
        return

    retrieval_summary = {p.name: p.ret_summary for p in prepared_datasets}
    best_overall_method, overall_ret_summary = pick_best_overall_retrieval_method(
        retrieval_summary=retrieval_summary,
        datasets=datasets,
        selection_metric=args.selection_metric,
    )
    selected_rag_method = (
        best_overall_method if args.rag_retriever == "auto" else args.rag_retriever
    )
    for prepared in prepared_datasets:
        prepared.rag_method = selected_rag_method
        prepared.retrieved_for_rag = prepared.retrieved_cache[selected_rag_method]

    shared_root.mkdir(parents=True, exist_ok=True)
    shared_ret_path = shared_root / "shared_retrieval_summary.json"
    shared_ret_path.write_text(
        json.dumps(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "suite": args.suite,
                "datasets": datasets,
                "top_k": args.top_k,
                "selected_overall_retriever": selected_rag_method,
                "labeled_counts": {p.name: p.labeled_count for p in prepared_datasets},
                "overall_retrieval_summary": overall_ret_summary,
                "retrieval_summary": retrieval_summary,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    log(
        f"\n[Stage 1 xong trong {time.perf_counter() - t0:.1f}s] "
        f"Chốt Retriever Overall: {selected_rag_method.upper()}"
    )
    for method in RETRIEVERS:
        s = overall_ret_summary[method]
        mark = " <-- CHỌN" if method == selected_rag_method else ""
        log(
            f"  - {method.upper():<6} | All(H={s['hit_rate']:.4f}, P={s['precision']:.4f}, R={s['recall']:.4f}) "
            f"| Labeled(H={s['hit_rate_labeled']:.4f}, R={s['recall_labeled']:.4f}){mark}"
        )

    if args.retrieval_only:
        log("[--retrieval-only] Hoàn tất Stage 1.")
        return

    # ---------------- STAGE 2: PARALLEL GENERATION (NO JUDGE) ----------------
    bundles = build_question_bundles(prepared_datasets)
    log(
        f"\n==================== [STAGE 2: CHẠY SONG SONG GENERATION ({', '.join(b.upper() for b in branches)})] ===================="
    )

    branch_gen_statuses: dict[str, str] = {}

    def _run_branch_gen(b_name: str) -> tuple[str, str]:
        try:
            if b_name == "gemini":
                assert gen_batch_client is not None
                _, st = run_gemini_generation_branch(
                    prepared_datasets=prepared_datasets,
                    bundles=bundles,
                    batch_client=gen_batch_client,
                    output_dir=branch_dirs["gemini"],
                    stop_event=stop_event,
                    args=args,
                )
                return b_name, st
            if b_name == "qwen":
                _, st = run_qwen_generation_branch(
                    prepared_datasets=prepared_datasets,
                    bundles=bundles,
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
        with ThreadPoolExecutor(max_workers=len(branches), thread_name_prefix="gen-branch") as pool:
            futs = [pool.submit(_run_branch_gen, b_name) for b_name in branches]
            for fut in as_completed(futs):
                b_name, st = fut.result()
                branch_gen_statuses[b_name] = st

    log(f"\n[KẾT THÚC STAGE 2 GENERATION] Trạng thái từng nhánh: {branch_gen_statuses}")
    if args.phase == "generate":
        log(
            "\n[--phase generate HOÀN TẤT] Chưa chấm Judge và chưa xuất báo cáo theo yêu cầu.\n"
            f"  Để chấm gộp cả {len(bundles) * len(branches)} câu ({len(bundles) * len(branches) * 4} prompts) "
            "trong 1 Batch Job duy nhất + xuất full báo cáo, chạy:\n"
            f"  python run_wiki18_batch.py --phase judge --branches {' '.join(branches)} --run-analysis"
        )
        return

    if any(st != "completed" for st in branch_gen_statuses.values()):
        log("[DỪNG TRƯỚC PHASE JUDGE] Có nhánh chưa hoàn tất Generation -> chạy lại lệnh để tiếp tục.")
        return

    # ---------------- STAGE 3: COMBINED JUDGE BATCH (chỉ khi --phase all) ----------------
    assert judge_batch_client is not None
    run_combined_judge_phase(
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

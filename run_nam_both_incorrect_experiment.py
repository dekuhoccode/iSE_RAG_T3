from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import signal
import threading
import time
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
    SUCCESS_JOB_STATES,
    TERMINAL_JOB_STATES,
    parse_batch_output_jsonl,
    write_batch_input_jsonl,
)
from eval.analyze_results import run_offline_analysis
from eval.metrics import calc_exact_match, extract_answer
from eval.reporter import export_evaluation_outputs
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
from schema import format_chunk_text_with_title

# =============================================================================
# Cấu hình mặc định cho thí nghiệm đề xuất bởi Nam (Both_Incorrect Re-run)
# =============================================================================

DEFAULT_BASELINE_GEMINI = (
    "outputs_benchmark/2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged/fullresult.json"
)
DEFAULT_BASELINE_QWEN = (
    "outputs_benchmark/2026-12-20_23-14-44_qwen3-14b_400q_temp0/fullresult.json"
)
DEFAULT_OUTPUT_DIR = (
    "outputs_benchmark/2026-12-24_nam_both_incorrect_rerun_gemini_59q"
)

DEFAULT_MODEL = "gemini-3.1-flash-lite"
DEFAULT_JUDGE_MODEL = "gemini-3.8-flash"
DEFAULT_LOCATION = "global"
DEFAULT_GCS_PREFIX = "nam_both_incorrect_rerun_20261224"
DEFAULT_TEMPERATURE = 0.0
DEFAULT_CORRECTNESS_THRESHOLD = 0.8
DEFAULT_ASTUTE_T = 1

MODES: tuple[str, ...] = ("no_rag", "standard_rag", "astute_rag")
MODE_LABELS: dict[str, str] = {
    "no_rag": "No RAG",
    "standard_rag": "Standard RAG",
    "astute_rag": "ASTUTE RAG",
}
DATASET_ORDER: tuple[str, ...] = ("nq", "triviaqa", "bioasq_short", "popqa")
DATASET_LABELS: dict[str, str] = {
    "nq": "NQ",
    "triviaqa": "TriviaQA",
    "bioasq_short": "BioASQ-Short",
    "popqa": "PopQA",
}

# Prompt cũ trên đợt 19/12 (nq, triviaqa, popqa) để lưu đối chiếu minh bạch
OLD_NAIVE_RAG_PROMPT_19_12 = (
    "Use the following context to answer the question concisely.\n"
    "If the context does not contain the answer, say you do not know.\n"
    "Place only the concise final answer between <ANSWER> and </ANSWER> tags.\n\n"
    "Context:\n{context}\n\n"
    "Question: {question}\n"
    "Response:"
)

# Prompt MỚI theo đề nghị của Nam:
# 1) No RAG: suy nghĩ kỹ hơn, dùng tri thức nội tại, hạn chế "I don't know", có căn cứ, không bịa.
NO_RAG_PROMPT_V2 = (
    "Answer the following question accurately using your own internal knowledge.\n\n"
    "Instructions:\n"
    "* Think carefully step by step before answering: recall relevant facts from your internal knowledge, "
    "verify key details, and consider the most likely entity or interpretation if the question is brief or ambiguous.\n"
    "* Make a genuine effort to provide a well-grounded answer based on what you reliably know, and avoid "
    "defaulting to 'I don't know' unless you genuinely have no reliable knowledge to support an answer.\n"
    "* Do NOT fabricate, guess randomly, or invent unsupported facts. Only state 'I don't know' if you truly "
    "lack reliable internal knowledge about the question.\n"
    "* After brief reasoning, place ONLY the concise, well-supported final answer inside a single <ANSWER> and </ANSWER> tag pair at the very end.\n\n"
    "Question: {question}\n"
    "Response:"
)

# 2) Standard RAG: hạn chế "I don't know", cố gắng trả lời có căn cứ từ ngữ cảnh truy xuất, không bịa.
STANDARD_RAG_PROMPT_V2 = (
    "Use ONLY the following context to answer the question accurately and concisely. "
    "Do not use outside knowledge or fabricate unsupported facts.\n\n"
    "Instructions:\n"
    "* Carefully examine all passages in the context and synthesize any direct or clearly implied evidence "
    "that helps answer the question.\n"
    "* Avoid prematurely answering 'I don't know' when the context contains relevant clues or supports a "
    "well-grounded inference (including reasonable Yes/No conclusions supported by the passages).\n"
    "* Keep your answer strictly grounded in the provided context; do NOT invent facts, names, or claims "
    "that are not supported by the passages.\n"
    "* State 'I don't know' ONLY if the context is completely irrelevant or provides no usable basis at all "
    "to answer the question.\n"
    "* Place only the concise, well-grounded final answer between <ANSWER> and </ANSWER> tags.\n\n"
    "Context:\n{context}\n\n"
    "Question: {question}\n"
    "Response:"
)

_ABSTENTION_RE = re.compile(
    r"(?:\bi\s+(?:don['\u2019]t|do\s+not)\s+know\b|"
    r"\bdo\s+not\s+know\b|"
    r"\bnot\s+(?:enough|sufficient)\s+information\b|"
    r"\bcontext\s+does\s+not\s+(?:contain|provide|mention|specify|state)\b|"
    r"\bcannot\s+(?:be\s+)?(?:determined|answered)\s+from\s+the\s+(?:provided\s+)?context\b|"
    r"\bno\s+information\s+(?:is\s+)?(?:provided|available)\b|"
    r"\bnot\s+possible\s+to\s+(?:determine|answer)\b)",
    flags=re.IGNORECASE,
)
_ANSWER_TAG_RE = re.compile(r"<ANSWER>(.*?)</ANSWER>", flags=re.DOTALL | re.IGNORECASE)
_STEP1_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*1\b", flags=re.IGNORECASE)
_STEP2_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*2\b", flags=re.IGNORECASE)
_STEP3_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*3\b", flags=re.IGNORECASE)
_ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def log(msg: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def is_idk_answer(answer: str) -> bool:
    return bool(_ABSTENTION_RE.search(answer or ""))


def sanitize_excel(val: Any, max_chars: int = 32000) -> str:
    if val is None:
        return ""
    s = _ILLEGAL_XML_RE.sub("", str(val))
    if len(s) > max_chars:
        s = s[: max_chars - 16].rstrip() + "\n... [truncated]"
    return s


def safe_float(val: Any, default: float = 0.0) -> float:
    if val is None:
        return default
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def safe_opt_float(val: Any) -> float | None:
    if val is None:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def mean_or_none(vals: list[float | None]) -> float | None:
    clean = [float(v) for v in vals if v is not None]
    return (sum(clean) / len(clean)) if clean else None


def fmt_num(val: float | None, digits: int = 3) -> str:
    if val is None:
        return "N/A"
    return f"{val:.{digits}f}"


def fmt_delta(new_val: float | None, old_val: float | None, digits: int = 3) -> str:
    if new_val is None or old_val is None:
        return "N/A"
    d = new_val - old_val
    return f"{d:+.{digits}f}"


def fmt_pct(num: int, den: int) -> str:
    if den <= 0:
        return "0.0%"
    return f"{(num / den) * 100.0:.1f}%"


def format_gt_with_aliases(ground_truth: str, aliases: list[str]) -> str:
    extra = [
        a.strip()
        for a in (aliases or [])
        if a and a.strip().lower() != (ground_truth or "").strip().lower()
    ]
    unique_extra = list(dict.fromkeys(extra))
    if not unique_extra:
        return ground_truth
    return f"{ground_truth} (accepted aliases: {', '.join(unique_extra[:15])})"


def classify_grounding_bucket(answer: str, faith: float | None, corr: float, threshold: float) -> str:
    if is_idk_answer(answer):
        return "IDK_Abstention"
    if faith is None:
        return "N/A"
    if faith >= 0.8:
        return "Faithful_Ge_0.8"
    if faith >= 0.5:
        return "Partial_0.5_0.8"
    if corr >= threshold:
        return "Memory_Leak_Right_Faith_Lt_0.5"
    return "Hallucination_Wrong_Faith_Lt_0.5"


def classify_conflict(no_ok: bool, std_ok: bool) -> str:
    if no_ok and std_ok:
        return "Both_Correct"
    if (not no_ok) and std_ok:
        return "Only_RAG_Correct"
    if no_ok and (not std_ok):
        return "Only_NoRAG_Correct"
    return "Both_Incorrect"


def classify_transition(old_ok: bool, new_ok: bool) -> str:
    if (not old_ok) and new_ok:
        return "Fixed"
    if old_ok and new_ok:
        return "Kept_Correct"
    if old_ok and (not new_ok):
        return "Broken"
    return "Still_Wrong"


# =============================================================================
# 1. Trích xuất tập câu Both_Incorrect từ benchmark hiện có (không sửa file cũ)
# =============================================================================


def select_both_incorrect_records(
    baseline_path: Path,
    threshold: float = DEFAULT_CORRECTNESS_THRESHOLD,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Đọc fullresult.json hiện có và lọc các câu mà cả No RAG và Standard RAG đều sai (Correctness < threshold)."""
    raw = json.loads(baseline_path.read_text(encoding="utf-8"))
    all_results: list[dict[str, Any]] = list(raw.get("results") or [])

    selected: list[dict[str, Any]] = []
    em_both_wrong_ids: list[str] = []
    corr_both_wrong_ids: list[str] = []
    only_in_corr_ids: list[str] = []
    only_in_em_ids: list[str] = []

    for r in all_results:
        ds = str(r.get("dataset") or "").lower()
        qid = str(r.get("question_id") or "")
        key = f"{ds}::{qid}"
        nr_m = (r.get("predictions") or {}).get("no_rag", {}).get("metrics") or {}
        sr_m = (r.get("predictions") or {}).get("standard_rag", {}).get("metrics") or {}

        nr_corr = safe_float(nr_m.get("correctness"), 0.0)
        sr_corr = safe_float(sr_m.get("correctness"), 0.0)
        nr_em = safe_float(nr_m.get("em"), 0.0)
        sr_em = safe_float(sr_m.get("em"), 0.0)

        is_bi_corr = (nr_corr < threshold) and (sr_corr < threshold)
        is_bi_em = (nr_em < 1.0) and (sr_em < 1.0)

        if is_bi_corr:
            corr_both_wrong_ids.append(key)
            selected.append(r)
        if is_bi_em:
            em_both_wrong_ids.append(key)
        if is_bi_corr and not is_bi_em:
            only_in_corr_ids.append(key)
        if is_bi_em and not is_bi_corr:
            only_in_em_ids.append(key)

    by_dataset: dict[str, int] = {}
    for ds in DATASET_ORDER:
        cnt = sum(1 for r in selected if str(r.get("dataset") or "").lower() == ds)
        if cnt:
            by_dataset[ds] = cnt
    for r in selected:
        ds = str(r.get("dataset") or "").lower()
        if ds not in by_dataset:
            by_dataset[ds] = sum(1 for x in selected if str(x.get("dataset") or "").lower() == ds)

    selection_summary = {
        "baseline_path": str(baseline_path),
        "baseline_sha256": sha256_file(baseline_path),
        "baseline_total_questions": len(all_results),
        "selection_criterion": f"no_rag.correctness < {threshold} AND standard_rag.correctness < {threshold}",
        "selected_count": len(selected),
        "by_dataset": by_dataset,
        "alternative_em_criterion_count": len(em_both_wrong_ids),
        "intersection_corr_and_em_count": len(set(corr_both_wrong_ids) & set(em_both_wrong_ids)),
        "only_in_corr_criterion_count": len(only_in_corr_ids),
        "only_in_corr_criterion_ids": only_in_corr_ids,
        "only_in_em_criterion_count": len(only_in_em_ids),
        "only_in_em_criterion_note": (
            "Các câu này bị EM==0 do lệch định dạng chuỗi (vd: 'Shinzo Abe' vs 'Prime Minister Shinzo Abe', "
            "'HER2' vs 'HER-2'), thực tế LLM Judge đã chấm đúng ngữ nghĩa (Correctness >= 0.8) ở ít nhất 1 trong 2 baseline."
        ),
    }
    return selected, selection_summary, raw


def build_question_list_payload(
    selected: list[dict[str, Any]],
    selection_summary: dict[str, Any],
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for idx, r in enumerate(selected, start=1):
        preds = r.get("predictions") or {}
        nr = preds.get("no_rag") or {}
        sr = preds.get("standard_rag") or {}
        ast = preds.get("astute_rag") or {}
        ret = r.get("retrieval") or {}
        gt = r.get("ground_truth") or {}
        rows.append(
            {
                "index": idx,
                "dataset": r["dataset"],
                "question_id": r["question_id"],
                "question_type": r.get("question_type", ""),
                "question": r["question"],
                "ground_truth": gt.get("value", ""),
                "aliases": gt.get("aliases", []),
                "target_doc_ids": gt.get("target_doc_ids", []),
                "retrieval_hit": bool(ret.get("hit", False)),
                "retrieval_precision": safe_float(ret.get("precision"), 0.0),
                "has_gold_chunk": bool(ret.get("has_gold_chunk", False)),
                "old_no_rag": {
                    "answer": nr.get("answer", ""),
                    "is_idk": is_idk_answer(nr.get("answer", "")),
                    "em": safe_float((nr.get("metrics") or {}).get("em"), 0.0),
                    "correctness": safe_float((nr.get("metrics") or {}).get("correctness"), 0.0),
                },
                "old_standard_rag": {
                    "answer": sr.get("answer", ""),
                    "is_idk": is_idk_answer(sr.get("answer", "")),
                    "em": safe_float((sr.get("metrics") or {}).get("em"), 0.0),
                    "faithfulness": safe_opt_float((sr.get("metrics") or {}).get("faithfulness")),
                    "correctness": safe_float((sr.get("metrics") or {}).get("correctness"), 0.0),
                },
                "old_astute_rag": {
                    "answer": ast.get("answer", ""),
                    "is_idk": is_idk_answer(ast.get("answer", "")),
                    "em": safe_float((ast.get("metrics") or {}).get("em"), 0.0),
                    "faithfulness": safe_opt_float((ast.get("metrics") or {}).get("faithfulness")),
                    "correctness": safe_float((ast.get("metrics") or {}).get("correctness"), 0.0),
                },
            }
        )
    return {
        "metadata": selection_summary,
        "questions": rows,
    }


def save_question_list_files(
    out_dir: Path,
    payload: dict[str, Any],
    json_filename: str,
    csv_filename: str | None = None,
) -> tuple[Path, Path | None]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / json_filename
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_path: Path | None = None
    if csv_filename:
        csv_path = out_dir / csv_filename
        fieldnames = [
            "index",
            "dataset",
            "question_id",
            "question_type",
            "question",
            "ground_truth",
            "retrieval_hit",
            "retrieval_precision",
            "has_gold_chunk",
            "old_no_rag_answer",
            "old_no_rag_em",
            "old_no_rag_corr",
            "old_std_rag_answer",
            "old_std_rag_idk",
            "old_std_rag_em",
            "old_std_rag_faith",
            "old_std_rag_corr",
            "old_astute_answer",
            "old_astute_em",
            "old_astute_faith",
            "old_astute_corr",
        ]
        with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in payload["questions"]:
                writer.writerow(
                    {
                        "index": row["index"],
                        "dataset": row["dataset"],
                        "question_id": row["question_id"],
                        "question_type": row["question_type"],
                        "question": row["question"],
                        "ground_truth": row["ground_truth"],
                        "retrieval_hit": row["retrieval_hit"],
                        "retrieval_precision": row["retrieval_precision"],
                        "has_gold_chunk": row["has_gold_chunk"],
                        "old_no_rag_answer": row["old_no_rag"]["answer"],
                        "old_no_rag_em": row["old_no_rag"]["em"],
                        "old_no_rag_corr": row["old_no_rag"]["correctness"],
                        "old_std_rag_answer": row["old_standard_rag"]["answer"],
                        "old_std_rag_idk": row["old_standard_rag"]["is_idk"],
                        "old_std_rag_em": row["old_standard_rag"]["em"],
                        "old_std_rag_faith": row["old_standard_rag"]["faithfulness"],
                        "old_std_rag_corr": row["old_standard_rag"]["correctness"],
                        "old_astute_answer": row["old_astute_rag"]["answer"],
                        "old_astute_em": row["old_astute_rag"]["em"],
                        "old_astute_faith": row["old_astute_rag"]["faithfulness"],
                        "old_astute_corr": row["old_astute_rag"]["correctness"],
                    }
                )
    return json_path, csv_path


# =============================================================================
# 2. Batch Wave Builder & Metadata Extractor (Vertex AI Batch - vertex_gcs)
# =============================================================================


def make_key(dataset: str, qid: str, step: str) -> str:
    return f"{dataset}::{qid}::{step}"


def build_contexts_for_record(record: dict[str, Any]) -> tuple[str, list[str], str, str]:
    """Tái sử dụng chính xác 100% top-5 chunks từ baseline fullresult.json (0 retrieval drift)."""
    chunks = (record.get("retrieval") or {}).get("chunks") or []
    titled_passages: list[str] = []
    judge_sources: list[str] = []
    for c in chunks:
        c_title = str(c.get("title") or "")
        c_text = str(c.get("text") or "")
        titled_text = format_chunk_text_with_title(c_title, c_text)
        titled_passages.append(titled_text)
        judge_sources.append(f"[{c.get('doc_id', '')}] {titled_text}")

    gt = record.get("ground_truth") or {}
    judge_gt = format_gt_with_aliases(str(gt.get("value") or ""), list(gt.get("aliases") or []))
    return "\n\n".join(titled_passages), titled_passages, "\n\n".join(judge_sources), judge_gt


def parse_batch_usage_metadata(jsonl_paths: list[Path]) -> dict[str, dict[str, Any]]:
    """Trích xuất usageMetadata & finishReason từ raw predictions_*.jsonl của Vertex Batch."""
    meta_by_key: dict[str, dict[str, Any]] = {}
    for path in jsonl_paths:
        if not path.is_file():
            continue
        for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            key = str(obj.get("custom_id") or obj.get("key") or "").strip()
            if not key:
                continue
            resp = obj.get("response") or {}
            usage = resp.get("usageMetadata") or {}
            cands = resp.get("candidates") or []
            finish_reason = ""
            if cands and isinstance(cands[0], dict):
                finish_reason = str(cands[0].get("finishReason") or cands[0].get("finish_reason") or "")
            meta_by_key[key] = {
                "finish_reason": finish_reason,
                "usage": {
                    "prompt_tokens": usage.get("promptTokenCount"),
                    "completion_tokens": usage.get("candidatesTokenCount"),
                    "thoughts_tokens": usage.get("thoughtsTokenCount"),
                    "total_tokens": usage.get("totalTokenCount"),
                },
            }
    return meta_by_key


def load_batch_state(state_path: Path) -> dict[str, Any]:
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


def save_batch_state(state_path: Path, state: dict[str, Any]) -> None:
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
    stop_event: threading.Event,
) -> tuple[dict[str, BatchItemResult], dict[str, dict[str, Any]], dict[str, Any]]:
    """Nộp hoặc resume 1 Wave Vertex AI Batch Job và trả về (results, usage_meta, wave_state)."""
    wave_dir = work_dir / wave_name
    wave_dir.mkdir(parents=True, exist_ok=True)
    waves_map: dict[str, Any] = state.setdefault("waves", {})
    w_state: dict[str, Any] = waves_map.get(wave_name, {})

    if w_state.get("status") == "completed":
        out_files = [Path(p) for p in w_state.get("output_files", []) if Path(p).is_file()]
        if out_files:
            results = parse_batch_output_jsonl(out_files)
            usage_meta = parse_batch_usage_metadata(out_files)
            log(
                f"  [{wave_name}] Tái sử dụng kết quả đã hoàn tất cục bộ "
                f"({len(results)}/{w_state.get('num_requests', len(items))} dòng, 0 API calls)."
            )
            return results, usage_meta, w_state

    if not w_state.get("job_name"):
        input_jsonl = wave_dir / "input.jsonl"
        write_batch_input_jsonl(items, input_jsonl, backend=batch_client.backend)
        size_kb = input_jsonl.stat().st_size / 1024.0
        log(
            f">>> [SUBMIT {wave_name}] Gửi {len(items)} requests ({size_kb:.1f} KB) "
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
        save_batch_state(state_path, state)
        log(f"  [{wave_name}] Đã nộp job: {w_state['job_name']} (state={job_meta['state']})")
    else:
        log(f">>> [RESUME {wave_name}] Tiếp tục theo dõi job: {w_state['job_name']}")

    info = batch_client.wait_for_job(
        job_name=w_state["job_name"],
        poll_interval=poll_interval,
        log_fn=log,
        stop_event=stop_event,
    )
    if info["state"] not in TERMINAL_JOB_STATES:
        raise InterruptedError(f"Wave {wave_name} bị ngắt trước khi hoàn tất (job={w_state['job_name']}).")

    if info["state"] not in SUCCESS_JOB_STATES:
        w_state["status"] = "failed"
        w_state["final_state"] = info["state"]
        w_state["error"] = info.get("error", "")
        save_batch_state(state_path, state)
        raise RuntimeError(f"Wave {wave_name} THẤT BẠI: state={info['state']} | error={info.get('error', '')}")

    out_dir = wave_dir / "outputs"
    downloaded_files = batch_client.download_job_outputs(
        job_meta=w_state.get("job_meta", {}),
        job_status_info=info,
        local_output_dir=out_dir,
    )
    results = parse_batch_output_jsonl(downloaded_files)
    usage_meta = parse_batch_usage_metadata(downloaded_files)
    ok_cnt = sum(1 for r in results.values() if r.ok)
    w_state["status"] = "completed"
    w_state["final_state"] = info["state"]
    w_state["output_files"] = [str(p) for p in downloaded_files]
    w_state["ok_count"] = ok_cnt
    w_state["total_returned"] = len(results)
    w_state["completed_at"] = datetime.now(timezone.utc).isoformat()
    save_batch_state(state_path, state)
    log(f"  [{wave_name}] HOÀN TẤT: {ok_cnt}/{len(items)} OK (tải về {len(downloaded_files)} file).")
    return results, usage_meta, w_state


# =============================================================================
# 3. Tổng hợp số liệu, xuất Full Result từng phương pháp & Báo cáo So sánh
# =============================================================================


def sum_usage(*usages: dict[str, Any]) -> dict[str, int | None]:
    out: dict[str, int | None] = {}
    for k in ("prompt_tokens", "completion_tokens", "thoughts_tokens", "total_tokens"):
        vals = [int(u[k]) for u in usages if isinstance(u, dict) and u.get(k) is not None]
        out[k] = sum(vals) if vals else None
    return out


def compute_subset_retrieval_summary(
    selected: list[dict[str, Any]],
    datasets: list[str],
) -> dict[str, dict[str, dict[str, float]]]:
    summary: dict[str, dict[str, dict[str, float]]] = {}
    for ds in datasets:
        sub = [r for r in selected if r["dataset"] == ds]
        summary[ds] = {}
        for m in ("bm25", "dense", "hybrid"):
            hits, precs, recs = [], [], []
            for r in sub:
                am = ((r.get("retrieval") or {}).get("all_methods") or {}).get(m)
                if am is not None:
                    hits.append(1.0 if am.get("hit") else 0.0)
                    precs.append(safe_float(am.get("precision"), 0.0))
                    recs.append(safe_float(am.get("recall"), 0.0))
                elif m == "dense":
                    ret = r.get("retrieval") or {}
                    hits.append(1.0 if ret.get("hit") else 0.0)
                    precs.append(safe_float(ret.get("precision"), 0.0))
                    recs.append(safe_float(ret.get("recall"), 0.0))
            summary[ds][m] = {
                "hit_rate": (sum(hits) / len(hits)) if hits else 0.0,
                "precision": (sum(precs) / len(precs)) if precs else 0.0,
                "recall": (sum(recs) / len(recs)) if recs else 0.0,
            }
    return summary


def compute_mode_stats(
    records: list[dict[str, Any]],
    mode: str,
    threshold: float,
) -> dict[str, Any]:
    n = len(records)
    ems: list[float] = []
    corrs: list[float] = []
    faiths: list[float] = []
    corr_pass = 0
    em_pass = 0
    idk_cnt = 0
    word_lens: list[int] = []
    tag_present = 0
    trunc_cnt = 0
    buckets: dict[str, int] = {
        "IDK_Abstention": 0,
        "Faithful_Ge_0.8": 0,
        "Partial_0.5_0.8": 0,
        "Memory_Leak_Right_Faith_Lt_0.5": 0,
        "Hallucination_Wrong_Faith_Lt_0.5": 0,
        "N/A": 0,
    }
    for r in records:
        pred = (r.get("predictions") or {}).get(mode) or {}
        ans = str(pred.get("answer") or "")
        raw_out = str(pred.get("raw_output") or "")
        m = pred.get("metrics") or {}
        em = safe_float(m.get("em"), 0.0)
        corr = safe_float(m.get("correctness"), 0.0)
        faith = safe_opt_float(m.get("faithfulness"))
        ems.append(em)
        corrs.append(corr)
        if faith is not None:
            faiths.append(faith)
        if corr >= threshold:
            corr_pass += 1
        if em >= 1.0:
            em_pass += 1
        if is_idk_answer(ans):
            idk_cnt += 1
        word_lens.append(len(ans.split()))
        if _ANSWER_TAG_RE.search(raw_out):
            tag_present += 1
        if str(pred.get("finish_reason") or "").upper() == "MAX_TOKENS":
            trunc_cnt += 1
        b = classify_grounding_bucket(ans, faith, corr, threshold)
        buckets[b] = buckets.get(b, 0) + 1

    return {
        "n": n,
        "em": (sum(ems) / n) if n else 0.0,
        "em_pass": em_pass,
        "correctness": (sum(corrs) / n) if n else 0.0,
        "corr_pass": corr_pass,
        "corr_pass_rate": (corr_pass / n) if n else 0.0,
        "faithfulness": (sum(faiths) / len(faiths)) if faiths else None,
        "idk_count": idk_cnt,
        "idk_rate": (idk_cnt / n) if n else 0.0,
        "avg_answer_words": (sum(word_lens) / n) if n else 0.0,
        "answer_tag_count": tag_present,
        "truncated_count": trunc_cnt,
        "grounding_buckets": buckets,
    }


def export_per_method_fullresults(
    out_dir: Path,
    new_records: list[dict[str, Any]],
    old_by_key: dict[tuple[str, str], dict[str, Any]],
    prompt_info: dict[str, Any],
    run_meta: dict[str, Any],
    threshold: float,
) -> dict[str, Path]:
    """Lưu riêng 3 file fullresult_<method>.json cho no_rag, standard_rag, astute_rag."""
    per_dir = out_dir / "per_method"
    per_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}

    for mode in MODES:
        old_subset = [old_by_key[(r["dataset"], r["question_id"])] for r in new_records]
        old_stats = compute_mode_stats(old_subset, mode, threshold)
        new_stats = compute_mode_stats(new_records, mode, threshold)

        items: list[dict[str, Any]] = []
        for r in new_records:
            old_r = old_by_key[(r["dataset"], r["question_id"])]
            old_p = (old_r.get("predictions") or {}).get(mode) or {}
            new_p = (r.get("predictions") or {}).get(mode) or {}
            old_m = old_p.get("metrics") or {}
            new_m = new_p.get("metrics") or {}

            old_ok = safe_float(old_m.get("correctness"), 0.0) >= threshold
            new_ok = safe_float(new_m.get("correctness"), 0.0) >= threshold

            item: dict[str, Any] = {
                "dataset": r["dataset"],
                "question_id": r["question_id"],
                "question_type": r.get("question_type", ""),
                "question": r["question"],
                "ground_truth": r["ground_truth"],
                "retrieval": r["retrieval"] if mode != "no_rag" else {
                    "retriever_name": r["retrieval"]["retriever_name"],
                    "hit": r["retrieval"]["hit"],
                    "precision": r["retrieval"]["precision"],
                    "has_gold_chunk": r["retrieval"]["has_gold_chunk"],
                },
                "new_prediction": new_p,
                "old_prediction": {
                    "answer": old_p.get("answer", ""),
                    "metrics": old_m,
                    "judge_reasons": old_p.get("judge_reasons", ""),
                    "is_idk": is_idk_answer(old_p.get("answer", "")),
                },
                "comparison": {
                    "old_correct_ge_0.8": old_ok,
                    "new_correct_ge_0.8": new_ok,
                    "transition_corr_0.8": classify_transition(old_ok, new_ok),
                    "delta_em": safe_float(new_m.get("em")) - safe_float(old_m.get("em")),
                    "delta_correctness": safe_float(new_m.get("correctness")) - safe_float(old_m.get("correctness")),
                    "delta_faithfulness": (
                        safe_float(new_m.get("faithfulness")) - safe_float(old_m.get("faithfulness"))
                        if (new_m.get("faithfulness") is not None and old_m.get("faithfulness") is not None)
                        else None
                    ),
                    "old_is_idk": is_idk_answer(old_p.get("answer", "")),
                    "new_is_idk": is_idk_answer(new_p.get("answer", "")),
                },
            }
            items.append(item)

        payload = {
            "metadata": {
                **run_meta,
                "method": mode,
                "method_label": MODE_LABELS[mode],
                "prompt_details": prompt_info[mode],
                "summary_old": old_stats,
                "summary_new": new_stats,
                "delta": {
                    "em": new_stats["em"] - old_stats["em"],
                    "correctness": new_stats["correctness"] - old_stats["correctness"],
                    "corr_pass": new_stats["corr_pass"] - old_stats["corr_pass"],
                    "corr_pass_rate": new_stats["corr_pass_rate"] - old_stats["corr_pass_rate"],
                    "faithfulness": (
                        new_stats["faithfulness"] - old_stats["faithfulness"]
                        if (new_stats["faithfulness"] is not None and old_stats["faithfulness"] is not None)
                        else None
                    ),
                    "idk_count": new_stats["idk_count"] - old_stats["idk_count"],
                    "idk_rate": new_stats["idk_rate"] - old_stats["idk_rate"],
                },
            },
            "results": items,
        }
        p = per_dir / f"fullresult_{mode}.json"
        p.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        paths[mode] = p

    return paths


def export_comparison_excel(
    out_path: Path,
    new_records: list[dict[str, Any]],
    old_by_key: dict[tuple[str, str], dict[str, Any]],
    datasets: list[str],
    prompt_info: dict[str, Any],
    threshold: float,
) -> Path:
    """Xuất workbook Excel so sánh Old vs New (5 sheets, AutoFilter, định dạng chuẩn)."""
    wb = Workbook()
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    sub_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    fixed_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    broken_fill = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
    header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=10, bold=True)
    body_font = Font(name="Calibri", size=10)
    thin = Side(style="thin", color="BFBFBF")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    old_subset = [old_by_key[(r["dataset"], r["question_id"])] for r in new_records]

    def _style_header(ws, row_idx: int, headers: list[str]) -> None:
        for col, h in enumerate(headers, start=1):
            cell = ws.cell(row=row_idx, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border
        ws.row_dimensions[row_idx].height = 24

    def _autofit(ws, max_w: int = 55) -> None:
        for col in range(1, ws.max_column + 1):
            max_len = 0
            for row in range(1, min(ws.max_row + 1, 200)):
                v = ws.cell(row=row, column=col).value
                if v is not None:
                    first_line = str(v).splitlines()[0] if str(v).splitlines() else str(v)
                    max_len = max(max_len, len(first_line))
            ws.column_dimensions[get_column_letter(col)].width = min(max(max_len + 4, 12), max_w)

    # --- Sheet 1: Summary_Old_vs_New ---
    ws1 = wb.active
    ws1.title = "Summary_Old_vs_New"
    h1 = [
        "Method",
        "N",
        "Old EM",
        "New EM",
        "Delta EM",
        "Old Corr (Avg)",
        "New Corr (Avg)",
        "Delta Corr",
        "Old Corr>=0.8",
        "New Corr>=0.8",
        "Delta Corr>=0.8",
        "Old Faith",
        "New Faith",
        "Delta Faith",
        "Old IDK",
        "New IDK",
        "Delta IDK",
        "Fixed (+)",
        "Kept",
        "Broken (-)",
        "Still Wrong",
    ]
    _style_header(ws1, 1, h1)
    for r_idx, mode in enumerate(MODES, start=2):
        os_ = compute_mode_stats(old_subset, mode, threshold)
        ns_ = compute_mode_stats(new_records, mode, threshold)
        trans = {"Fixed": 0, "Kept_Correct": 0, "Broken": 0, "Still_Wrong": 0}
        for r in new_records:
            o = old_by_key[(r["dataset"], r["question_id"])]
            o_ok = safe_float(o["predictions"][mode]["metrics"]["correctness"]) >= threshold
            n_ok = safe_float(r["predictions"][mode]["metrics"]["correctness"]) >= threshold
            trans[classify_transition(o_ok, n_ok)] += 1
        vals = [
            MODE_LABELS[mode],
            ns_["n"],
            round(os_["em"], 4),
            round(ns_["em"], 4),
            round(ns_["em"] - os_["em"], 4),
            round(os_["correctness"], 4),
            round(ns_["correctness"], 4),
            round(ns_["correctness"] - os_["correctness"], 4),
            f"{os_['corr_pass']}/{os_['n']} ({fmt_pct(os_['corr_pass'], os_['n'])})",
            f"{ns_['corr_pass']}/{ns_['n']} ({fmt_pct(ns_['corr_pass'], ns_['n'])})",
            f"{ns_['corr_pass'] - os_['corr_pass']:+d}",
            round(os_["faithfulness"], 4) if os_["faithfulness"] is not None else "N/A",
            round(ns_["faithfulness"], 4) if ns_["faithfulness"] is not None else "N/A",
            round(ns_["faithfulness"] - os_["faithfulness"], 4)
            if (ns_["faithfulness"] is not None and os_["faithfulness"] is not None)
            else "N/A",
            f"{os_['idk_count']}/{os_['n']} ({fmt_pct(os_['idk_count'], os_['n'])})",
            f"{ns_['idk_count']}/{ns_['n']} ({fmt_pct(ns_['idk_count'], ns_['n'])})",
            f"{ns_['idk_count'] - os_['idk_count']:+d}",
            trans["Fixed"],
            trans["Kept_Correct"],
            trans["Broken"],
            trans["Still_Wrong"],
        ]
        for c_idx, v in enumerate(vals, start=1):
            cell = ws1.cell(row=r_idx, column=c_idx, value=v)
            cell.font = bold_font if c_idx == 1 else body_font
            cell.alignment = Alignment(horizontal="left" if c_idx == 1 else "center", vertical="center")
            cell.border = border
    _autofit(ws1)

    # --- Sheet 2: By_Dataset ---
    ws2 = wb.create_sheet("By_Dataset")
    h2 = [
        "Dataset",
        "N",
        "Method",
        "Old EM",
        "New EM",
        "Delta EM",
        "Old Corr",
        "New Corr",
        "Delta Corr",
        "Old Corr>=0.8",
        "New Corr>=0.8",
        "Old Faith",
        "New Faith",
        "Old IDK",
        "New IDK",
    ]
    _style_header(ws2, 1, h2)
    row_i = 2
    for ds in datasets:
        new_ds = [r for r in new_records if r["dataset"] == ds]
        old_ds = [old_by_key[(r["dataset"], r["question_id"])] for r in new_ds]
        for mode in MODES:
            os_ = compute_mode_stats(old_ds, mode, threshold)
            ns_ = compute_mode_stats(new_ds, mode, threshold)
            vals = [
                DATASET_LABELS.get(ds, ds),
                ns_["n"],
                MODE_LABELS[mode],
                round(os_["em"], 4),
                round(ns_["em"], 4),
                round(ns_["em"] - os_["em"], 4),
                round(os_["correctness"], 4),
                round(ns_["correctness"], 4),
                round(ns_["correctness"] - os_["correctness"], 4),
                f"{os_['corr_pass']}/{os_['n']}",
                f"{ns_['corr_pass']}/{ns_['n']}",
                round(os_["faithfulness"], 4) if os_["faithfulness"] is not None else "N/A",
                round(ns_["faithfulness"], 4) if ns_["faithfulness"] is not None else "N/A",
                f"{os_['idk_count']}/{os_['n']}",
                f"{ns_['idk_count']}/{ns_['n']}",
            ]
            for c_idx, v in enumerate(vals, start=1):
                cell = ws2.cell(row=row_i, column=c_idx, value=v)
                cell.font = bold_font if c_idx in (1, 3) else body_font
                cell.alignment = Alignment(horizontal="left" if c_idx in (1, 3) else "center", vertical="center")
                cell.border = border
            row_i += 1
    _autofit(ws2)

    # --- Sheet 3: Grounding_And_IDK_Audit ---
    ws3 = wb.create_sheet("Grounding_And_IDK_Audit")
    h3 = [
        "Scope",
        "Method",
        "IDK_Abstention",
        "Faithful_Ge_0.8",
        "Partial_0.5_0.8",
        "Memory_Leak_Right (Faith<0.5, Corr>=0.8)",
        "Hallucination_Wrong (Faith<0.5, Corr<0.8)",
        "Avg Answer Words",
        "Has <ANSWER> Tag",
        "Truncated (MAX_TOKENS)",
    ]
    _style_header(ws3, 1, h3)
    row_i = 2
    for label, recs in (("OLD (Baseline)", old_subset), ("NEW (Prompt V2 Rerun)", new_records)):
        for mode in MODES:
            st = compute_mode_stats(recs, mode, threshold)
            gb = st["grounding_buckets"]
            vals = [
                label,
                MODE_LABELS[mode],
                gb.get("IDK_Abstention", 0),
                gb.get("Faithful_Ge_0.8", 0) if mode != "no_rag" else "N/A",
                gb.get("Partial_0.5_0.8", 0) if mode != "no_rag" else "N/A",
                gb.get("Memory_Leak_Right_Faith_Lt_0.5", 0) if mode != "no_rag" else "N/A",
                gb.get("Hallucination_Wrong_Faith_Lt_0.5", 0) if mode != "no_rag" else "N/A",
                round(st["avg_answer_words"], 2),
                f"{st['answer_tag_count']}/{st['n']}",
                st["truncated_count"],
            ]
            for c_idx, v in enumerate(vals, start=1):
                cell = ws3.cell(row=row_i, column=c_idx, value=v)
                cell.font = bold_font if c_idx <= 2 else body_font
                cell.alignment = Alignment(horizontal="left" if c_idx <= 2 else "center", vertical="center")
                cell.border = border
            row_i += 1
    _autofit(ws3)

    # --- Sheet 4: Per_Question_Comparison_59q ---
    ws4 = wb.create_sheet("Per_Question_Comparison")
    h4 = [
        "Dataset",
        "Question ID",
        "Question",
        "Ground Truth",
        "Has Gold Chunk",
        "Ret Hit",
        "Ret Prec",
        "Old NoRAG Ans",
        "Old NoRAG Corr",
        "New NoRAG Ans",
        "New NoRAG Corr",
        "NoRAG Status",
        "Old StdRAG Ans",
        "Old StdRAG Corr",
        "Old StdRAG Faith",
        "New StdRAG Ans",
        "New StdRAG Corr",
        "New StdRAG Faith",
        "StdRAG Status",
        "Old Astute Ans",
        "Old Astute Corr",
        "Old Astute Faith",
        "New Astute Ans",
        "New Astute Corr",
        "New Astute Faith",
        "Astute Status",
    ]
    _style_header(ws4, 1, h4)
    for idx, r in enumerate(new_records, start=2):
        o = old_by_key[(r["dataset"], r["question_id"])]
        onr, osr, oas = o["predictions"]["no_rag"], o["predictions"]["standard_rag"], o["predictions"]["astute_rag"]
        nnr, nsr, nas = r["predictions"]["no_rag"], r["predictions"]["standard_rag"], r["predictions"]["astute_rag"]

        st_no = classify_transition(
            safe_float(onr["metrics"]["correctness"]) >= threshold,
            safe_float(nnr["metrics"]["correctness"]) >= threshold,
        )
        st_std = classify_transition(
            safe_float(osr["metrics"]["correctness"]) >= threshold,
            safe_float(nsr["metrics"]["correctness"]) >= threshold,
        )
        st_ast = classify_transition(
            safe_float(oas["metrics"]["correctness"]) >= threshold,
            safe_float(nas["metrics"]["correctness"]) >= threshold,
        )
        vals = [
            DATASET_LABELS.get(r["dataset"], r["dataset"]),
            r["question_id"],
            sanitize_excel(r["question"]),
            sanitize_excel(r["ground_truth"]["value"]),
            bool(r["retrieval"].get("has_gold_chunk", False)),
            bool(r["retrieval"].get("hit", False)),
            round(safe_float(r["retrieval"].get("precision")), 2),
            sanitize_excel(onr.get("answer", ""), 1000),
            round(safe_float(onr["metrics"].get("correctness")), 2),
            sanitize_excel(nnr.get("answer", ""), 1000),
            round(safe_float(nnr["metrics"].get("correctness")), 2),
            st_no,
            sanitize_excel(osr.get("answer", ""), 1000),
            round(safe_float(osr["metrics"].get("correctness")), 2),
            round(safe_float(osr["metrics"].get("faithfulness")), 2),
            sanitize_excel(nsr.get("answer", ""), 1000),
            round(safe_float(nsr["metrics"].get("correctness")), 2),
            round(safe_float(nsr["metrics"].get("faithfulness")), 2),
            st_std,
            sanitize_excel(oas.get("answer", ""), 1000),
            round(safe_float(oas["metrics"].get("correctness")), 2),
            round(safe_float(oas["metrics"].get("faithfulness")), 2),
            sanitize_excel(nas.get("answer", ""), 1000),
            round(safe_float(nas["metrics"].get("correctness")), 2),
            round(safe_float(nas["metrics"].get("faithfulness")), 2),
            st_ast,
        ]
        for c_idx, v in enumerate(vals, start=1):
            cell = ws4.cell(row=idx, column=c_idx, value=v)
            cell.font = body_font
            cell.border = border
            cell.alignment = Alignment(
                horizontal="center" if isinstance(v, (int, float, bool)) or c_idx in (1, 12, 19, 26) else "left",
                vertical="top",
                wrap_text=True,
            )
            if c_idx in (12, 19, 26):
                if v == "Fixed":
                    cell.fill = fixed_fill
                elif v == "Broken":
                    cell.fill = broken_fill
                elif v == "Kept_Correct":
                    cell.fill = sub_fill
    ws4.freeze_panes = "C2"
    ws4.auto_filter.ref = f"A1:{get_column_letter(len(h4))}{len(new_records) + 1}"
    _autofit(ws4, max_w=42)

    # --- Sheet 5: Prompt_Changes ---
    ws5 = wb.create_sheet("Prompt_Changes")
    _style_header(ws5, 1, ["Method", "Role", "SHA-256", "Prompt Template"])
    row_i = 2
    for mode in MODES:
        info = prompt_info[mode]
        for role_key, text_val in info["versions"]:
            for c_idx, v in enumerate([MODE_LABELS[mode], role_key, sha256_text(text_val), sanitize_excel(text_val)], start=1):
                cell = ws5.cell(row=row_i, column=c_idx, value=v)
                cell.font = bold_font if c_idx <= 2 else body_font
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
                cell.border = border
            row_i += 1
    ws5.column_dimensions["A"].width = 16
    ws5.column_dimensions["B"].width = 28
    ws5.column_dimensions["C"].width = 18
    ws5.column_dimensions["D"].width = 110

    wb.save(out_path)
    return out_path


def build_comparison_markdown(
    *,
    out_dir: Path,
    new_records: list[dict[str, Any]],
    old_by_key: dict[tuple[str, str], dict[str, Any]],
    all_old_400: list[dict[str, Any]],
    datasets: list[str],
    selection_summary: dict[str, Any],
    qwen_ref_summary: dict[str, Any] | None,
    prompt_info: dict[str, Any],
    batch_state: dict[str, Any],
    errors_list: list[str],
    threshold: float,
) -> str:
    n = len(new_records)
    old_subset = [old_by_key[(r["dataset"], r["question_id"])] for r in new_records]

    old_stats = {m: compute_mode_stats(old_subset, m, threshold) for m in MODES}
    new_stats = {m: compute_mode_stats(new_records, m, threshold) for m in MODES}

    transitions: dict[str, dict[str, int]] = {}
    fixed_examples: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {m: [] for m in MODES}
    broken_examples: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {m: [] for m in MODES}
    halluc_examples: list[tuple[dict[str, Any], dict[str, Any]]] = []

    for mode in MODES:
        t_cnt = {"Fixed": 0, "Kept_Correct": 0, "Broken": 0, "Still_Wrong": 0}
        for r in new_records:
            o = old_by_key[(r["dataset"], r["question_id"])]
            o_ok = safe_float(o["predictions"][mode]["metrics"]["correctness"]) >= threshold
            n_ok = safe_float(r["predictions"][mode]["metrics"]["correctness"]) >= threshold
            st = classify_transition(o_ok, n_ok)
            t_cnt[st] += 1
            if st == "Fixed":
                fixed_examples[mode].append((o, r))
            elif st == "Broken":
                broken_examples[mode].append((o, r))
            if mode == "standard_rag":
                nsr = r["predictions"]["standard_rag"]
                b = classify_grounding_bucket(
                    nsr.get("answer", ""),
                    safe_opt_float(nsr["metrics"].get("faithfulness")),
                    safe_float(nsr["metrics"].get("correctness")),
                    threshold,
                )
                if b == "Hallucination_Wrong_Faith_Lt_0.5":
                    halluc_examples.append((o, r))
        transitions[mode] = t_cnt

    # Conflict shift on 59q
    conflict_new: dict[str, dict[str, int]] = {
        g: {"count": 0, "astute_ok": 0}
        for g in ("Both_Correct", "Only_RAG_Correct", "Only_NoRAG_Correct", "Both_Incorrect")
    }
    for r in new_records:
        no_ok = safe_float(r["predictions"]["no_rag"]["metrics"]["correctness"]) >= threshold
        std_ok = safe_float(r["predictions"]["standard_rag"]["metrics"]["correctness"]) >= threshold
        ast_ok = safe_float(r["predictions"]["astute_rag"]["metrics"]["correctness"]) >= threshold
        g = classify_conflict(no_ok, std_ok)
        conflict_new[g]["count"] += 1
        if ast_ok:
            conflict_new[g]["astute_ok"] += 1

    # Projected impact on full 400q (keeping the other 341 unchanged)
    selected_keys = {(r["dataset"], r["question_id"]) for r in new_records}
    untouched_341 = [r for r in all_old_400 if (r["dataset"], r["question_id"]) not in selected_keys]
    proj_400_old = {m: compute_mode_stats(all_old_400, m, threshold) for m in MODES}
    proj_400_new = {m: compute_mode_stats(untouched_341 + new_records, m, threshold) for m in MODES}

    # ASTUTE compliance check
    ast_steps_ok = 0
    ast_pgen_idk = 0
    for r in new_records:
        ap = r["predictions"]["astute_rag"]
        raw = str(ap.get("raw_output") or "")
        m1, m2, m3 = _STEP1_RE.search(raw), _STEP2_RE.search(raw), _STEP3_RE.search(raw)
        if m1 and m2 and m3 and m1.start() < m2.start() < m3.start():
            ast_steps_ok += 1
        if ap.get("p_gen_filtered_idk"):
            ast_pgen_idk += 1

    waves = batch_state.get("waves") or {}
    lines: list[str] = []
    lines.append(
        f"# Báo cáo So sánh Thí nghiệm đề xuất bởi Nam — Chạy lại tập `Both_Incorrect` ({n} câu, `gemini-3.1-flash-lite`)"
    )
    lines.append("")
    lines.append(
        f"> **Thời điểm hoàn tất:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`  \n"
        f"> **Nguồn benchmark cũ (giữ nguyên 100%, không ghi đè):** `{selection_summary['baseline_path']}` (`SHA-256: {selection_summary['baseline_sha256'][:16]}...`)  \n"
        f"> **Tiêu chí lọc tập câu chạy lại:** `{selection_summary['selection_criterion']}` → **`{n} / {selection_summary['baseline_total_questions']}` câu** (`NQ`: {selection_summary['by_dataset'].get('nq', 0)} · `TriviaQA`: {selection_summary['by_dataset'].get('triviaqa', 0)} · `BioASQ-Short`: {selection_summary['by_dataset'].get('bioasq_short', 0)} · `PopQA`: {selection_summary['by_dataset'].get('popqa', 0)})  \n"
        f"> **Mô hình Generation:** `{DEFAULT_MODEL}` (`vertex_gcs`, `location={DEFAULT_LOCATION}`, `temperature={DEFAULT_TEMPERATURE}`, `astute_t={DEFAULT_ASTUTE_T}`)  \n"
        f"> **LLM Judge:** `{DEFAULT_JUDGE_MODEL}` (`vertex_gcs`, giữ nguyên 100% `LLM_JUDGE_PROMPT`)  \n"
        f"> **Retrieval:** Tái sử dụng **100% top-5 chunks `Dense` (title-aware)** từ kết quả cũ (`0` retrieval drift)."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. Tổng hợp kết quả so sánh trên tập `Both_Incorrect` (Cũ vs Mới, `N = 59`)")
    lines.append("")
    lines.append(
        "| Phương pháp | Old EM | New EM | Δ EM | Old Corr (Avg) | New Corr (Avg) | Δ Corr | Old Corr ≥ 0.8 | New Corr ≥ 0.8 | Δ Câu đúng | Old Faith | New Faith | Old IDK | New IDK |"
    )
    lines.append(
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"
    )
    for mode in MODES:
        os_, ns_ = old_stats[mode], new_stats[mode]
        lines.append(
            f"| **{MODE_LABELS[mode]}** "
            f"| `{fmt_num(os_['em'])}` | `{fmt_num(ns_['em'])}` | `{fmt_delta(ns_['em'], os_['em'])}` "
            f"| `{fmt_num(os_['correctness'])}` | `{fmt_num(ns_['correctness'])}` | **`{fmt_delta(ns_['correctness'], os_['correctness'])}`** "
            f"| `{os_['corr_pass']}/{n}` (`{fmt_pct(os_['corr_pass'], n)}`) "
            f"| **`{ns_['corr_pass']}/{n}` (`{fmt_pct(ns_['corr_pass'], n)}`)** "
            f"| **`{ns_['corr_pass'] - os_['corr_pass']:+d}`** "
            f"| `{fmt_num(os_['faithfulness'])}` | `{fmt_num(ns_['faithfulness'])}` "
            f"| `{os_['idk_count']}/{n}` (`{fmt_pct(os_['idk_count'], n)}`) "
            f"| `{ns_['idk_count']}/{n}` (`{fmt_pct(ns_['idk_count'], n)}`) |"
        )

    lines.append("")
    lines.append("### Chuyển đổi trạng thái từng câu (Old → New theo `Correctness ≥ 0.8`)")
    lines.append("")
    lines.append("| Phương pháp | Sửa đúng mới (`Fixed +`) | Giữ đúng (`Kept`) | Làm hỏng (`Broken −`) | Vẫn sai (`Still Wrong`) | Lãi ròng (`Net`) |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for mode in MODES:
        t = transitions[mode]
        net = t["Fixed"] - t["Broken"]
        lines.append(
            f"| **{MODE_LABELS[mode]}** | `+{t['Fixed']}` | `{t['Kept_Correct']}` | `-{t['Broken']}` | `{t['Still_Wrong']}` | **`{net:+d}`** |"
        )

    lines.append("")
    lines.append("### Tác động ước lượng lên toàn bộ 400 câu (nếu ghép 59 câu mới vào 341 câu cũ giữ nguyên)")
    lines.append("")
    lines.append("> *Lưu ý minh bạch:* Đây là **ước lượng cục bộ** (chỉ thay thế 59 câu `Both_Incorrect`, giữ nguyên 341 câu còn lại chưa chạy lại bằng prompt mới nên không phản ánh rủi ro thay đổi trên 341 câu cũ).")
    lines.append("")
    lines.append("| Phương pháp | 400q Old EM | 400q Proj. EM | 400q Old Corr | 400q Proj. Corr | 400q Old Corr ≥ 0.8 | 400q Proj. Corr ≥ 0.8 |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for mode in MODES:
        po, pn = proj_400_old[mode], proj_400_new[mode]
        lines.append(
            f"| **{MODE_LABELS[mode]}** | `{fmt_num(po['em'])}` | `{fmt_num(pn['em'])}` "
            f"| `{fmt_num(po['correctness'])}` | `{fmt_num(pn['correctness'])}` "
            f"| `{po['corr_pass']}/400` (`{fmt_pct(po['corr_pass'], 400)}`) "
            f"| `{pn['corr_pass']}/400` (`{fmt_pct(pn['corr_pass'], 400)}`) |"
        )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. Chi tiết theo từng Dataset & theo điều kiện `has_gold_chunk`")
    lines.append("")
    lines.append("| Dataset | N | Phương pháp | Old EM → New EM | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |")
    lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |")
    for ds in datasets:
        n_sub = [r for r in new_records if r["dataset"] == ds]
        o_sub = [old_by_key[(r["dataset"], r["question_id"])] for r in n_sub]
        for idx_m, mode in enumerate(MODES):
            os_, ns_ = compute_mode_stats(o_sub, mode, threshold), compute_mode_stats(n_sub, mode, threshold)
            ds_col = f"**{DATASET_LABELS.get(ds, ds)}**" if idx_m == 0 else ""
            n_col = str(len(n_sub)) if idx_m == 0 else ""
            lines.append(
                f"| {ds_col} | {n_col} | {MODE_LABELS[mode]} "
                f"| `{fmt_num(os_['em'])}` → `{fmt_num(ns_['em'])}` "
                f"| `{fmt_num(os_['correctness'])}` → `{fmt_num(ns_['correctness'])}` "
                f"| `{os_['corr_pass']}/{len(n_sub)}` → **`{ns_['corr_pass']}/{len(n_sub)}`** "
                f"| `{fmt_num(os_['faithfulness'])}` → `{fmt_num(ns_['faithfulness'])}` "
                f"| `{os_['idk_count']}` → `{ns_['idk_count']}` |"
            )

    lines.append("")
    lines.append("### Phân tầng theo `has_gold_chunk` (Có vs Không có chunk chứa đáp án trong Top-5)")
    lines.append("")
    lines.append("| Nhóm `has_gold_chunk` | N | Phương pháp | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |")
    lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: |")
    for gold_flag, lbl in ((True, "CÓ Gold Chunk (`True`)"), (False, "KHÔNG Gold Chunk (`False`)")):
        n_sub = [r for r in new_records if bool(r["retrieval"].get("has_gold_chunk")) is gold_flag]
        o_sub = [old_by_key[(r["dataset"], r["question_id"])] for r in n_sub]
        for idx_m, mode in enumerate(MODES):
            os_, ns_ = compute_mode_stats(o_sub, mode, threshold), compute_mode_stats(n_sub, mode, threshold)
            g_col = f"**{lbl}**" if idx_m == 0 else ""
            n_col = str(len(n_sub)) if idx_m == 0 else ""
            lines.append(
                f"| {g_col} | {n_col} | {MODE_LABELS[mode]} "
                f"| `{fmt_num(os_['correctness'])}` → `{fmt_num(ns_['correctness'])}` "
                f"| `{os_['corr_pass']}/{len(n_sub)}` → **`{ns_['corr_pass']}/{len(n_sub)}`** "
                f"| `{fmt_num(os_['faithfulness'])}` → `{fmt_num(ns_['faithfulness'])}` "
                f"| `{os_['idk_count']}` → `{ns_['idk_count']}` |"
            )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 3. Kiểm toán Grounding, Tỷ lệ IDK & Rủi ro Bịa đặt (Hallucination Audit)")
    lines.append("")
    lines.append("| Phiên bản | Phương pháp | IDK / Từ chối | Trung thực (`Faith ≥ 0.8`) | Một phần (`0.5–0.8`) | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) | TB từ `<ANSWER>` | Có thẻ `<ANSWER>` | Cắt cụt |")
    lines.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for lbl, st_map in (("Cũ (Baseline)", old_stats), ("Mới (Prompt V2)", new_stats)):
        for mode in MODES:
            st = st_map[mode]
            gb = st["grounding_buckets"]
            is_no = mode == "no_rag"
            lines.append(
                f"| {lbl} | **{MODE_LABELS[mode]}** "
                f"| `{gb.get('IDK_Abstention', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Faithful_Ge_0.8', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Partial_0.5_0.8', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Memory_Leak_Right_Faith_Lt_0.5', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Hallucination_Wrong_Faith_Lt_0.5', 0)}` "
                f"| `{st['avg_answer_words']:.1f}` "
                f"| `{st['answer_tag_count']}/{n}` "
                f"| `{st['truncated_count']}` |"
            )

    lines.append("")
    lines.append(
        f"- **Tuân thủ `ASTUTE RAG` (lượt mới):** `P_GEN` lọc IDK = `{ast_pgen_idk}/{n}` (`{fmt_pct(ast_pgen_idk, n)}`) | "
        f"`P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3` = **`{ast_steps_ok}/{n}` (`{fmt_pct(ast_steps_ok, n)}`)**."
    )
    lines.append("")
    lines.append("### Dịch chuyển Ma trận Xung đột trên 59 câu (từ `100% Both_Incorrect` cũ sang kết quả mới)")
    lines.append("")
    lines.append("| Nhóm xung đột MỚI (`No RAG V2` vs `Standard RAG V2`, `Corr ≥ 0.8`) | Số câu | Tỷ trọng | ASTUTE (Mới) Đúng |")
    lines.append("| :--- | :---: | :---: | :---: |")
    for g in ("Both_Correct", "Only_RAG_Correct", "Only_NoRAG_Correct", "Both_Incorrect"):
        c = conflict_new[g]["count"]
        a = conflict_new[g]["astute_ok"]
        lines.append(f"| `{g}` | `{c}` | `{fmt_pct(c, n)}` | `{a}` (`{fmt_pct(a, c)}`) |")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 4. Chi tiết Thay đổi Prompt (Cũ vs Mới)")
    lines.append("")
    lines.append("> **Bảo toàn mã nguồn lõi:** `generation/generation_client.py` được **giữ nguyên 100%** để không làm hỏng baseline và bộ kiểm thử hiện có; prompt mới được khai báo riêng trong `run_nam_both_incorrect_experiment.py` và lưu nguyên văn kèm SHA-256 trong `01_run_config_and_prompts.json`.")
    lines.append("")
    lines.append("### 4.1 `No RAG` Prompt")
    lines.append("- **Mục tiêu sửa:** Bổ sung chỉ thị suy nghĩ từng bước có kiểm chứng từ tri thức nội tại, cân nhắc thực thể/nghĩa phù hợp nhất nếu câu hỏi ngắn/mơ hồ, hạn chế mặc định `'I don't know'`, nhưng tuyệt đối không bịa đặt hoặc đoán bừa, và chỉ đặt đáp án ngắn gọn cuối cùng trong thẻ `<ANSWER>...</ANSWER>`.")
    lines.append(f"- **Cũ (`SHA-256: {sha256_text(NO_RAG_PROMPT)[:12]}`):**")
    lines.append("```text")
    lines.append(NO_RAG_PROMPT)
    lines.append("```")
    lines.append(f"- **Mới (`SHA-256: {sha256_text(NO_RAG_PROMPT_V2)[:12]}`):**")
    lines.append("```text")
    lines.append(NO_RAG_PROMPT_V2)
    lines.append("```")
    lines.append("")
    lines.append("### 4.2 `Standard RAG` Prompt")
    lines.append("- **Mục tiêu sửa:** Giảm hiện tượng từ chối quá mức (*over-abstention* `'I don't know'` vốn chiếm `38/59 = 64.4%` ở lượt cũ) bằng cách yêu cầu đọc kỹ toàn bộ các đoạn ngữ cảnh và tổng hợp bằng chứng trực tiếp hoặc hàm ý rõ ràng (kể cả suy luận Yes/No có căn cứ), nhưng giữ nguyên ràng buộc chỉ dùng ngữ cảnh truy xuất, không dùng tri thức ngoài và không bịa đặt; chỉ trả `'I don't know'` khi ngữ cảnh thực sự không liên quan hoặc không có căn cứ nào.")
    lines.append(f"- **Cũ đợt 19/12 (`nq/triviaqa/popqa`, `SHA-256: {sha256_text(OLD_NAIVE_RAG_PROMPT_19_12)[:12]}`):**")
    lines.append("```text")
    lines.append(OLD_NAIVE_RAG_PROMPT_19_12)
    lines.append("```")
    lines.append(f"- **Cũ đợt 20/12 (`bioasq_short`, `generation_client.py`, `SHA-256: {sha256_text(NAIVE_RAG_PROMPT)[:12]}`):**")
    lines.append("```text")
    lines.append(NAIVE_RAG_PROMPT)
    lines.append("```")
    lines.append(f"- **Mới (`SHA-256: {sha256_text(STANDARD_RAG_PROMPT_V2)[:12]}`):**")
    lines.append("```text")
    lines.append(STANDARD_RAG_PROMPT_V2)
    lines.append("```")
    lines.append("")
    lines.append("### 4.3 `ASTUTE RAG` Prompt (`ASTUTE_P_GEN` & `ASTUTE_P_ANS`)")
    lines.append(
        f"- **Giữ nguyên nguyên văn từ `generation/generation_client.py`** (`ASTUTE_P_GEN` SHA-256 `{sha256_text(ASTUTE_P_GEN)[:12]}`, "
        f"`ASTUTE_P_ANS` SHA-256 `{sha256_text(ASTUTE_P_ANS)[:12]}`, `t=1`, `temp=0.0`, `maxOutputTokens=2048` cho `P_ANS`). "
        f"Lưu ý nhỏ: 300 câu đợt 19/12 (`nq/triviaqa/popqa`) từng chạy bản `ASTUTE_P_ANS` chưa có dòng nhắc tường minh Step 1-2-3/IDK và dùng `maxOutputTokens=1024`; đợt chạy lại này thống nhất dùng bản chuẩn hiện hành trong `generation/generation_client.py` cho cả 59 câu."
    )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 5. Các ca thay đổi tiêu biểu (Case Studies)")
    lines.append("")
    for mode in MODES:
        fx = fixed_examples[mode]
        br = broken_examples[mode]
        lines.append(f"### 5.{MODES.index(mode) + 1} `{MODE_LABELS[mode]}` — Sửa đúng mới (`+{len(fx)}`) / Làm hỏng (`-{len(br)}`)")
        if fx:
            lines.append("**Các câu sửa đúng mới (`Old Corr < 0.8` → `New Corr ≥ 0.8`):**")
            for o, r in fx[:10]:
                op, np_ = o["predictions"][mode], r["predictions"][mode]
                lines.append(
                    f"- **`{r['dataset']}:{r['question_id']}`** (`gold={r['retrieval'].get('has_gold_chunk')}`) — *{r['question']}* | **GT:** `{r['ground_truth']['value']}`  \n"
                    f"  - Cũ: `{op['answer'][:160]}` (`Corr={op['metrics']['correctness']}`, `Faith={op['metrics']['faithfulness']}`)  \n"
                    f"  - Mới: `{np_['answer'][:180]}` (`Corr={np_['metrics']['correctness']}`, `Faith={np_['metrics']['faithfulness']}`)"
                )
            if len(fx) > 10:
                lines.append(f"- *(Còn `{len(fx) - 10}` câu khác, xem đầy đủ trong `comparison_old_vs_new.xlsx` và `per_method/fullresult_{mode}.json`.)*")
        else:
            lines.append("- Không có câu nào chuyển từ sai sang đúng (`Corr ≥ 0.8`).")
        if br:
            lines.append("**Các câu bị làm hỏng (`Old Corr ≥ 0.8` → `New Corr < 0.8`):**")
            for o, r in br[:10]:
                op, np_ = o["predictions"][mode], r["predictions"][mode]
                lines.append(
                    f"- **`{r['dataset']}:{r['question_id']}`** — *{r['question']}* | **GT:** `{r['ground_truth']['value']}`  \n"
                    f"  - Cũ: `{op['answer'][:160]}` (`Corr={op['metrics']['correctness']}`, `Faith={op['metrics']['faithfulness']}`)  \n"
                    f"  - Mới: `{np_['answer'][:180]}` (`Corr={np_['metrics']['correctness']}`, `Faith={np_['metrics']['faithfulness']}`)"
                )
        lines.append("")

    if halluc_examples:
        lines.append("### 5.4 Các ca `Standard RAG` mới có dấu hiệu suy diễn/ảo giác sai (`Faith < 0.5, Corr < 0.8`)")
        for o, r in halluc_examples[:10]:
            op, np_ = o["predictions"]["standard_rag"], r["predictions"]["standard_rag"]
            lines.append(
                f"- **`{r['dataset']}:{r['question_id']}`** — *{r['question']}* | **GT:** `{r['ground_truth']['value']}`  \n"
                f"  - Cũ: `{op['answer'][:140]}` (`Corr={op['metrics']['correctness']}`, `Faith={op['metrics']['faithfulness']}`)  \n"
                f"  - Mới: `{np_['answer'][:160]}` (`Corr={np_['metrics']['correctness']}`, `Faith={np_['metrics']['faithfulness']}`)"
            )
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 6. Truy vết Vertex AI Batch Jobs, Lỗi & Điểm chưa chắc chắn")
    lines.append("")
    lines.append("### 6.1 Vertex AI Batch Jobs đã thực thi")
    lines.append("| Wave | Model | Requests | OK | Job Name |")
    lines.append("| :--- | :--- | :---: | :---: | :--- |")
    for w_name in ("wave1_gen", "wave2_astute_ans", "wave3_judge"):
        ws = waves.get(w_name) or {}
        lines.append(
            f"| `{w_name}` | `{ws.get('model', '')}` | `{ws.get('num_requests', 0)}` | `{ws.get('ok_count', 0)}` | `{ws.get('job_name', '')}` |"
        )
    lines.append("")
    lines.append("### 6.2 Lỗi thực thi & Hạ tầng thiếu")
    if errors_list:
        for e in errors_list:
            lines.append(f"- {e}")
    else:
        lines.append("- **Gemini (`gemini-3.1-flash-lite` + Judge `gemini-3.8-flash`):** `0` lỗi API/parse trong toàn bộ 3 Batch Jobs (`177 + 59 + 177 = 413` requests).")
    if qwen_ref_summary is not None:
        lines.append(
            f"- **Nhánh Qwen (`qwen3:14b`) chưa thể chạy lại do server offline:** Endpoint cấu hình sẵn trong `.env` "
            f"(`QWEN_BASE_URL=https://unpleased-drift-poking.ngrok-free.dev/v1`) trả về **`HTTP 404 Not Found`** (ngrok tunnel đang tắt). "
            f"Theo ràng buộc không tự cài phần mềm/hạ tầng mới, đã dừng nhánh Qwen và trích xuất sẵn danh sách **`{qwen_ref_summary['selected_count']}` câu `Both_Incorrect` (`Correctness < 0.8`)** "
            f"(và ghi nhận `{qwen_ref_summary['alternative_em_criterion_count']}` câu theo `EM == 0`) của Qwen tại `qwen_both_incorrect_questions_96q_reference.json` để chạy ngay khi server Qwen bật lại."
        )
    lines.append("")
    lines.append("### 6.3 Điểm chưa chắc chắn & Giả định phương pháp cần lưu ý")
    lines.append(
        f"1. **Định nghĩa \"đều sai\" (`Correctness < 0.8` vs `EM == 0`):** Đã chọn tiêu chí chính của dự án là **`Correctness < 0.8`** → **`{n}` câu** "
        f"(thay vì `EM == 0` → `{selection_summary['alternative_em_criterion_count']}` câu), vì `{selection_summary['only_in_em_criterion_count']}` câu chênh lệch giữa `EM == 0` và `Correctness < 0.8` là *false negative* của EM (ví dụ `'Shinzo Abe'` vs `'Prime Minister Shinzo Abe'`, `'HER2'` vs `'HER-2'`, vốn đã đúng ngữ nghĩa `Corr ≥ 0.8`). Ngược lại, có `{selection_summary['only_in_corr_criterion_count']}` câu (`{', '.join(selection_summary['only_in_corr_criterion_ids'])}`) có `EM == 1.0` nhờ khớp chuỗi con nhưng `Correctness < 0.8` nên vẫn được đưa vào tập chạy lại."
    )
    lines.append(
        "2. **Nguồn benchmark nền chọn để lọc:** Chọn bản ghép 400 câu chính thức mới nhất trên nhánh `main` (`outputs_benchmark/2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged/fullresult.json`), thay vì thư mục thí nghiệm Oracle Gold 326 câu của Huân (`2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q`) hay lượt cũ `19 12 2026` (còn dùng `bioasq` cũ)."
    )
    lines.append(
        "3. **Khác biệt nhỏ về cấu hình giữa lượt cũ và lượt mới:** Trong lượt Gemini cũ, `no_rag` và `standard_rag` để `temperature` mặc định của Vertex AI, còn lượt mới cố định `temperature = 0.0` cho cả 3 chế độ để đảm bảo khả năng tái lập và công bằng giữa `No RAG`, `Standard RAG` và `ASTUTE RAG`. Ngoài ra, 55 câu thuộc `nq/triviaqa/popqa` ở lượt 19/12 từng dùng `ASTUTE_P_ANS` phiên bản 19/12 (`maxOutputTokens=1024`), còn lượt chạy lại này dùng đồng nhất bản `ASTUTE_P_ANS` chuẩn hiện hành trong `generation/generation_client.py` (`maxOutputTokens=2048`)."
    )
    lines.append(
        "4. **Phạm vi suy rộng (Selection Bias):** Vì chỉ chạy lại đúng 59 câu mà cả `No RAG` và `Standard RAG` đều sai trước đó, kết quả chưa đo được liệu prompt mới có làm tăng ảo giác hay làm hỏng câu nào trong 341 câu còn lại (nơi Standard RAG/No RAG cũ đã đúng hoặc trả IDK hợp lý) hay không. Nếu muốn kết luận trên toàn bộ 400 câu, cần chạy bổ sung kiểm chứng trên phần còn lại."
    )
    lines.append(
        "5. **Độ dao động nội tại của LLM Judge (`gemini-3.8-flash`) & Temporal Drift:** Các câu có câu hỏi mơ hồ (đặc biệt trên `PopQA` như *Emma*, *Manhattan*, *Brave*, *The Rescue*) hoặc mốc thời gian hậu-2018 (Wikipedia 2018) có thể vẫn bị chấm thấp dù mô hình nêu thông tin hợp lệ theo ngữ cảnh mở."
    )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 7. Danh mục tệp đầu ra")
    lines.append("")
    lines.append(f"- `selected_questions_both_incorrect_{n}q.json` & `.csv`: Danh sách chi tiết {n} câu chạy lại (kèm kết quả cũ).")
    lines.append("- `qwen_both_incorrect_questions_96q_reference.json`: Danh sách tham chiếu 96 câu `Both_Incorrect` của Qwen3-14B (chờ server Qwen online).")
    lines.append("- `01_run_config_and_prompts.json`: Cấu hình đầy đủ, nguyên văn prompt cũ/mới + SHA-256, Batch Job IDs, kiểm toán token.")
    lines.append("- `fullresult.json`: Full result gộp 3 phương pháp (tương thích 100% `eval/analyze_results.py`).")
    lines.append("- `per_method/fullresult_no_rag.json`: Full result riêng cho **No RAG** (prompt mới + đối chiếu cũ).")
    lines.append("- `per_method/fullresult_standard_rag.json`: Full result riêng cho **Standard RAG** (prompt mới + đối chiếu cũ).")
    lines.append("- `per_method/fullresult_astute_rag.json`: Full result riêng cho **ASTUTE RAG** (chạy lại cùng đợt + đối chiếu cũ).")
    lines.append("- `COMPARISON_REPORT_OLD_VS_NEW.md`: Báo cáo so sánh chi tiết (tệp này).")
    lines.append("- `comparison_old_vs_new.xlsx`: Bảng Excel 5 sheets so sánh Old vs New.")
    lines.append("- `basic_metrics.xlsx` & `analysis/`: Bộ metric chuẩn và phân tích xung đột/lỗi (`by_correctness_0.8/` & `by_exact_match/`).")
    lines.append("- `batch_work/`: Toàn bộ JSONL input/output gốc và trạng thái 3 Vertex AI Batch Jobs.")

    return "\n".join(lines) + "\n"


# =============================================================================
# 4. Main CLI Entrypoint
# =============================================================================


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=(
            "Thí nghiệm đề xuất bởi Nam: lọc các câu Both_Incorrect (No RAG & Standard RAG đều sai) "
            "từ benchmark hiện có, chạy lại No RAG (prompt V2), Standard RAG (prompt V2), và ASTUTE RAG "
            "qua Vertex AI Batch, lưu full result từng phương pháp và lập báo cáo so sánh."
        )
    )
    p.add_argument("--baseline-gemini", default=DEFAULT_BASELINE_GEMINI)
    p.add_argument("--baseline-qwen", default=DEFAULT_BASELINE_QWEN)
    p.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    p.add_argument("--location", default=DEFAULT_LOCATION)
    p.add_argument("--gcs-prefix", default=DEFAULT_GCS_PREFIX)
    p.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    p.add_argument("--threshold", type=float, default=DEFAULT_CORRECTNESS_THRESHOLD)
    p.add_argument("--poll-interval", type=float, default=20.0)
    p.add_argument("--dry-run", action="store_true", help="Chỉ lọc câu hỏi, dựng JSONL kiểm tra, KHÔNG gọi API.")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    stop_event = threading.Event()

    def _handle_sigint(signum, frame):
        log("Nhận tín hiệu dừng (Ctrl+C)...")
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_sigint)

    baseline_path = Path(args.baseline_gemini)
    if not baseline_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy baseline Gemini: '{baseline_path}'")

    log(f"[1/6] Đang lọc tập Both_Incorrect (Correctness < {args.threshold}) từ '{baseline_path}'...")
    selected, selection_summary, raw_baseline = select_both_incorrect_records(
        baseline_path=baseline_path,
        threshold=args.threshold,
    )
    all_old_400: list[dict[str, Any]] = list(raw_baseline.get("results") or [])
    old_by_key = {(r["dataset"], r["question_id"]): r for r in selected}
    n = len(selected)
    datasets = [ds for ds in DATASET_ORDER if any(r["dataset"] == ds for r in selected)]
    log(
        f"  -> Đã chọn {n}/{selection_summary['baseline_total_questions']} câu: {selection_summary['by_dataset']} "
        f"(tiêu chí phụ EM==0 có {selection_summary['alternative_em_criterion_count']} câu)."
    )

    q_payload = build_question_list_payload(selected, selection_summary)
    q_json_path, q_csv_path = save_question_list_files(
        out_dir=out_dir,
        payload=q_payload,
        json_filename=f"selected_questions_both_incorrect_{n}q.json",
        csv_filename=f"selected_questions_both_incorrect_{n}q.csv",
    )
    log(f"  -> Đã lưu danh sách câu: '{q_json_path}' và '{q_csv_path}'")

    # Trích xuất thêm danh sách tham chiếu Qwen (đọc-only, không chạy vì server Qwen offline)
    qwen_ref_summary: dict[str, Any] | None = None
    qwen_path = Path(args.baseline_qwen)
    if qwen_path.is_file():
        qwen_sel, qwen_ref_summary, _ = select_both_incorrect_records(
            baseline_path=qwen_path,
            threshold=args.threshold,
        )
        qwen_payload = build_question_list_payload(qwen_sel, qwen_ref_summary)
        qwen_payload["metadata"]["execution_status"] = (
            "NOT_EXECUTED — QWEN_BASE_URL (https://unpleased-drift-poking.ngrok-free.dev/v1) offline (HTTP 404 Not Found)"
        )
        qwen_ref_path, _ = save_question_list_files(
            out_dir=out_dir,
            payload=qwen_payload,
            json_filename=f"qwen_both_incorrect_questions_{len(qwen_sel)}q_reference.json",
        )
        log(f"  -> Đã lưu danh sách tham chiếu Qwen ({len(qwen_sel)} câu): '{qwen_ref_path}'")

    # Dựng context cho từng câu (100% tái sử dụng chunks cũ)
    ctx_map: dict[tuple[str, str], tuple[str, list[str], str, str]] = {}
    for r in selected:
        ctx_map[(r["dataset"], r["question_id"])] = build_contexts_for_record(r)

    # Wave 1 items: no_rag (V2), standard_rag (V2), astute_gen (unchanged)
    wave1_items: list[BatchRequestItem] = []
    for r in selected:
        ds, qid, q = r["dataset"], r["question_id"], r["question"]
        std_ctx, _, _, _ = ctx_map[(ds, qid)]
        wave1_items.append(
            BatchRequestItem(
                key=make_key(ds, qid, "no_rag"),
                prompt=NO_RAG_PROMPT_V2.format(question=q),
                temperature=args.temperature,
                max_output_tokens=1024,
            )
        )
        wave1_items.append(
            BatchRequestItem(
                key=make_key(ds, qid, "standard_rag"),
                prompt=STANDARD_RAG_PROMPT_V2.format(context=std_ctx, question=q),
                temperature=args.temperature,
                max_output_tokens=1024,
            )
        )
        wave1_items.append(
            BatchRequestItem(
                key=make_key(ds, qid, "astute_gen"),
                prompt=ASTUTE_P_GEN.format(question=q),
                temperature=args.temperature,
                max_output_tokens=1024,
            )
        )

    prompt_info: dict[str, Any] = {
        "no_rag": {
            "changed": True,
            "old_sha256": sha256_text(NO_RAG_PROMPT),
            "new_sha256": sha256_text(NO_RAG_PROMPT_V2),
            "old_template": NO_RAG_PROMPT,
            "new_template": NO_RAG_PROMPT_V2,
            "versions": [("Old (Baseline)", NO_RAG_PROMPT), ("New (Prompt V2)", NO_RAG_PROMPT_V2)],
        },
        "standard_rag": {
            "changed": True,
            "old_19_12_sha256": sha256_text(OLD_NAIVE_RAG_PROMPT_19_12),
            "old_20_12_sha256": sha256_text(NAIVE_RAG_PROMPT),
            "new_sha256": sha256_text(STANDARD_RAG_PROMPT_V2),
            "old_19_12_template": OLD_NAIVE_RAG_PROMPT_19_12,
            "old_20_12_template": NAIVE_RAG_PROMPT,
            "new_template": STANDARD_RAG_PROMPT_V2,
            "versions": [
                ("Old 19/12 (nq/triviaqa/popqa)", OLD_NAIVE_RAG_PROMPT_19_12),
                ("Old 20/12 (bioasq_short)", NAIVE_RAG_PROMPT),
                ("New (Prompt V2)", STANDARD_RAG_PROMPT_V2),
            ],
        },
        "astute_rag": {
            "changed": False,
            "p_gen_sha256": sha256_text(ASTUTE_P_GEN),
            "p_ans_sha256": sha256_text(ASTUTE_P_ANS),
            "p_gen_template": ASTUTE_P_GEN,
            "p_ans_template": ASTUTE_P_ANS,
            "versions": [
                ("Unchanged ASTUTE_P_GEN", ASTUTE_P_GEN),
                ("Unchanged ASTUTE_P_ANS (current main)", ASTUTE_P_ANS),
            ],
        },
    }

    work_dir = out_dir / "batch_work"
    state_path = work_dir / "batch_state.json"

    if args.dry_run:
        dry_jsonl = work_dir / "wave1_gen" / "input_dryrun.jsonl"
        write_batch_input_jsonl(wave1_items, dry_jsonl, backend="vertex_gcs")
        log(
            f"[DRY-RUN OK] Đã kiểm tra {n} câu, dựng {len(wave1_items)} Wave 1 requests tại '{dry_jsonl}'. "
            f"Dự kiến tổng API calls: Wave1={len(wave1_items)}, Wave2={n}, Wave3_Judge={n * 3} (Tổng={len(wave1_items) + n + n * 3})."
        )
        return

    batch_client = GeminiBatchClient(
        backend="vertex_gcs",
        location=args.location,
        gcs_prefix=args.gcs_prefix,
    )
    state = load_batch_state(state_path)

    # --- WAVE 1: No RAG (V2) + Standard RAG (V2) + ASTUTE P_GEN ---
    log(f"\n[2/6] Chạy Wave 1 Generation ({len(wave1_items)} requests) trên '{args.model}'...")
    w1_results, w1_usage, _ = execute_or_resume_wave(
        wave_name="wave1_gen",
        model=args.model,
        items=wave1_items,
        batch_client=batch_client,
        work_dir=work_dir,
        state=state,
        state_path=state_path,
        poll_interval=args.poll_interval,
        stop_event=stop_event,
    )

    # --- WAVE 2: ASTUTE P_ANS ---
    wave2_items: list[BatchRequestItem] = []
    astute_pgen_info: dict[tuple[str, str], dict[str, Any]] = {}
    for r in selected:
        ds, qid, q = r["dataset"], r["question_id"], r["question"]
        _, astute_ctx, _, _ = ctx_map[(ds, qid)]
        k_gen = make_key(ds, qid, "astute_gen")
        r_gen = w1_results.get(k_gen)
        gen_raw = (r_gen.text if r_gen and r_gen.ok else "").strip()
        filtered_idk = _is_unknown_internal_passage(gen_raw)
        internal_passages = [] if filtered_idk else [gen_raw]
        d_0 = list(astute_ctx) + internal_passages
        s_0 = [1] * len(astute_ctx) + [0] * len(internal_passages)
        context_init = _format_astute_context(d_0, s_0)

        astute_pgen_info[(ds, qid)] = {
            "raw": gen_raw,
            "filtered_idk": filtered_idk,
            "internal_passage": internal_passages[0] if internal_passages else "I don't know",
            "ok": bool(r_gen and r_gen.ok),
            "error": "" if (r_gen and r_gen.ok) else (r_gen.error if r_gen else "Missing Wave 1 astute_gen"),
            "meta": w1_usage.get(k_gen, {}),
        }
        wave2_items.append(
            BatchRequestItem(
                key=make_key(ds, qid, "astute_ans"),
                prompt=ASTUTE_P_ANS.format(
                    context_init=context_init,
                    consolidated_context_line="",
                    question=q,
                ),
                temperature=args.temperature,
                max_output_tokens=2048,
            )
        )

    log(f"\n[3/6] Chạy Wave 2 ASTUTE P_ANS ({len(wave2_items)} requests) trên '{args.model}'...")
    w2_results, w2_usage, _ = execute_or_resume_wave(
        wave_name="wave2_astute_ans",
        model=args.model,
        items=wave2_items,
        batch_client=batch_client,
        work_dir=work_dir,
        state=state,
        state_path=state_path,
        poll_interval=args.poll_interval,
        stop_event=stop_event,
    )

    # --- WAVE 3: LLM Judge (gemini-3.8-flash) ---
    wave3_items: list[BatchRequestItem] = []
    extracted_answers: dict[tuple[str, str, str], str] = {}
    for r in selected:
        ds, qid, q = r["dataset"], r["question_id"], r["question"]
        _, _, ret_src, judge_gt = ctx_map[(ds, qid)]

        for mode in MODES:
            if mode == "no_rag":
                res_obj = w1_results.get(make_key(ds, qid, "no_rag"))
            elif mode == "standard_rag":
                res_obj = w1_results.get(make_key(ds, qid, "standard_rag"))
            else:
                res_obj = w2_results.get(make_key(ds, qid, "astute_ans"))
            ans = extract_answer(res_obj.text) if (res_obj and res_obj.ok) else ""
            extracted_answers[(ds, qid, mode)] = ans
            if res_obj and res_obj.ok:
                wave3_items.append(
                    BatchRequestItem(
                        key=make_key(ds, qid, f"judge::{mode}"),
                        prompt=LLM_JUDGE_PROMPT.format(
                            question=q,
                            ground_truth=judge_gt,
                            prediction=ans,
                            retrieval_source="" if mode == "no_rag" else ret_src,
                        ),
                    )
                )

    log(f"\n[4/6] Chạy Wave 3 LLM Judge ({len(wave3_items)} requests) trên '{args.judge_model}'...")
    w3_results, w3_usage, _ = execute_or_resume_wave(
        wave_name="wave3_judge",
        model=args.judge_model,
        items=wave3_items,
        batch_client=batch_client,
        work_dir=work_dir,
        state=state,
        state_path=state_path,
        poll_interval=args.poll_interval,
        stop_event=stop_event,
    )

    # --- Lắp ghép fullresult.json và per-method results ---
    log("\n[5/6] Đang tổng hợp fullresult.json, fullresult từng phương pháp và chạy phân tích...")
    errors_list: list[str] = []
    new_records: list[dict[str, Any]] = []
    gen_totals_by_ds: dict[str, dict[str, dict[str, list[float]]]] = {
        ds: {m: {"em": [], "faithfulness": [], "correctness": []} for m in MODES}
        for ds in datasets
    }

    for r in selected:
        ds, qid = r["dataset"], r["question_id"]
        gt_val = str((r.get("ground_truth") or {}).get("value") or "")
        gt_aliases = list((r.get("ground_truth") or {}).get("aliases") or [])

        preds_block: dict[str, dict[str, Any]] = {}
        for mode in MODES:
            is_no = mode == "no_rag"
            if mode == "no_rag":
                k_gen = make_key(ds, qid, "no_rag")
                gen_res = w1_results.get(k_gen)
                gen_meta = w1_usage.get(k_gen, {})
                usage_obj = gen_meta.get("usage", {})
                finish_reason = gen_meta.get("finish_reason", "")
            elif mode == "standard_rag":
                k_gen = make_key(ds, qid, "standard_rag")
                gen_res = w1_results.get(k_gen)
                gen_meta = w1_usage.get(k_gen, {})
                usage_obj = gen_meta.get("usage", {})
                finish_reason = gen_meta.get("finish_reason", "")
            else:
                k_ans = make_key(ds, qid, "astute_ans")
                gen_res = w2_results.get(k_ans)
                ans_meta = w2_usage.get(k_ans, {})
                pgen_meta = astute_pgen_info[(ds, qid)]["meta"]
                usage_obj = sum_usage(pgen_meta.get("usage", {}), ans_meta.get("usage", {}))
                finish_reason = ans_meta.get("finish_reason", "")

            ok = bool(gen_res and gen_res.ok)
            raw_out = gen_res.text if ok else ""
            ans = extracted_answers[(ds, qid, mode)] if ok else ""
            em_score = float(calc_exact_match(ans, gt_val, gt_aliases) if ok else 0)

            k_j = make_key(ds, qid, f"judge::{mode}")
            j_res = w3_results.get(k_j)
            if not ok:
                err_msg = f"Generation failed ({ds}:{qid}:{mode}): {gen_res.error if gen_res else 'missing'}"
                errors_list.append(err_msg)
                faith: float | None = None if is_no else 0.0
                corr = 0.0
                reasons = err_msg
            elif j_res and j_res.ok:
                has_corr_tag = bool(re.search(r"<CORRECTNESS>.*?</CORRECTNESS>", j_res.text or "", flags=re.DOTALL | re.IGNORECASE))
                has_faith_tag = bool(re.search(r"<FAITHFULNESS>.*?</FAITHFULNESS>", j_res.text or "", flags=re.DOTALL | re.IGNORECASE))
                if not has_corr_tag or (not is_no and not has_faith_tag):
                    errors_list.append(
                        f"Judge parse warning ({ds}:{qid}:{mode}): missing tag(s) in raw output={j_res.text[:160]!r}"
                    )
                parsed = parse_llm_judge_output(j_res.text)
                faith = None if is_no else float(parsed["faithfulness"])
                corr = float(parsed["correctness"])
                reasons = str(parsed["reasons"])
            else:
                err_msg = f"Judge failed ({ds}:{qid}:{mode}): {j_res.error if j_res else 'missing'}"
                errors_list.append(err_msg)
                faith = None if is_no else 0.0
                corr = 0.0
                reasons = err_msg

            entry: dict[str, Any] = {
                "answer": ans,
                "ok": ok,
                "metrics": {
                    "em": em_score,
                    "faithfulness": faith,
                    "correctness": corr,
                },
                "judge_reasons": reasons,
                "raw_output": raw_out,
                "finish_reason": finish_reason,
                "usage": usage_obj,
                "is_idk": is_idk_answer(ans),
            }
            if mode == "astute_rag":
                pg = astute_pgen_info[(ds, qid)]
                entry["internal_passage"] = pg["internal_passage"]
                entry["internal_passage_raw"] = pg["raw"]
                entry["p_gen_filtered_idk"] = pg["filtered_idk"]
                entry["p_gen_finish_reason"] = pg["meta"].get("finish_reason", "")
                if not pg["ok"]:
                    errors_list.append(f"ASTUTE P_GEN failed ({ds}:{qid}): {pg['error']}")
            preds_block[mode] = entry

            gen_totals_by_ds[ds][mode]["em"].append(em_score)
            gen_totals_by_ds[ds][mode]["correctness"].append(corr)
            if faith is not None:
                gen_totals_by_ds[ds][mode]["faithfulness"].append(faith)

        new_rec = {
            "branch": "gemini",
            "model": args.model,
            "dataset": ds,
            "suite": r.get("suite", "wiki18"),
            "question_id": qid,
            "question": r["question"],
            "question_type": r.get("question_type", ""),
            "top_k": r.get("top_k", 5),
            "astute_t": DEFAULT_ASTUTE_T,
            "temperature": args.temperature,
            "title_aware": True,
            "ground_truth": r["ground_truth"],
            "retrieval": r["retrieval"],
            "predictions": preds_block,
        }
        new_records.append(new_rec)

    generation_summary: dict[str, dict[str, dict[str, float | None]]] = {}
    for ds in datasets:
        generation_summary[ds] = {}
        for mode in MODES:
            em_l = gen_totals_by_ds[ds][mode]["em"]
            f_l = gen_totals_by_ds[ds][mode]["faithfulness"]
            c_l = gen_totals_by_ds[ds][mode]["correctness"]
            generation_summary[ds][mode] = {
                "em": (sum(em_l) / len(em_l)) if em_l else None,
                "faithfulness": (sum(f_l) / len(f_l)) if f_l else None,
                "correctness": (sum(c_l) / len(c_l)) if c_l else None,
            }

    retrieval_summary = compute_subset_retrieval_summary(selected, datasets)

    run_meta = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "nam_both_incorrect_prompt_rerun",
        "model": args.model,
        "judge_model": args.judge_model,
        "location": args.location,
        "temperature": args.temperature,
        "astute_t": DEFAULT_ASTUTE_T,
        "datasets": datasets,
        "modes": list(MODES),
        "selected_retriever": "dense",
        "top_k": 5,
        "subset_size": n,
        "selection_summary": selection_summary,
    }

    full_result = {
        "metadata": run_meta,
        "retrieval_summary": retrieval_summary,
        "generation_summary": generation_summary,
        "results": new_records,
    }

    # 1. Xuất fullresult.json + basic_metrics.xlsx chuẩn repo
    exported_std, console_summary = export_evaluation_outputs(
        output_dir=out_dir,
        full_result=full_result,
        datasets=datasets,
        retrieval_summary=retrieval_summary,
        generation_summary=generation_summary,
        mode_keys=MODES,
    )
    log(f"  -> Đã lưu '{exported_std['fullresult']}' và '{exported_std['basic_metrics']}'")

    # 2. Xuất full result từng phương pháp
    per_method_paths = export_per_method_fullresults(
        out_dir=out_dir,
        new_records=new_records,
        old_by_key=old_by_key,
        prompt_info=prompt_info,
        run_meta=run_meta,
        threshold=args.threshold,
    )
    for m, p in per_method_paths.items():
        log(f"  -> Đã lưu per-method ({m}): '{p}'")

    # 3. Xuất 01_run_config_and_prompts.json
    cfg_path = out_dir / "01_run_config_and_prompts.json"
    cfg_payload = {
        "run_metadata": run_meta,
        "prompts": {
            m: {k: v for k, v in info.items() if k != "versions"}
            for m, info in prompt_info.items()
        },
        "llm_judge_prompt": {
            "sha256": sha256_text(LLM_JUDGE_PROMPT),
            "template": LLM_JUDGE_PROMPT,
        },
        "batch_jobs": state,
        "qwen_reference_status": qwen_ref_summary,
        "errors": errors_list,
    }
    cfg_path.write_text(json.dumps(cfg_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4. Chạy phân tích ngoại tuyến eval/analyze_results.py (cả correctness 0.8 & EM)
    run_offline_analysis(
        input_json=exported_std["fullresult"],
        output_dir=out_dir / "analysis" / "by_correctness_0.8",
        correct_metric="correctness",
        threshold=args.threshold,
    )
    run_offline_analysis(
        input_json=exported_std["fullresult"],
        output_dir=out_dir / "analysis" / "by_exact_match",
        correct_metric="em",
        threshold=args.threshold,
    )

    # 5. Xuất Excel so sánh & Báo cáo Markdown so sánh
    comp_xlsx = export_comparison_excel(
        out_path=out_dir / "comparison_old_vs_new.xlsx",
        new_records=new_records,
        old_by_key=old_by_key,
        datasets=datasets,
        prompt_info=prompt_info,
        threshold=args.threshold,
    )
    comp_md_text = build_comparison_markdown(
        out_dir=out_dir,
        new_records=new_records,
        old_by_key=old_by_key,
        all_old_400=all_old_400,
        datasets=datasets,
        selection_summary=selection_summary,
        qwen_ref_summary=qwen_ref_summary,
        prompt_info=prompt_info,
        batch_state=state,
        errors_list=errors_list,
        threshold=args.threshold,
    )
    comp_md = out_dir / "COMPARISON_REPORT_OLD_VS_NEW.md"
    comp_md.write_text(comp_md_text, encoding="utf-8")

    log(f"\n[6/6] HOÀN TẤT TOÀN BỘ THÍ NGHIỆM!")
    log(f"  - Báo cáo so sánh MD : {comp_md}")
    log(f"  - Báo cáo so sánh XLS: {comp_xlsx}")
    log(f"  - Tổng số lỗi API/Judge: {len(errors_list)}")
    print("\n" + console_summary, flush=True)


if __name__ == "__main__":
    main()

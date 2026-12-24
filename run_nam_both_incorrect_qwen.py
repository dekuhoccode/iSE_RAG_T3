from __future__ import annotations

import argparse
import json
import random
import re
import signal
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ai_client import (
    BatchItemResult,
    BatchRequestItem,
    GeminiBatchClient,
    QwenAIClient,
)
from eval.analyze_results import run_offline_analysis
from eval.metrics import calc_exact_match, extract_answer
from eval.reporter import export_evaluation_outputs
from generation.generation_client import (
    ASTUTE_P_ANS,
    ASTUTE_P_GEN,
    LLM_JUDGE_PROMPT,
    NAIVE_RAG_PROMPT,
    NO_RAG_PROMPT,
    _format_astute_context,
    _is_unknown_internal_passage,
    parse_llm_judge_output,
)
from run_nam_both_incorrect_experiment import (
    DATASET_LABELS,
    DATASET_ORDER,
    DEFAULT_ASTUTE_T,
    DEFAULT_BASELINE_QWEN,
    DEFAULT_CORRECTNESS_THRESHOLD,
    DEFAULT_JUDGE_MODEL,
    DEFAULT_LOCATION,
    DEFAULT_TEMPERATURE,
    MODE_LABELS,
    MODES,
    NO_RAG_PROMPT_V2,
    STANDARD_RAG_PROMPT_V2,
    build_contexts_for_record,
    build_question_list_payload,
    classify_conflict,
    classify_grounding_bucket,
    classify_transition,
    compute_mode_stats,
    compute_subset_retrieval_summary,
    execute_or_resume_wave,
    export_comparison_excel,
    export_per_method_fullresults,
    fmt_delta,
    fmt_num,
    fmt_pct,
    is_idk_answer,
    load_batch_state,
    log,
    make_key,
    safe_float,
    safe_opt_float,
    save_question_list_files,
    select_both_incorrect_records,
    sha256_text,
    sum_usage,
)

DEFAULT_QWEN_MODEL = "qwen3-14b"
DEFAULT_QWEN_OUTPUT_DIR = (
    "outputs_benchmark/2026-12-24_nam_both_incorrect_rerun_qwen3-14b_96q"
)
DEFAULT_QWEN_GCS_PREFIX = "nam_both_incorrect_qwen_judge_20261224"
DEFAULT_CONCURRENCY = 12
DEFAULT_TIMEOUT = 240.0
DEFAULT_MAX_RETRIES = 3

_STEP1_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*1\b", flags=re.IGNORECASE)
_STEP2_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*2\b", flags=re.IGNORECASE)
_STEP3_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*3\b", flags=re.IGNORECASE)
_THINK_TAG_RE = re.compile(r"<think>.*?</think>", flags=re.DOTALL | re.IGNORECASE)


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


def preflight_qwen(
    base_url: str | None,
    api_key: str | None,
    requested_model: str,
    temperature: float,
    timeout: float,
) -> tuple[str, dict[str, Any]]:
    """Kiểm tra Qwen server, phân giải tên model thực tế và sanity ping 1 câu ngắn."""
    client = QwenAIClient(
        api_key=api_key,
        base_url=base_url,
        default_model=requested_model,
        timeout=min(timeout, 60.0),
    )
    try:
        log(f"[Preflight] Kiểm tra Qwen server: {client.base_url}")
        resolved_model, available = client.resolve_server_model(requested_model)
        log(f"[Preflight] /models OK | available={available} | resolved='{resolved_model}'")
        if available and resolved_model not in available:
            raise RuntimeError(
                f"Model '{requested_model}' không có trên server ({available}). Hãy truyền --model phù hợp."
            )
        ping = client.generate_with_meta(
            prompt="Reply with only <ANSWER>ready</ANSWER>.",
            model=resolved_model,
            temperature=temperature,
            max_output_tokens=64,
        )
        log(
            f"[Preflight] /chat/completions OK | returned='{ping['model_returned']}' | "
            f"latency={ping['latency_sec']:.2f}s | finish='{ping['finish_reason']}' | reply={ping['text'][:60]!r}"
        )
        return resolved_model, {
            "base_url": client.base_url,
            "available_models": available,
            "requested_model": requested_model,
            "resolved_model": resolved_model,
            "model_returned": ping.get("model_returned", resolved_model),
            "ping_latency_sec": ping.get("latency_sec"),
            "ping_finish_reason": ping.get("finish_reason", ""),
            "ping_has_reasoning_content": bool(ping.get("reasoning_content")),
            "ping_has_think_tag": bool(_THINK_TAG_RE.search(ping.get("text") or "")),
            "ping_usage": ping.get("usage", {}),
        }
    finally:
        client.close()


def _call_with_retry(fn, max_retries: int, label: str, stop_event: threading.Event) -> tuple[dict[str, Any], int]:
    last_exc: Exception | None = None
    total = max(1, max_retries + 1)
    for attempt in range(1, total + 1):
        if stop_event.is_set():
            raise InterruptedError("Đã nhận tín hiệu dừng.")
        try:
            return fn(), attempt
        except Exception as exc:
            last_exc = exc
            if attempt >= total:
                break
            wait_s = min(30.0, 1.5 * (2 ** (attempt - 1)) + random.uniform(0.2, 0.8))
            log(f"  [Retry {attempt}/{max_retries}] {label}: {type(exc).__name__}: {str(exc)[:140]} (chờ {wait_s:.1f}s)")
            if stop_event.wait(timeout=wait_s):
                raise InterruptedError("Đã nhận tín hiệu dừng.")
    assert last_exc is not None
    raise last_exc


def run_qwen_generation_subset(
    selected: list[dict[str, Any]],
    ctx_map: dict[tuple[str, str], tuple[str, list[str], str, str]],
    model_name: str,
    base_url: str | None,
    api_key: str | None,
    temperature: float,
    concurrency: int,
    timeout: float,
    max_retries: int,
    out_dir: Path,
    stop_event: threading.Event,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Chạy đa luồng 3 chế độ (No RAG V2, Standard RAG V2, ASTUTE RAG) cho tập Both_Incorrect trên Qwen."""
    traces_dir = out_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    calls_path = traces_dir / "generation_calls.jsonl"
    ckpt_path = traces_dir / "generation_checkpoint.jsonl"
    unjudged_path = traces_dir / "unjudged_results.jsonl"

    existing: dict[tuple[str, str], dict[str, Any]] = {}
    for row in load_jsonl(ckpt_path):
        ds, qid = str(row.get("dataset") or ""), str(row.get("question_id") or "")
        preds = row.get("predictions") or {}
        if ds and qid and set(MODES).issubset(preds.keys()) and all(preds[m].get("ok", True) for m in MODES):
            existing[(ds, qid)] = row

    pending = [r for r in selected if (r["dataset"], r["question_id"]) not in existing]
    log(
        f"\n[2/5] Qwen Generation | model={model_name} | temp={temperature} | concurrency={concurrency} | "
        f"resume={len(existing)}/{len(selected)} | pending={len(pending)}"
    )

    trace_lock = threading.Lock()
    ckpt_lock = threading.Lock()
    state_lock = threading.Lock()
    clients_lock = threading.Lock()
    created_clients: list[QwenAIClient] = []
    tl = threading.local()
    errors: list[str] = []

    def _get_client() -> QwenAIClient:
        c = getattr(tl, "client", None)
        if c is None:
            c = QwenAIClient(
                api_key=api_key,
                base_url=base_url,
                default_model=model_name,
                timeout=timeout,
                max_connections=max(16, concurrency + 4),
            )
            tl.client = c
            with clients_lock:
                created_clients.append(c)
        return c

    done_cnt = len(existing)
    new_cnt = 0
    t_start = time.perf_counter()

    def _invoke(client: QwenAIClient, ds: str, qid: str, mode: str, step: str, prompt: str, max_tokens: int) -> dict[str, Any]:
        label = f"{ds}:{qid}:{mode}:{step}"
        started = datetime.now(timezone.utc).isoformat()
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
            )
            raw_text = str(meta.get("text") or "")
            row = {
                "timestamp": started,
                "dataset": ds,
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
                "raw_output": raw_text,
                "reasoning_content": meta.get("reasoning_content", ""),
                "extracted_answer": extract_answer(raw_text) if step in ("final", "p_ans") else "",
            }
            append_jsonl(calls_path, row, trace_lock)
            return row
        except InterruptedError:
            raise
        except Exception as exc:
            err_row = {
                "timestamp": started,
                "dataset": ds,
                "question_id": qid,
                "mode": mode,
                "step": step,
                "model": model_name,
                "ok": False,
                "error": f"{type(exc).__name__}: {exc}",
                "finish_reason": "",
                "latency_sec": 0.0,
                "usage": {},
                "raw_output": "",
                "reasoning_content": "",
                "extracted_answer": "",
            }
            append_jsonl(calls_path, err_row, trace_lock)
            return err_row

    def _process(r: dict[str, Any]) -> None:
        nonlocal done_cnt, new_cnt
        if stop_event.is_set():
            return
        client = _get_client()
        ds, qid, q = r["dataset"], r["question_id"], r["question"]
        gt_val = str((r.get("ground_truth") or {}).get("value") or "")
        gt_aliases = list((r.get("ground_truth") or {}).get("aliases") or [])
        std_ctx, astute_ctx, _, _ = ctx_map[(ds, qid)]

        preds: dict[str, dict[str, Any]] = {}
        any_failed = False

        # 1. No RAG (V2)
        tr_no = _invoke(client, ds, qid, "no_rag", "final", NO_RAG_PROMPT_V2.format(question=q), 1024)
        ok_no = bool(tr_no["ok"])
        if not ok_no:
            any_failed = True
        ans_no = tr_no["extracted_answer"] if ok_no else ""
        preds["no_rag"] = {
            "answer": ans_no,
            "ok": ok_no,
            "error": tr_no["error"],
            "metrics": {
                "em": float(calc_exact_match(ans_no, gt_val, gt_aliases) if ok_no else 0),
                "faithfulness": None,
                "correctness": None,
            },
            "judge_reasons": "Pending judge",
            "raw_output": tr_no["raw_output"],
            "reasoning_content": tr_no["reasoning_content"],
            "finish_reason": tr_no["finish_reason"],
            "usage": tr_no["usage"],
            "latency_sec": tr_no["latency_sec"],
            "is_idk": is_idk_answer(ans_no),
        }

        # 2. Standard RAG (V2)
        tr_std = _invoke(
            client,
            ds,
            qid,
            "standard_rag",
            "final",
            STANDARD_RAG_PROMPT_V2.format(context=std_ctx, question=q),
            1024,
        )
        ok_std = bool(tr_std["ok"])
        if not ok_std:
            any_failed = True
        ans_std = tr_std["extracted_answer"] if ok_std else ""
        preds["standard_rag"] = {
            "answer": ans_std,
            "ok": ok_std,
            "error": tr_std["error"],
            "metrics": {
                "em": float(calc_exact_match(ans_std, gt_val, gt_aliases) if ok_std else 0),
                "faithfulness": None,
                "correctness": None,
            },
            "judge_reasons": "Pending judge",
            "raw_output": tr_std["raw_output"],
            "reasoning_content": tr_std["reasoning_content"],
            "finish_reason": tr_std["finish_reason"],
            "usage": tr_std["usage"],
            "latency_sec": tr_std["latency_sec"],
            "is_idk": is_idk_answer(ans_std),
        }

        # 3. ASTUTE RAG (P_GEN -> P_ANS)
        tr_gen = _invoke(client, ds, qid, "astute_rag", "p_gen", ASTUTE_P_GEN.format(question=q), 1024)
        if not tr_gen["ok"]:
            any_failed = True
            preds["astute_rag"] = {
                "answer": "",
                "ok": False,
                "error": f"p_gen failed: {tr_gen['error']}",
                "metrics": {"em": 0.0, "faithfulness": None, "correctness": None},
                "judge_reasons": "Generation failed",
                "raw_output": "",
                "internal_passage": "",
                "internal_passage_raw": "",
                "p_gen_filtered_idk": True,
                "p_gen_finish_reason": tr_gen["finish_reason"],
                "finish_reason": "",
                "usage": tr_gen["usage"],
                "latency_sec": tr_gen["latency_sec"],
                "is_idk": False,
            }
        else:
            gen_raw = tr_gen["raw_output"].strip()
            filtered_idk = _is_unknown_internal_passage(gen_raw)
            internal_passages = [] if filtered_idk else [gen_raw]
            d_0 = list(astute_ctx) + internal_passages
            s_0 = [1] * len(astute_ctx) + [0] * len(internal_passages)
            context_init = _format_astute_context(d_0, s_0)

            prompt_ans = ASTUTE_P_ANS.format(
                context_init=context_init,
                consolidated_context_line="",
                question=q,
            )
            tr_ans = _invoke(client, ds, qid, "astute_rag", "p_ans", prompt_ans, 2048)
            ok_ans = bool(tr_ans["ok"])
            if not ok_ans:
                any_failed = True
            ans_ast = tr_ans["extracted_answer"] if ok_ans else ""
            preds["astute_rag"] = {
                "answer": ans_ast,
                "ok": ok_ans,
                "error": tr_ans["error"],
                "metrics": {
                    "em": float(calc_exact_match(ans_ast, gt_val, gt_aliases) if ok_ans else 0),
                    "faithfulness": None,
                    "correctness": None,
                },
                "judge_reasons": "Pending judge",
                "raw_output": tr_ans["raw_output"],
                "reasoning_content": tr_ans["reasoning_content"],
                "internal_passage": internal_passages[0] if internal_passages else "I don't know",
                "internal_passage_raw": gen_raw,
                "p_gen_filtered_idk": filtered_idk,
                "p_gen_finish_reason": tr_gen["finish_reason"],
                "finish_reason": tr_ans["finish_reason"],
                "usage": sum_usage(tr_gen["usage"], tr_ans["usage"]),
                "latency_sec": round(tr_gen["latency_sec"] + tr_ans["latency_sec"], 4),
                "is_idk": is_idk_answer(ans_ast),
            }

        rec = {
            "branch": "qwen",
            "model": model_name,
            "dataset": ds,
            "suite": r.get("suite", "wiki18"),
            "question_id": qid,
            "question": q,
            "question_type": r.get("question_type", ""),
            "top_k": r.get("top_k", 5),
            "astute_t": DEFAULT_ASTUTE_T,
            "temperature": temperature,
            "title_aware": True,
            "ground_truth": r["ground_truth"],
            "retrieval": r["retrieval"],
            "predictions": preds,
        }

        with state_lock:
            existing[(ds, qid)] = rec
            done_cnt += 1
            new_cnt += 1
            if any_failed:
                errors.append(f"Qwen generation failed on {ds}:{qid}")
            ld, ln = done_cnt, new_cnt

        if not any_failed:
            append_jsonl(ckpt_path, rec, ckpt_lock)

        if ld % 8 == 0 or ld == len(selected) or any_failed:
            elapsed = time.perf_counter() - t_start
            log(
                f"  [QWEN GEN {ld:>2}/{len(selected)} | {(ld / len(selected)) * 100:5.1f}%] "
                f"{ds:<12} ({qid}) | {elapsed / 60.0:4.1f}m | ~{elapsed / max(ln, 1):4.2f}s/q"
            )

    try:
        if pending:
            with ThreadPoolExecutor(max_workers=max(1, concurrency), thread_name_prefix="qwen-nam") as pool:
                futs = [pool.submit(_process, r) for r in pending]
                for fut in as_completed(futs):
                    fut.result()
    finally:
        for c in created_clients:
            try:
                c.close()
            except Exception:
                pass

    ordered = [existing[(r["dataset"], r["question_id"])] for r in selected if (r["dataset"], r["question_id"]) in existing]
    with unjudged_path.open("w", encoding="utf-8") as f:
        for rec in ordered:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return ordered, errors


def build_qwen_comparison_markdown(
    *,
    model_name: str,
    new_records: list[dict[str, Any]],
    old_by_key: dict[tuple[str, str], dict[str, Any]],
    all_old_400: list[dict[str, Any]],
    datasets: list[str],
    selection_summary: dict[str, Any],
    batch_state: dict[str, Any],
    preflight_info: dict[str, Any],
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

    selected_keys = {(r["dataset"], r["question_id"]) for r in new_records}
    untouched = [r for r in all_old_400 if (r["dataset"], r["question_id"]) not in selected_keys]
    proj_old = {m: compute_mode_stats(all_old_400, m, threshold) for m in MODES}
    proj_new = {m: compute_mode_stats(untouched + new_records, m, threshold) for m in MODES}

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

    jw = (batch_state.get("waves") or {}).get("wave_judge") or {}

    lines: list[str] = []
    lines.append(
        f"# Báo cáo So sánh Thí nghiệm đề xuất bởi Nam — Chạy lại tập `Both_Incorrect` ({n} câu, `{model_name}`)"
    )
    lines.append("")
    lines.append(
        f"> **Thời điểm hoàn tất:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`  \n"
        f"> **Nguồn benchmark cũ (giữ nguyên 100%, không ghi đè):** `{selection_summary['baseline_path']}` (`SHA-256: {selection_summary['baseline_sha256'][:16]}...`)  \n"
        f"> **Tiêu chí lọc tập câu chạy lại:** `{selection_summary['selection_criterion']}` → **`{n} / {selection_summary['baseline_total_questions']}` câu** (`NQ`: {selection_summary['by_dataset'].get('nq', 0)} · `TriviaQA`: {selection_summary['by_dataset'].get('triviaqa', 0)} · `BioASQ-Short`: {selection_summary['by_dataset'].get('bioasq_short', 0)} · `PopQA`: {selection_summary['by_dataset'].get('popqa', 0)})  \n"
        f"> **Mô hình Generation:** `{model_name}` (endpoint `{preflight_info.get('base_url', '')}`, `temperature={DEFAULT_TEMPERATURE}`, `astute_t={DEFAULT_ASTUTE_T}`)  \n"
        f"> **LLM Judge:** `{DEFAULT_JUDGE_MODEL}` (`vertex_gcs`, giữ nguyên 100% `LLM_JUDGE_PROMPT`, Job `{jw.get('job_name', '')}`)  \n"
        f"> **Retrieval:** Tái sử dụng **100% top-5 chunks `Dense` (title-aware)** từ kết quả cũ (`0` retrieval drift)."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"## 1. Tổng hợp kết quả so sánh trên tập `Both_Incorrect` (Cũ vs Mới, `N = {n}`)")
    lines.append("")
    lines.append(
        "| Phương pháp | Old EM | New EM | Δ EM | Old Corr (Avg) | New Corr (Avg) | Δ Corr | Old Corr ≥ 0.8 | New Corr ≥ 0.8 | Δ Câu đúng | Old Faith | New Faith | Old IDK | New IDK |"
    )
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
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
        lines.append(
            f"| **{MODE_LABELS[mode]}** | `+{t['Fixed']}` | `{t['Kept_Correct']}` | `-{t['Broken']}` | `{t['Still_Wrong']}` | **`{t['Fixed'] - t['Broken']:+d}`** |"
        )

    lines.append("")
    lines.append(f"### Tác động ước lượng lên toàn bộ 400 câu (ghép {n} câu mới vào {len(untouched)} câu cũ giữ nguyên)")
    lines.append("")
    lines.append("| Phương pháp | 400q Old EM | 400q Proj. EM | 400q Old Corr | 400q Proj. Corr | 400q Old Corr ≥ 0.8 | 400q Proj. Corr ≥ 0.8 |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for mode in MODES:
        po, pn = proj_old[mode], proj_new[mode]
        lines.append(
            f"| **{MODE_LABELS[mode]}** | `{fmt_num(po['em'])}` | `{fmt_num(pn['em'])}` "
            f"| `{fmt_num(po['correctness'])}` | `{fmt_num(pn['correctness'])}` "
            f"| `{po['corr_pass']}/400` (`{fmt_pct(po['corr_pass'], 400)}`) "
            f"| `{pn['corr_pass']}/400` (`{fmt_pct(pn['corr_pass'], 400)}`) |"
        )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. Chi tiết theo từng Dataset & `has_gold_chunk`")
    lines.append("")
    lines.append("| Dataset | N | Phương pháp | Old EM → New EM | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |")
    lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |")
    for ds in datasets:
        n_sub = [r for r in new_records if r["dataset"] == ds]
        o_sub = [old_by_key[(r["dataset"], r["question_id"])] for r in n_sub]
        for idx_m, mode in enumerate(MODES):
            os_, ns_ = compute_mode_stats(o_sub, mode, threshold), compute_mode_stats(n_sub, mode, threshold)
            lines.append(
                f"| {f'**{DATASET_LABELS.get(ds, ds)}**' if idx_m == 0 else ''} | {str(len(n_sub)) if idx_m == 0 else ''} | {MODE_LABELS[mode]} "
                f"| `{fmt_num(os_['em'])}` → `{fmt_num(ns_['em'])}` "
                f"| `{fmt_num(os_['correctness'])}` → `{fmt_num(ns_['correctness'])}` "
                f"| `{os_['corr_pass']}/{len(n_sub)}` → **`{ns_['corr_pass']}/{len(n_sub)}`** "
                f"| `{fmt_num(os_['faithfulness'])}` → `{fmt_num(ns_['faithfulness'])}` "
                f"| `{os_['idk_count']}` → `{ns_['idk_count']}` |"
            )

    lines.append("")
    lines.append("### Phân tầng theo `has_gold_chunk`")
    lines.append("")
    lines.append("| Nhóm `has_gold_chunk` | N | Phương pháp | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |")
    lines.append("| :--- | :---: | :--- | :---: | :---: | :---: | :---: |")
    for gold_flag, lbl in ((True, "CÓ Gold Chunk (`True`)"), (False, "KHÔNG Gold Chunk (`False`)")):
        n_sub = [r for r in new_records if bool(r["retrieval"].get("has_gold_chunk")) is gold_flag]
        o_sub = [old_by_key[(r["dataset"], r["question_id"])] for r in n_sub]
        for idx_m, mode in enumerate(MODES):
            os_, ns_ = compute_mode_stats(o_sub, mode, threshold), compute_mode_stats(n_sub, mode, threshold)
            lines.append(
                f"| {f'**{lbl}**' if idx_m == 0 else ''} | {str(len(n_sub)) if idx_m == 0 else ''} | {MODE_LABELS[mode]} "
                f"| `{fmt_num(os_['correctness'])}` → `{fmt_num(ns_['correctness'])}` "
                f"| `{os_['corr_pass']}/{len(n_sub)}` → **`{ns_['corr_pass']}/{len(n_sub)}`** "
                f"| `{fmt_num(os_['faithfulness'])}` → `{fmt_num(ns_['faithfulness'])}` "
                f"| `{os_['idk_count']}` → `{ns_['idk_count']}` |"
            )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 3. Kiểm toán Grounding, IDK & Rủi ro Bịa đặt (Hallucination Audit)")
    lines.append("")
    lines.append("| Phiên bản | Phương pháp | IDK | Trung thực (`Faith ≥ 0.8`) | Một phần (`0.5–0.8`) | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) | TB từ `<ANSWER>` | Có `<ANSWER>` | Cắt cụt |")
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
    lines.append("### Dịch chuyển Ma trận Xung đột trên tập chạy lại")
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
    lines.append("## 4. Thay đổi Prompt (Đồng nhất 100% SHA-256 với nhánh Gemini)")
    lines.append("")
    lines.append(f"- **`No RAG`:** Cũ (`{sha256_text(NO_RAG_PROMPT)[:12]}`) → Mới (`{sha256_text(NO_RAG_PROMPT_V2)[:12]}`).")
    lines.append(f"- **`Standard RAG`:** Cũ (`{sha256_text(NAIVE_RAG_PROMPT)[:12]}`) → Mới (`{sha256_text(STANDARD_RAG_PROMPT_V2)[:12]}`).")
    lines.append(f"- **`ASTUTE RAG`:** Giữ nguyên 100% từ `generation/generation_client.py` (`P_GEN={sha256_text(ASTUTE_P_GEN)[:12]}`, `P_ANS={sha256_text(ASTUTE_P_ANS)[:12]}`).")
    lines.append("")
    lines.append("### 4.1 Case Studies tiêu biểu")
    for mode in MODES:
        fx = fixed_examples[mode]
        br = broken_examples[mode]
        lines.append(f"#### `{MODE_LABELS[mode]}` — Sửa đúng mới (`+{len(fx)}`) / Làm hỏng (`-{len(br)}`)")
        for o, r in fx[:8]:
            op, np_ = o["predictions"][mode], r["predictions"][mode]
            lines.append(
                f"- **`{r['dataset']}:{r['question_id']}`** (`gold={r['retrieval'].get('has_gold_chunk')}`) — *{r['question']}* | **GT:** `{r['ground_truth']['value']}`  \n"
                f"  - Cũ: `{op['answer'][:150]}` (`Corr={op['metrics']['correctness']}`, `Faith={op['metrics']['faithfulness']}`)  \n"
                f"  - Mới: `{np_['answer'][:170]}` (`Corr={np_['metrics']['correctness']}`, `Faith={np_['metrics']['faithfulness']}`)"
            )
        if len(fx) > 8:
            lines.append(f"- *(Còn `{len(fx) - 8}` câu khác trong `comparison_old_vs_new.xlsx` và `per_method/fullresult_{mode}.json`.)*")
        for o, r in br[:8]:
            op, np_ = o["predictions"][mode], r["predictions"][mode]
            lines.append(
                f"- **[Broken] `{r['dataset']}:{r['question_id']}`** — *{r['question']}* | **GT:** `{r['ground_truth']['value']}`  \n"
                f"  - Cũ: `{op['answer'][:150]}` (`Corr={op['metrics']['correctness']}`) → Mới: `{np_['answer'][:150]}` (`Corr={np_['metrics']['correctness']}`)"
            )
        lines.append("")

    if halluc_examples:
        lines.append("#### Các ca `Standard RAG` mới có ảo giác sai (`Faith < 0.5, Corr < 0.8`)")
        for o, r in halluc_examples[:8]:
            op, np_ = o["predictions"]["standard_rag"], r["predictions"]["standard_rag"]
            lines.append(
                f"- **`{r['dataset']}:{r['question_id']}`** — *{r['question']}* | GT: `{r['ground_truth']['value']}` | "
                f"Cũ: `{op['answer'][:100]}` → Mới: `{np_['answer'][:120]}` (`Corr={np_['metrics']['correctness']}`, `Faith={np_['metrics']['faithfulness']}`)"
            )
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 5. Lỗi & Điểm chưa chắc chắn")
    lines.append("")
    if errors_list:
        for e in errors_list:
            lines.append(f"- {e}")
    else:
        lines.append(f"- **0 lỗi Generation/Judge** trên toàn bộ `{n}` câu × 3 chế độ (`{n * 3}` lượt chấm Judge).")
    lines.append(
        f"- **Tiêu chí lọc:** `Correctness < {threshold}` (`{n}` câu) vs `EM == 0` (`{selection_summary['alternative_em_criterion_count']}` câu; có `{selection_summary['only_in_em_criterion_count']}` câu false negative EM đã đúng ngữ nghĩa)."
    )
    lines.append(
        "- **Selection bias:** Chưa đo tác động của prompt mới trên phần còn lại (`304` câu) nơi Qwen baseline cũ đã có ít nhất 1 trong 2 phương pháp đúng."
    )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Thí nghiệm đề xuất bởi Nam cho nhánh Qwen (Both_Incorrect Re-run + Vertex Batch Judge)."
    )
    p.add_argument("--baseline-qwen", default=DEFAULT_BASELINE_QWEN)
    p.add_argument("--output-dir", default=DEFAULT_QWEN_OUTPUT_DIR)
    p.add_argument("--model", default=DEFAULT_QWEN_MODEL)
    p.add_argument("--qwen-base-url", default=None)
    p.add_argument("--qwen-api-key", default=None)
    p.add_argument("--concurrency", type=int, default=DEFAULT_CONCURRENCY)
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    p.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES)
    p.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    p.add_argument("--threshold", type=float, default=DEFAULT_CORRECTNESS_THRESHOLD)
    p.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    p.add_argument("--location", default=DEFAULT_LOCATION)
    p.add_argument("--gcs-prefix", default=DEFAULT_QWEN_GCS_PREFIX)
    p.add_argument("--poll-interval", type=float, default=20.0)
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    stop_event = threading.Event()
    signal.signal(signal.SIGINT, lambda s, f: stop_event.set())

    baseline_path = Path(args.baseline_qwen)
    if not baseline_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy baseline Qwen: '{baseline_path}'")

    log(f"[1/5] Lọc tập Both_Incorrect (Correctness < {args.threshold}) từ '{baseline_path}'...")
    selected, selection_summary, raw_baseline = select_both_incorrect_records(
        baseline_path=baseline_path,
        threshold=args.threshold,
    )
    all_old_400 = list(raw_baseline.get("results") or [])
    old_by_key = {(r["dataset"], r["question_id"]): r for r in selected}
    n = len(selected)
    datasets = [ds for ds in DATASET_ORDER if any(r["dataset"] == ds for r in selected)]
    log(
        f"  -> Đã chọn {n}/{selection_summary['baseline_total_questions']} câu: {selection_summary['by_dataset']} "
        f"(EM==0 có {selection_summary['alternative_em_criterion_count']} câu)."
    )

    q_payload = build_question_list_payload(selected, selection_summary)
    save_question_list_files(
        out_dir=out_dir,
        payload=q_payload,
        json_filename=f"selected_questions_both_incorrect_{n}q.json",
        csv_filename=f"selected_questions_both_incorrect_{n}q.csv",
    )

    ctx_map = {(r["dataset"], r["question_id"]): build_contexts_for_record(r) for r in selected}

    if args.dry_run:
        log(
            f"[DRY-RUN OK] Đã chuẩn bị {n} câu cho Qwen ({selection_summary['by_dataset']}). "
            f"Dự kiến: {n * 4} Qwen generation calls + {n * 3} Vertex Judge calls."
        )
        return

    resolved_model, preflight_info = preflight_qwen(
        base_url=args.qwen_base_url,
        api_key=args.qwen_api_key,
        requested_model=args.model,
        temperature=args.temperature,
        timeout=args.timeout,
    )

    unjudged_records, errors_list = run_qwen_generation_subset(
        selected=selected,
        ctx_map=ctx_map,
        model_name=resolved_model,
        base_url=args.qwen_base_url,
        api_key=args.qwen_api_key,
        temperature=args.temperature,
        concurrency=args.concurrency,
        timeout=args.timeout,
        max_retries=args.max_retries,
        out_dir=out_dir,
        stop_event=stop_event,
    )

    # Judge Wave (Vertex AI Batch gemini-3.8-flash)
    judge_items: list[BatchRequestItem] = []
    for rec in unjudged_records:
        ds, qid, q = rec["dataset"], rec["question_id"], rec["question"]
        _, _, ret_src, judge_gt = ctx_map[(ds, qid)]
        for mode in MODES:
            pred = rec["predictions"][mode]
            if not pred.get("ok", True):
                continue
            judge_items.append(
                BatchRequestItem(
                    key=make_key(ds, qid, f"judge::{mode}"),
                    prompt=LLM_JUDGE_PROMPT.format(
                        question=q,
                        ground_truth=judge_gt,
                        prediction=pred.get("answer", ""),
                        retrieval_source="" if mode == "no_rag" else ret_src,
                    ),
                )
            )

    log(f"\n[3/5] Chạy Judge Batch ({len(judge_items)} requests) trên '{args.judge_model}'...")
    batch_client = GeminiBatchClient(
        backend="vertex_gcs",
        location=args.location,
        gcs_prefix=args.gcs_prefix,
    )
    judge_work_dir = out_dir / "traces" / "judge_batch"
    state_path = judge_work_dir / "batch_state.json"
    state = load_batch_state(state_path)
    j_results, _, _ = execute_or_resume_wave(
        wave_name="wave_judge",
        model=args.judge_model,
        items=judge_items,
        batch_client=batch_client,
        work_dir=judge_work_dir,
        state=state,
        state_path=state_path,
        poll_interval=args.poll_interval,
        stop_event=stop_event,
    )

    # Apply Judge Results
    log("\n[4/5] Đang tổng hợp fullresult.json, fullresult từng phương pháp và báo cáo so sánh...")
    gen_totals: dict[str, dict[str, dict[str, list[float]]]] = {
        ds: {m: {"em": [], "faithfulness": [], "correctness": []} for m in MODES}
        for ds in datasets
    }
    final_records: list[dict[str, Any]] = []
    for rec in unjudged_records:
        ds, qid = rec["dataset"], rec["question_id"]
        out_preds: dict[str, dict[str, Any]] = {}
        for mode in MODES:
            is_no = mode == "no_rag"
            pred = dict(rec["predictions"][mode])
            ok = bool(pred.get("ok", True))
            em_score = safe_float((pred.get("metrics") or {}).get("em"), 0.0)
            j_res = j_results.get(make_key(ds, qid, f"judge::{mode}"))
            if not ok:
                faith: float | None = None if is_no else 0.0
                corr = 0.0
                reasons = f"Generation failed: {pred.get('error', '')}"
            elif j_res and j_res.ok:
                has_c = bool(re.search(r"<CORRECTNESS>.*?</CORRECTNESS>", j_res.text or "", flags=re.DOTALL | re.IGNORECASE))
                has_f = bool(re.search(r"<FAITHFULNESS>.*?</FAITHFULNESS>", j_res.text or "", flags=re.DOTALL | re.IGNORECASE))
                if not has_c or (not is_no and not has_f):
                    errors_list.append(f"Judge parse warning ({ds}:{qid}:{mode}): {j_res.text[:160]!r}")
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

            pred["metrics"] = {"em": em_score, "faithfulness": faith, "correctness": corr}
            pred["judge_reasons"] = reasons
            out_preds[mode] = pred
            gen_totals[ds][mode]["em"].append(em_score)
            gen_totals[ds][mode]["correctness"].append(corr)
            if faith is not None:
                gen_totals[ds][mode]["faithfulness"].append(faith)

        rec_out = dict(rec)
        rec_out["predictions"] = out_preds
        final_records.append(rec_out)

    generation_summary = {
        ds: {
            m: {
                "em": sum(gen_totals[ds][m]["em"]) / len(gen_totals[ds][m]["em"]),
                "faithfulness": (
                    sum(gen_totals[ds][m]["faithfulness"]) / len(gen_totals[ds][m]["faithfulness"])
                    if gen_totals[ds][m]["faithfulness"]
                    else None
                ),
                "correctness": sum(gen_totals[ds][m]["correctness"]) / len(gen_totals[ds][m]["correctness"]),
            }
            for m in MODES
        }
        for ds in datasets
    }
    retrieval_summary = compute_subset_retrieval_summary(selected, datasets)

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
            "old_sha256": sha256_text(NAIVE_RAG_PROMPT),
            "new_sha256": sha256_text(STANDARD_RAG_PROMPT_V2),
            "old_template": NAIVE_RAG_PROMPT,
            "new_template": STANDARD_RAG_PROMPT_V2,
            "versions": [("Old (Baseline)", NAIVE_RAG_PROMPT), ("New (Prompt V2)", STANDARD_RAG_PROMPT_V2)],
        },
        "astute_rag": {
            "changed": False,
            "p_gen_sha256": sha256_text(ASTUTE_P_GEN),
            "p_ans_sha256": sha256_text(ASTUTE_P_ANS),
            "p_gen_template": ASTUTE_P_GEN,
            "p_ans_template": ASTUTE_P_ANS,
            "versions": [("Unchanged ASTUTE_P_GEN", ASTUTE_P_GEN), ("Unchanged ASTUTE_P_ANS", ASTUTE_P_ANS)],
        },
    }

    run_meta = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "nam_both_incorrect_prompt_rerun_qwen",
        "model": resolved_model,
        "model_requested": args.model,
        "judge_model": args.judge_model,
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
        "results": final_records,
    }
    exported_std, console_summary = export_evaluation_outputs(
        output_dir=out_dir,
        full_result=full_result,
        datasets=datasets,
        retrieval_summary=retrieval_summary,
        generation_summary=generation_summary,
        mode_keys=MODES,
    )
    export_per_method_fullresults(
        out_dir=out_dir,
        new_records=final_records,
        old_by_key=old_by_key,
        prompt_info=prompt_info,
        run_meta=run_meta,
        threshold=args.threshold,
    )
    (out_dir / "01_run_config_and_prompts.json").write_text(
        json.dumps(
            {
                "run_metadata": run_meta,
                "preflight": preflight_info,
                "prompts": {m: {k: v for k, v in info.items() if k != "versions"} for m, info in prompt_info.items()},
                "llm_judge_prompt": {"sha256": sha256_text(LLM_JUDGE_PROMPT), "template": LLM_JUDGE_PROMPT},
                "judge_batch": state,
                "errors": errors_list,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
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
    export_comparison_excel(
        out_path=out_dir / "comparison_old_vs_new.xlsx",
        new_records=final_records,
        old_by_key=old_by_key,
        datasets=datasets,
        prompt_info=prompt_info,
        threshold=args.threshold,
    )
    comp_md = out_dir / "COMPARISON_REPORT_OLD_VS_NEW.md"
    comp_md.write_text(
        build_qwen_comparison_markdown(
            model_name=resolved_model,
            new_records=final_records,
            old_by_key=old_by_key,
            all_old_400=all_old_400,
            datasets=datasets,
            selection_summary=selection_summary,
            batch_state=state,
            preflight_info=preflight_info,
            errors_list=errors_list,
            threshold=args.threshold,
        ),
        encoding="utf-8",
    )
    log(f"\n[5/5] HOÀN TẤT THÍ NGHIỆM QWEN! Báo cáo: '{comp_md}' | Lỗi: {len(errors_list)}")
    print("\n" + console_summary, flush=True)


if __name__ == "__main__":
    main()

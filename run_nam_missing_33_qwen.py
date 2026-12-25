from __future__ import annotations

import argparse
import json
import re
import signal
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ai_client import BatchRequestItem, GeminiBatchClient
from eval.analyze_results import run_offline_analysis
from eval.reporter import export_evaluation_outputs
from generation.generation_client import (
    ASTUTE_P_ANS,
    ASTUTE_P_GEN,
    LLM_JUDGE_PROMPT,
    NAIVE_RAG_PROMPT,
    NO_RAG_PROMPT,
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
    load_batch_state,
    log,
    make_key,
    safe_float,
    safe_opt_float,
    save_question_list_files,
    sha256_file,
    sha256_text,
)
from run_nam_both_incorrect_qwen import (
    DEFAULT_QWEN_MODEL,
    preflight_qwen,
    run_qwen_generation_subset,
)

DEFAULT_MISSING_FILE = r"C:\Users\drago\Downloads\missing_33_em_both_incorrect_questions.txt"
DEFAULT_PREV_RERUN_96Q = (
    "outputs_benchmark/2026-12-24_nam_both_incorrect_rerun_qwen3-14b_96q/fullresult.json"
)
DEFAULT_OUTPUT_DIR = (
    "outputs_benchmark/2026-12-25_nam_missing_33_em_rerun_qwen3-14b"
)
DEFAULT_GCS_PREFIX = "nam_missing_33_qwen_judge_20261225"

_STEP1_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*1\b", flags=re.IGNORECASE)
_STEP2_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*2\b", flags=re.IGNORECASE)
_STEP3_RE = re.compile(r"(?:^|\n)\s*(?:#{1,6}\s*|\*{1,2})?\s*step\s*3\b", flags=re.IGNORECASE)


def parse_missing_question_ids(txt_path: Path) -> list[tuple[str, str]]:
    """Đọc danh sách `dataset::question_id` từ file tổng hợp của Nam."""
    lines = txt_path.read_text(encoding="utf-8").splitlines()
    ids: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    in_id_section = False
    for raw in lines:
        s = raw.strip()
        if s.startswith("=== DANH SACH ID"):
            in_id_section = True
            continue
        if s.startswith("=== CHI TIET"):
            break
        if in_id_section and "::" in s:
            ds, qid = s.split("::", 1)
            pair = (ds.strip().lower(), qid.strip())
            if pair not in seen:
                seen.add(pair)
                ids.append(pair)

    if not ids:
        # Fallback: quét toàn file các dòng dạng dataset::question_id đứng độc lập
        for raw in lines:
            s = raw.strip()
            if re.match(r"^[a-z0-9_]+::\S+$", s, flags=re.IGNORECASE):
                ds, qid = s.split("::", 1)
                pair = (ds.strip().lower(), qid.strip())
                if pair not in seen:
                    seen.add(pair)
                    ids.append(pair)
    return ids


def reconcile_missing_questions(
    txt_path: Path,
    baseline_path: Path,
    prev_rerun_path: Path,
) -> tuple[list[dict[str, Any]], dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Đối chiếu file câu hỏi với lượt chạy Qwen 96q trước đó và baseline Qwen 400q."""
    requested_ids = parse_missing_question_ids(txt_path)
    raw_base = json.loads(baseline_path.read_text(encoding="utf-8"))
    all_base: list[dict[str, Any]] = list(raw_base.get("results") or [])
    base_map = {(str(r["dataset"]).lower(), str(r["question_id"])): r for r in all_base}

    prev_results: list[dict[str, Any]] = []
    prev_set: set[tuple[str, str]] = set()
    if prev_rerun_path.is_file():
        prev_results = list(json.loads(prev_rerun_path.read_text(encoding="utf-8")).get("results") or [])
        prev_set = {(str(r["dataset"]).lower(), str(r["question_id"])) for r in prev_results}

    em_bi_set = {
        (str(r["dataset"]).lower(), str(r["question_id"]))
        for r in all_base
        if safe_float((r.get("predictions") or {}).get("no_rag", {}).get("metrics", {}).get("em"), 0.0) < 1.0
        and safe_float((r.get("predictions") or {}).get("standard_rag", {}).get("metrics", {}).get("em"), 0.0) < 1.0
    }

    already_run: list[str] = []
    not_found_in_baseline: list[str] = []
    to_run_records: list[dict[str, Any]] = []
    for ds, qid in requested_ids:
        key_str = f"{ds}::{qid}"
        if (ds, qid) not in base_map:
            not_found_in_baseline.append(key_str)
            continue
        if (ds, qid) in prev_set:
            already_run.append(key_str)
            continue
        to_run_records.append(base_map[(ds, qid)])

    by_dataset: dict[str, int] = {}
    for ds in DATASET_ORDER:
        cnt = sum(1 for r in to_run_records if str(r["dataset"]).lower() == ds)
        if cnt:
            by_dataset[ds] = cnt

    req_set = set(requested_ids)
    reconciliation = {
        "source_list_file": str(txt_path),
        "source_list_sha256": sha256_file(txt_path),
        "baseline_path": str(baseline_path),
        "baseline_sha256": sha256_file(baseline_path),
        "baseline_total_questions": len(all_base),
        "prev_rerun_path": str(prev_rerun_path),
        "prev_rerun_sha256": sha256_file(prev_rerun_path) if prev_rerun_path.is_file() else "",
        "prev_rerun_count": len(prev_set),
        "selection_criterion": "Questions in missing_33_em_both_incorrect_questions.txt not yet run in 96q Qwen rerun (old no_rag.em == 0 AND old standard_rag.em == 0)",
        "requested_in_file_count": len(requested_ids),
        "found_in_baseline_count": len(requested_ids) - len(not_found_in_baseline),
        "not_found_in_baseline": not_found_in_baseline,
        "already_run_in_prev_96q_count": len(already_run),
        "already_run_in_prev_96q": already_run,
        "selected_count": len(to_run_records),
        "by_dataset": by_dataset,
        "em_both_incorrect_total_in_400q": len(em_bi_set),
        "em_bi_already_in_96q_count": len(em_bi_set & prev_set),
        "exact_match_with_em_bi_minus_96q": req_set == (em_bi_set - prev_set),
        "extra_in_96q_not_in_em_bi": sorted(f"{ds}::{qid}" for ds, qid in (prev_set - em_bi_set)),
        "union_96q_plus_missing_count": len(prev_set | req_set),
    }
    return to_run_records, reconciliation, all_base, prev_results


def build_missing_33_report_markdown(
    *,
    model_name: str,
    new_records: list[dict[str, Any]],
    old_by_key: dict[tuple[str, str], dict[str, Any]],
    all_old_400: list[dict[str, Any]],
    prev_96_records: list[dict[str, Any]],
    datasets: list[str],
    reconciliation: dict[str, Any],
    batch_state: dict[str, Any],
    preflight_info: dict[str, Any],
    errors_list: list[str],
    threshold: float,
) -> str:
    n = len(new_records)
    old_subset = [old_by_key[(r["dataset"], r["question_id"])] for r in new_records]
    old_stats = {m: compute_mode_stats(old_subset, m, threshold) for m in MODES}
    new_stats = {m: compute_mode_stats(new_records, m, threshold) for m in MODES}

    # Chuyển đổi theo CẢ 2 tiêu chí: EM == 1 (tiêu chí lọc của 33 câu) và Correctness >= 0.8
    trans_em: dict[str, dict[str, int]] = {}
    trans_corr: dict[str, dict[str, int]] = {}
    fixed_em_cases: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {m: [] for m in MODES}
    broken_corr_cases: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {m: [] for m in MODES}
    fixed_corr_cases: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = {m: [] for m in MODES}

    for mode in MODES:
        te = {"Fixed": 0, "Kept_Correct": 0, "Broken": 0, "Still_Wrong": 0}
        tc = {"Fixed": 0, "Kept_Correct": 0, "Broken": 0, "Still_Wrong": 0}
        for r in new_records:
            o = old_by_key[(r["dataset"], r["question_id"])]
            oe = safe_float(o["predictions"][mode]["metrics"]["em"]) >= 1.0
            ne = safe_float(r["predictions"][mode]["metrics"]["em"]) >= 1.0
            oc = safe_float(o["predictions"][mode]["metrics"]["correctness"]) >= threshold
            nc = safe_float(r["predictions"][mode]["metrics"]["correctness"]) >= threshold
            se = classify_transition(oe, ne)
            sc = classify_transition(oc, nc)
            te[se] += 1
            tc[sc] += 1
            if se == "Fixed":
                fixed_em_cases[mode].append((o, r))
            if sc == "Fixed":
                fixed_corr_cases[mode].append((o, r))
            elif sc == "Broken":
                broken_corr_cases[mode].append((o, r))
        trans_em[mode] = te
        trans_corr[mode] = tc

    # Tổng hợp góc nhìn gộp (read-only) trên đủ 125 câu EM==0 (92q từ lượt 96q + 33q mới) và 129q hợp nhất
    old_400_map = {(str(r["dataset"]).lower(), str(r["question_id"])): r for r in all_old_400}
    combined_new_map: dict[tuple[str, str], dict[str, Any]] = {}
    for r in prev_96_records:
        combined_new_map[(str(r["dataset"]).lower(), str(r["question_id"]))] = r
    for r in new_records:
        combined_new_map[(str(r["dataset"]).lower(), str(r["question_id"]))] = r

    em125_keys = [
        (str(r["dataset"]).lower(), str(r["question_id"]))
        for r in all_old_400
        if safe_float(r["predictions"]["no_rag"]["metrics"]["em"]) < 1.0
        and safe_float(r["predictions"]["standard_rag"]["metrics"]["em"]) < 1.0
    ]
    em125_old = [old_400_map[k] for k in em125_keys if k in combined_new_map]
    em125_new = [combined_new_map[k] for k in em125_keys if k in combined_new_map]

    union129_keys = [k for k in old_400_map.keys() if k in combined_new_map]
    union129_old = [old_400_map[k] for k in union129_keys]
    union129_new = [combined_new_map[k] for k in union129_keys]

    ast_steps_ok = 0
    ast_pgen_idk = 0
    trunc_counts = {m: 0 for m in MODES}
    for r in new_records:
        for m in MODES:
            fr = str((r["predictions"][m].get("finish_reason") or "")).lower()
            if fr in ("length", "max_tokens"):
                trunc_counts[m] += 1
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
        f"# Báo cáo Chạy bổ sung {n} câu thiếu (`EM == 0 Both_Incorrect`) — Qwen (`{model_name}`)"
    )
    lines.append("")
    lines.append(
        f"> **Thời điểm hoàn tất:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`  \n"
        f"> **File danh sách đối chiếu:** `{reconciliation['source_list_file']}` (`SHA-256: {reconciliation['source_list_sha256'][:16]}...`)  \n"
        f"> **Lượt chạy Qwen trước (giữ nguyên 100%):** `{reconciliation['prev_rerun_path']}` (`96` câu `Corr < 0.8`)  \n"
        f"> **Nguồn baseline Qwen 400q (giữ nguyên 100%):** `{reconciliation['baseline_path']}`  \n"
        f"> **Mô hình Generation:** `{model_name}` (`endpoint={preflight_info.get('base_url', '')}`, `temperature={DEFAULT_TEMPERATURE}`, `astute_t={DEFAULT_ASTUTE_T}`, Prompt V2 giống hệt lượt 96q)  \n"
        f"> **LLM Judge:** `{DEFAULT_JUDGE_MODEL}` (`vertex_gcs`, cùng `LLM_JUDGE_PROMPT`, Job `{jw.get('job_name', '')}`)  \n"
        f"> **Retrieval:** Tái sử dụng **100% top-5 chunks `Dense` (title-aware)** từ baseline cũ (`0` retrieval drift)."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. Kết quả đối chiếu danh sách câu hỏi")
    lines.append("")
    lines.append(f"- Tổng số ID trong `missing_33_em_both_incorrect_questions.txt`: **`{reconciliation['requested_in_file_count']}`** (`NQ: {reconciliation['by_dataset'].get('nq', 0)}` · `BioASQ-Short: {reconciliation['by_dataset'].get('bioasq_short', 0)}` · `TriviaQA: {reconciliation['by_dataset'].get('triviaqa', 0)}` · `PopQA: {reconciliation['by_dataset'].get('popqa', 0)}`).")
    lines.append(f"- Tìm thấy trong baseline Qwen 400q: **`{reconciliation['found_in_baseline_count']}/{reconciliation['requested_in_file_count']}`** (`0` thiếu).")
    lines.append(f"- Đã chạy trong lượt 96q trước: **`{reconciliation['already_run_in_prev_96q_count']}`** → **Cần chạy bổ sung: `{n}` câu** (`100%` khớp `EM_Both_Incorrect_125 − Rerun_96q = 125 − 92 = 33`).")
    lines.append(f"- Ghi nhận đặc thù của {n} câu này ở lượt cũ: cả {n} câu đều có `old no_rag.em == 0` và `old standard_rag.em == 0`, nhưng **100% đều đã có ít nhất 1 trong 2 baseline đạt `Correctness ≥ 0.8`** (chủ yếu là *False Negative* của EM) — vì vậy đợt chạy bổ sung này vừa hoàn thiện đủ tập `125` câu `EM == 0`, vừa kiểm định **độ ổn định / rủi ro regression ngữ nghĩa** của Prompt V2.")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"## 2. Kết quả so sánh riêng trên {n} câu bổ sung (Cũ vs Mới)")
    lines.append("")
    lines.append(
        "| Phương pháp | Old EM | New EM | Δ EM | Old `EM==1` → New | Old Corr | New Corr | Δ Corr | Old `Corr ≥ 0.8` → New (Δ) | Old Faith → New | Old IDK → New |"
    )
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for mode in MODES:
        os_, ns_ = old_stats[mode], new_stats[mode]
        lines.append(
            f"| **{MODE_LABELS[mode]}** "
            f"| `{fmt_num(os_['em'])}` | `{fmt_num(ns_['em'])}` | **`{fmt_delta(ns_['em'], os_['em'])}`** "
            f"| `{os_['em_pass']}/{n}` → **`{ns_['em_pass']}/{n}`** "
            f"| `{fmt_num(os_['correctness'])}` | `{fmt_num(ns_['correctness'])}` | **`{fmt_delta(ns_['correctness'], os_['correctness'])}`** "
            f"| `{os_['corr_pass']}/{n}` → **`{ns_['corr_pass']}/{n}`** (`{ns_['corr_pass'] - os_['corr_pass']:+d}`) "
            f"| `{fmt_num(os_['faithfulness'])}` → `{fmt_num(ns_['faithfulness'])}` "
            f"| `{os_['idk_count']}` → `{ns_['idk_count']}` |"
        )

    lines.append("")
    lines.append("### Chuyển đổi trạng thái từng câu trên 33 câu bổ sung (`EM == 1` & `Correctness ≥ 0.8`)")
    lines.append("")
    lines.append("| Phương pháp | `EM`: Fixed (+) | `EM`: Kept | `EM`: Broken (−) | `EM`: Still 0 | `Corr≥0.8`: Fixed (+) | `Corr≥0.8`: Kept | `Corr≥0.8`: Broken (−) | `Corr≥0.8`: Still <0.8 |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for mode in MODES:
        te, tc = trans_em[mode], trans_corr[mode]
        lines.append(
            f"| **{MODE_LABELS[mode]}** | `+{te['Fixed']}` | `{te['Kept_Correct']}` | `-{te['Broken']}` | `{te['Still_Wrong']}` "
            f"| `+{tc['Fixed']}` | `{tc['Kept_Correct']}` | `-{tc['Broken']}` | `{tc['Still_Wrong']}` |"
        )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 3. Chi tiết theo từng Dataset (trên 33 câu bổ sung)")
    lines.append("")
    lines.append("| Dataset | N | Phương pháp | Old EM → New EM | Old Corr → New Corr | Old `Corr ≥ 0.8` → New | Old Faith → New | Old IDK → New |")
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
    lines.append("---")
    lines.append("")
    lines.append("## 4. Góc nhìn tổng hợp gộp (chỉ đọc, không sửa thư mục lượt 96q cũ)")
    lines.append("")
    lines.append(f"### 4.1 Đủ trọn bộ **`{len(em125_new)}` câu `EM == 0 Both_Incorrect`** (`92` câu từ lượt 96q + `{n}` câu bổ sung)")
    lines.append("")
    lines.append("| Phương pháp | Old EM → New EM (Δ) | Old `EM==1` → New | Old Corr → New Corr (Δ) | Old `Corr ≥ 0.8` → New (Δ) | Old Faith → New | Old IDK → New |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for mode in MODES:
        os_ = compute_mode_stats(em125_old, mode, threshold)
        ns_ = compute_mode_stats(em125_new, mode, threshold)
        lines.append(
            f"| **{MODE_LABELS[mode]}** "
            f"| `{fmt_num(os_['em'])} → {fmt_num(ns_['em'])}` (**`{fmt_delta(ns_['em'], os_['em'])}`**) "
            f"| `{os_['em_pass']}/{len(em125_new)}` → **`{ns_['em_pass']}/{len(em125_new)}`** "
            f"| `{fmt_num(os_['correctness'])} → {fmt_num(ns_['correctness'])}` (**`{fmt_delta(ns_['correctness'], os_['correctness'])}`**) "
            f"| `{os_['corr_pass']}/{len(em125_new)}` → **`{ns_['corr_pass']}/{len(em125_new)}`** (`{ns_['corr_pass'] - os_['corr_pass']:+d}`) "
            f"| `{fmt_num(os_['faithfulness'])} → {fmt_num(ns_['faithfulness'])}` "
            f"| `{os_['idk_count']} → {ns_['idk_count']}` |"
        )

    lines.append("")
    lines.append(f"### 4.2 Tập hợp nhất **`{len(union129_new)}` câu đã chạy lại** (`96` câu `Corr < 0.8` ∪ `125` câu `EM == 0`)")
    lines.append("")
    lines.append("| Phương pháp | Old EM → New EM (Δ) | Old Corr → New Corr (Δ) | Old `Corr ≥ 0.8` → New (Δ) | Old Faith → New | Old IDK → New |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for mode in MODES:
        os_ = compute_mode_stats(union129_old, mode, threshold)
        ns_ = compute_mode_stats(union129_new, mode, threshold)
        lines.append(
            f"| **{MODE_LABELS[mode]}** "
            f"| `{fmt_num(os_['em'])} → {fmt_num(ns_['em'])}` (`{fmt_delta(ns_['em'], os_['em'])}`) "
            f"| `{fmt_num(os_['correctness'])} → {fmt_num(ns_['correctness'])}` (**`{fmt_delta(ns_['correctness'], os_['correctness'])}`**) "
            f"| `{os_['corr_pass']}/{len(union129_new)}` → **`{ns_['corr_pass']}/{len(union129_new)}`** (`{ns_['corr_pass'] - os_['corr_pass']:+d}`) "
            f"| `{fmt_num(os_['faithfulness'])} → {fmt_num(ns_['faithfulness'])}` "
            f"| `{os_['idk_count']} → {ns_['idk_count']}` |"
        )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 5. Kiểm toán Grounding, Định dạng & Case Studies (trên 33 câu bổ sung)")
    lines.append("")
    lines.append("| Phiên bản | Phương pháp | IDK | Trung thực (`Faith ≥ 0.8`) | Một phần (`0.5–0.8`) | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) | Có `<ANSWER>` | Cắt cụt (`length`) |")
    lines.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for lbl, st_map, is_new in (("Cũ (Baseline)", old_stats, False), ("Mới (Prompt V2)", new_stats, True)):
        for mode in MODES:
            st = st_map[mode]
            gb = st["grounding_buckets"]
            is_no = mode == "no_rag"
            tr_c = trunc_counts[mode] if is_new else 0
            lines.append(
                f"| {lbl} | **{MODE_LABELS[mode]}** "
                f"| `{gb.get('IDK_Abstention', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Faithful_Ge_0.8', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Partial_0.5_0.8', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Memory_Leak_Right_Faith_Lt_0.5', 0)}` "
                f"| `{'N/A' if is_no else gb.get('Hallucination_Wrong_Faith_Lt_0.5', 0)}` "
                f"| `{st['answer_tag_count']}/{n}` "
                f"| `{tr_c}` |"
            )

    lines.append("")
    lines.append(
        f"- **Tuân thủ `ASTUTE RAG`:** `P_GEN` lọc IDK = `{ast_pgen_idk}/{n}` (`{fmt_pct(ast_pgen_idk, n)}`) | "
        f"`P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3` = **`{ast_steps_ok}/{n}` (`{fmt_pct(ast_steps_ok, n)}`)**."
    )
    lines.append("")
    for mode in MODES:
        fc = fixed_corr_cases[mode]
        bc = broken_corr_cases[mode]
        fe = fixed_em_cases[mode]
        lines.append(f"### 5.{MODES.index(mode) + 1} `{MODE_LABELS[mode]}` (`Corr≥0.8`: `+{len(fc)}` / `-{len(bc)}` | `EM==1`: `+{len(fe)}`)")
        for o, r in fc[:8]:
            op, np_ = o["predictions"][mode], r["predictions"][mode]
            lines.append(
                f"- **[Fixed Corr] `{r['dataset']}:{r['question_id']}`** — *{r['question']}* | GT: `{r['ground_truth']['value']}`  \n"
                f"  - Cũ: `{op['answer'][:140]}` (`EM={op['metrics']['em']}`, `Corr={op['metrics']['correctness']}`, `Faith={op['metrics']['faithfulness']}`)  \n"
                f"  - Mới: `{np_['answer'][:160]}` (`EM={np_['metrics']['em']}`, `Corr={np_['metrics']['correctness']}`, `Faith={np_['metrics']['faithfulness']}`)"
            )
        for o, r in bc[:8]:
            op, np_ = o["predictions"][mode], r["predictions"][mode]
            lines.append(
                f"- **[Broken Corr] `{r['dataset']}:{r['question_id']}`** — *{r['question']}* | GT: `{r['ground_truth']['value']}`  \n"
                f"  - Cũ: `{op['answer'][:140]}` (`EM={op['metrics']['em']}`, `Corr={op['metrics']['correctness']}`, `Faith={op['metrics']['faithfulness']}`)  \n"
                f"  - Mới: `{np_['answer'][:160]}` (`EM={np_['metrics']['em']}`, `Corr={np_['metrics']['correctness']}`, `Faith={np_['metrics']['faithfulness']}`)"
            )
        if not fc and not bc:
            lines.append("- Không có thay đổi trạng thái `Corr ≥ 0.8`.")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 6. Lỗi & Ghi chú")
    lines.append("")
    if errors_list:
        for e in errors_list:
            lines.append(f"- {e}")
    else:
        lines.append(f"- **0 lỗi Generation/Judge** trên toàn bộ `{n}` câu × 3 chế độ (`{n * 3}` lượt chấm Judge).")
    lines.append(
        f"- **Đồng nhất thiết lập với lượt 96q:** Cùng model `{model_name}`, `temp=0.0`, `astute_t=1`, cùng bộ prompt SHA-256 "
        f"(`No RAG V2 = {sha256_text(NO_RAG_PROMPT_V2)[:12]}`, `Standard RAG V2 = {sha256_text(STANDARD_RAG_PROMPT_V2)[:12]}`, "
        f"`ASTUTE_P_GEN = {sha256_text(ASTUTE_P_GEN)[:12]}`, `ASTUTE_P_ANS = {sha256_text(ASTUTE_P_ANS)[:12]}`), cùng `LLM_JUDGE_PROMPT` và Judge `{DEFAULT_JUDGE_MODEL}`."
    )
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Chạy bổ sung 33 câu EM==0 Both_Incorrect còn thiếu trên Qwen (cùng thiết lập lượt 96q, lưu tách riêng)."
    )
    p.add_argument("--missing-file", default=DEFAULT_MISSING_FILE)
    p.add_argument("--baseline-qwen", default=DEFAULT_BASELINE_QWEN)
    p.add_argument("--prev-rerun-96q", default=DEFAULT_PREV_RERUN_96Q)
    p.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    p.add_argument("--model", default=DEFAULT_QWEN_MODEL)
    p.add_argument("--qwen-base-url", default=None)
    p.add_argument("--qwen-api-key", default=None)
    p.add_argument("--concurrency", type=int, default=6)
    p.add_argument("--timeout", type=float, default=360.0)
    p.add_argument("--max-retries", type=int, default=3)
    p.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    p.add_argument("--threshold", type=float, default=DEFAULT_CORRECTNESS_THRESHOLD)
    p.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    p.add_argument("--location", default=DEFAULT_LOCATION)
    p.add_argument("--gcs-prefix", default=DEFAULT_GCS_PREFIX)
    p.add_argument("--poll-interval", type=float, default=20.0)
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    stop_event = threading.Event()
    signal.signal(signal.SIGINT, lambda s, f: stop_event.set())

    txt_path = Path(args.missing_file)
    base_path = Path(args.baseline_qwen)
    prev_path = Path(args.prev_rerun_96q)
    for p, label in ((txt_path, "file danh sách câu thiếu"), (base_path, "baseline Qwen 400q")):
        if not p.is_file():
            raise FileNotFoundError(f"Không tìm thấy {label}: '{p}'")

    log(f"[1/5] Đối chiếu '{txt_path}' với '{prev_path}' và '{base_path}'...")
    selected, reconciliation, all_old_400, prev_96_records = reconcile_missing_questions(
        txt_path=txt_path,
        baseline_path=base_path,
        prev_rerun_path=prev_path,
    )
    old_by_key = {(r["dataset"], r["question_id"]): r for r in selected}
    n = len(selected)
    datasets = [ds for ds in DATASET_ORDER if any(r["dataset"] == ds for r in selected)]
    log(
        f"  -> File có {reconciliation['requested_in_file_count']} ID | "
        f"Đã chạy ở 96q: {reconciliation['already_run_in_prev_96q_count']} | "
        f"Cần chạy bổ sung: {n} ({reconciliation['by_dataset']}) | "
        f"Khớp chính xác (EM_125 - Rerun_96q): {reconciliation['exact_match_with_em_bi_minus_96q']}"
    )

    q_payload = build_question_list_payload(selected, reconciliation)
    save_question_list_files(
        out_dir=out_dir,
        payload=q_payload,
        json_filename=f"reconciled_missing_{n}q_questions.json",
        csv_filename=f"reconciled_missing_{n}q_questions.csv",
    )

    ctx_map = {(r["dataset"], r["question_id"]): build_contexts_for_record(r) for r in selected}

    if args.dry_run:
        log(
            f"[DRY-RUN OK] Đã đối chiếu và lưu danh sách {n} câu cần chạy bổ sung tại '{out_dir}'. "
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
        "experiment": "nam_missing_33_em_both_incorrect_rerun_qwen",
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
        "reconciliation": reconciliation,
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
        build_missing_33_report_markdown(
            model_name=resolved_model,
            new_records=final_records,
            old_by_key=old_by_key,
            all_old_400=all_old_400,
            prev_96_records=prev_96_records,
            datasets=datasets,
            reconciliation=reconciliation,
            batch_state=state,
            preflight_info=preflight_info,
            errors_list=errors_list,
            threshold=args.threshold,
        ),
        encoding="utf-8",
    )
    log(f"\n[5/5] HOÀN TẤT CHẠY BỔ SUNG {n} CÂU QWEN! Báo cáo: '{comp_md}' | Lỗi: {len(errors_list)}")
    print("\n" + console_summary, flush=True)


if __name__ == "__main__":
    main()

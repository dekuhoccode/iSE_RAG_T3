from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

try:
    from eval.analyze_results import (
        DATASET_DISPLAY_NAMES,
        ERROR_TAXONOMY_SPECS,
        _safe_float,
        _safe_optional_float,
        _sanitize_excel_text,
        classify_astute_error,
        is_prediction_correct,
    )
    from eval.metrics import calc_exact_match, normalize_text
except ModuleNotFoundError:
    import sys as _sys

    _parent = str(Path(__file__).resolve().parent.parent)
    if _parent not in _sys.path:
        _sys.path.insert(0, _parent)
    from eval.analyze_results import (
        DATASET_DISPLAY_NAMES,
        ERROR_TAXONOMY_SPECS,
        _safe_float,
        _safe_optional_float,
        _sanitize_excel_text,
        classify_astute_error,
        is_prediction_correct,
    )
    from eval.metrics import calc_exact_match, normalize_text

DEFAULT_DATASETS_ORDER: tuple[str, ...] = ("nq", "bioasq_short", "popqa", "triviaqa")
_IDK_RE = re.compile(r"^\s*(?:i\s+(?:don['\u2019]t|do\s+not)\s+know|unknown|n/?a)\b", flags=re.IGNORECASE)

_HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
_SUB_FILL = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
_SECTION_FILL = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
_BOLD_WHITE = Font(bold=True, color="FFFFFF")
_BOLD_DARK = Font(bold=True, color="1F4E78")
_BOLD = Font(bold=True)
_THIN = Side(style="thin", color="BFBFBF")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _ds_label(ds: str) -> str:
    return DATASET_DISPLAY_NAMES.get(ds.lower(), ds.upper())


def _is_idk(answer: str) -> bool:
    cleaned = (answer or "").strip()
    return (not cleaned) or bool(_IDK_RE.match(cleaned))


def _answers_match_wrong_memory(no_rag_ans: str, pred_ans: str) -> bool:
    n1 = normalize_text(no_rag_ans)
    n2 = normalize_text(pred_ans)
    if not n1 or not n2 or _is_idk(no_rag_ans) or _is_idk(pred_ans):
        return False
    return n1 == n2 or n1 in n2 or n2 in n1


def _load_results_map(path: Path) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, Any]]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    meta = data.get("metadata") or {}
    mapping: dict[tuple[str, str], dict[str, Any]] = {}
    for rec in data.get("results") or []:
        ds = str(rec.get("dataset") or "").strip().lower()
        qid = str(rec.get("question_id") or "").strip()
        if ds and qid:
            mapping[(ds, qid)] = rec
    return meta, mapping


def _mean(values: list[float | None]) -> float | None:
    valid = [float(v) for v in values if v is not None]
    return (sum(valid) / len(valid)) if valid else None


def _fmt(val: float | None, signed: bool = False) -> str:
    if val is None:
        return "N/A"
    return f"{val:+.4f}" if signed else f"{val:.4f}"


def _fmt_pct(num: int, den: int) -> str:
    if den <= 0:
        return "0 (0.0%)"
    return f"{num} ({100.0 * num / den:.1f}%)"


def _transition_label(v2_ok: bool, gold_ok: bool) -> str:
    if (not v2_ok) and gold_ok:
        return "Fixed_by_Gold"
    if v2_ok and gold_ok:
        return "Still_Right"
    if (not v2_ok) and (not gold_ok):
        return "Still_Wrong"
    return "Broken_by_Gold"


def _diagnose_gold_std_failure(
    *,
    no_rag_ans: str,
    no_rag_ok: bool,
    gold_std_ans: str,
    gold_std_em: float,
    gold_std_corr: float,
    gold_std_faith: float | None,
    format_threshold: float = 0.8,
) -> str:
    if gold_std_em < 1.0 and gold_std_corr >= format_threshold:
        return "Format_Mismatch"
    if not no_rag_ok:
        if _answers_match_wrong_memory(no_rag_ans, gold_std_ans):
            return "Parametric_Bias_Matches_Wrong_NoRAG"
        if gold_std_faith is not None and gold_std_faith < 0.5:
            return "Parametric_Conflict_Low_Faithfulness"
        if _is_idk(gold_std_ans):
            return "Abstention_IDK"
        return "Extraction_Or_Reasoning_Fail"
    else:
        if _is_idk(gold_std_ans):
            return "Abstention_IDK_When_NoRAG_Right"
        if gold_std_faith is not None and gold_std_faith < 0.5:
            return "Low_Faithfulness_Broke_NoRAG"
        return "Misread_Gold_Broke_NoRAG"


def analyze_branch_pair(
    branch_name: str,
    v2_path: Path,
    gold_path: Path,
    correctness_threshold: float = 0.8,
) -> dict[str, Any]:
    v2_meta, v2_map = _load_results_map(v2_path)
    gold_meta, gold_map = _load_results_map(gold_path)

    shared_keys = sorted(set(v2_map.keys()) & set(gold_map.keys()))
    if not shared_keys:
        raise ValueError(
            f"Không tìm thấy question_id chung giữa '{v2_path}' và '{gold_path}'."
        )

    datasets_present = [
        ds for ds in DEFAULT_DATASETS_ORDER if any(k[0] == ds for k in shared_keys)
    ] + sorted({k[0] for k in shared_keys if k[0] not in DEFAULT_DATASETS_ORDER})

    rows: list[dict[str, Any]] = []
    no_rag_mismatches = 0

    for ds, qid in shared_keys:
        v2 = v2_map[(ds, qid)]
        gd = gold_map[(ds, qid)]

        v2_ret = v2.get("retrieval") or {}
        gd_ret = gd.get("retrieval") or {}
        v2_p = v2.get("predictions") or {}
        gd_p = gd.get("predictions") or {}

        v2_nr, gd_nr = v2_p.get("no_rag") or {}, gd_p.get("no_rag") or {}
        v2_std, gd_std = v2_p.get("standard_rag") or {}, gd_p.get("standard_rag") or {}
        v2_ast, gd_ast = v2_p.get("astute_rag") or {}, gd_p.get("astute_rag") or {}

        v2_nr_m, gd_nr_m = v2_nr.get("metrics") or {}, gd_nr.get("metrics") or {}
        v2_std_m, gd_std_m = v2_std.get("metrics") or {}, gd_std.get("metrics") or {}
        v2_ast_m, gd_ast_m = v2_ast.get("metrics") or {}, gd_ast.get("metrics") or {}

        if (
            _safe_float(v2_nr_m.get("em")) != _safe_float(gd_nr_m.get("em"))
            or _safe_optional_float(v2_nr_m.get("correctness"))
            != _safe_optional_float(gd_nr_m.get("correctness"))
        ):
            no_rag_mismatches += 1

        nr_em = _safe_float(gd_nr_m.get("em"))
        nr_corr = _safe_float(gd_nr_m.get("correctness"))
        v2_std_em = _safe_float(v2_std_m.get("em"))
        v2_std_corr = _safe_float(v2_std_m.get("correctness"))
        v2_std_faith = _safe_optional_float(v2_std_m.get("faithfulness"))
        gd_std_em = _safe_float(gd_std_m.get("em"))
        gd_std_corr = _safe_float(gd_std_m.get("correctness"))
        gd_std_faith = _safe_optional_float(gd_std_m.get("faithfulness"))
        v2_ast_em = _safe_float(v2_ast_m.get("em"))
        v2_ast_corr = _safe_float(v2_ast_m.get("correctness"))
        v2_ast_faith = _safe_optional_float(v2_ast_m.get("faithfulness"))
        gd_ast_em = _safe_float(gd_ast_m.get("em"))
        gd_ast_corr = _safe_float(gd_ast_m.get("correctness"))
        gd_ast_faith = _safe_optional_float(gd_ast_m.get("faithfulness"))

        v2_hit = bool(v2_ret.get("hit", False))
        v2_prec = _safe_float(v2_ret.get("precision"), 0.0)
        v2_has_gold = bool(v2_ret.get("has_gold_chunk", False))

        trans_std_em = _transition_label(v2_std_em >= 1.0, gd_std_em >= 1.0)
        trans_std_corr = _transition_label(
            v2_std_corr >= correctness_threshold, gd_std_corr >= correctness_threshold
        )
        trans_ast_em = _transition_label(v2_ast_em >= 1.0, gd_ast_em >= 1.0)
        trans_ast_corr = _transition_label(
            v2_ast_corr >= correctness_threshold, gd_ast_corr >= correctness_threshold
        )

        # Error taxonomy (EM-based, exact same classifier as eval/analyze_results.py)
        v2_err_code = None
        if not is_prediction_correct(v2_ast_m, "em", correctness_threshold):
            v2_err_code, _, _ = classify_astute_error(
                no_rag_ok=is_prediction_correct(v2_nr_m, "em", correctness_threshold),
                std_rag_ok=is_prediction_correct(v2_std_m, "em", correctness_threshold),
                astute_em=v2_ast_em,
                astute_correctness=v2_ast_corr,
                astute_faithfulness=v2_ast_faith,
                has_gold_chunk=v2_has_gold,
                retrieval_precision=v2_prec,
                format_threshold=correctness_threshold,
            )

        gd_err_code = None
        if not is_prediction_correct(gd_ast_m, "em", correctness_threshold):
            gd_err_code, _, _ = classify_astute_error(
                no_rag_ok=is_prediction_correct(gd_nr_m, "em", correctness_threshold),
                std_rag_ok=is_prediction_correct(gd_std_m, "em", correctness_threshold),
                astute_em=gd_ast_em,
                astute_correctness=gd_ast_corr,
                astute_faithfulness=gd_ast_faith,
                has_gold_chunk=bool(gd_ret.get("has_gold_chunk", True)),
                retrieval_precision=_safe_float(gd_ret.get("precision"), 1.0),
                format_threshold=correctness_threshold,
            )

        diag_std_em = (
            "Correct"
            if gd_std_em >= 1.0
            else _diagnose_gold_std_failure(
                no_rag_ans=str(gd_nr.get("answer") or ""),
                no_rag_ok=(nr_em >= 1.0),
                gold_std_ans=str(gd_std.get("answer") or ""),
                gold_std_em=gd_std_em,
                gold_std_corr=gd_std_corr,
                gold_std_faith=gd_std_faith,
                format_threshold=correctness_threshold,
            )
        )
        diag_std_corr = (
            "Correct"
            if gd_std_corr >= correctness_threshold
            else _diagnose_gold_std_failure(
                no_rag_ans=str(gd_nr.get("answer") or ""),
                no_rag_ok=(nr_corr >= correctness_threshold),
                gold_std_ans=str(gd_std.get("answer") or ""),
                gold_std_em=gd_std_em,
                gold_std_corr=gd_std_corr,
                gold_std_faith=gd_std_faith,
                format_threshold=correctness_threshold,
            )
        )

        # Also check whether v2's standard_rag matched wrong no_rag vs gold
        rows.append(
            {
                "dataset": ds,
                "question_id": qid,
                "question": str(gd.get("question") or ""),
                "ground_truth": str((gd.get("ground_truth") or {}).get("value") or ""),
                "is_yesno": bool(gd_ret.get("is_yesno", False)),
                "has_literal_answer": bool(gd_ret.get("has_literal_answer", False)),
                "gold_chunks_count": len(gd_ret.get("chunks") or []),
                "gold_pool_size": int(gd_ret.get("gold_pool_size", len(gd_ret.get("chunks") or []))),
                "selection_strategy": str(gd_ret.get("selection_strategy") or ""),
                "v2_hit": v2_hit,
                "v2_precision": v2_prec,
                "v2_has_gold_chunk": v2_has_gold,
                "no_rag_ans": str(gd_nr.get("answer") or ""),
                "no_rag_em": nr_em,
                "no_rag_corr": nr_corr,
                "v2_std_ans": str(v2_std.get("answer") or ""),
                "v2_std_em": v2_std_em,
                "v2_std_corr": v2_std_corr,
                "v2_std_faith": v2_std_faith,
                "gold_std_ans": str(gd_std.get("answer") or ""),
                "gold_std_em": gd_std_em,
                "gold_std_corr": gd_std_corr,
                "gold_std_faith": gd_std_faith,
                "v2_ast_ans": str(v2_ast.get("answer") or ""),
                "v2_ast_em": v2_ast_em,
                "v2_ast_corr": v2_ast_corr,
                "v2_ast_faith": v2_ast_faith,
                "gold_ast_ans": str(gd_ast.get("answer") or ""),
                "gold_ast_em": gd_ast_em,
                "gold_ast_corr": gd_ast_corr,
                "gold_ast_faith": gd_ast_faith,
                "trans_std_em": trans_std_em,
                "trans_std_corr": trans_std_corr,
                "trans_ast_em": trans_ast_em,
                "trans_ast_corr": trans_ast_corr,
                "diag_std_em": diag_std_em,
                "diag_std_corr": diag_std_corr,
                "v2_err_code": v2_err_code or "Correct",
                "gold_err_code": gd_err_code or "Correct",
                "gold_std_matches_wrong_norag_em": (
                    (nr_em < 1.0)
                    and (gd_std_em < 1.0)
                    and _answers_match_wrong_memory(
                        str(gd_nr.get("answer") or ""), str(gd_std.get("answer") or "")
                    )
                ),
            }
        )

    def _agg(subset: list[dict[str, Any]], label: str) -> dict[str, Any]:
        return {
            "label": label,
            "n": len(subset),
            "no_rag_em": _mean([r["no_rag_em"] for r in subset]),
            "no_rag_corr": _mean([r["no_rag_corr"] for r in subset]),
            "v2_std_em": _mean([r["v2_std_em"] for r in subset]),
            "gold_std_em": _mean([r["gold_std_em"] for r in subset]),
            "v2_std_corr": _mean([r["v2_std_corr"] for r in subset]),
            "gold_std_corr": _mean([r["gold_std_corr"] for r in subset]),
            "v2_std_faith": _mean([r["v2_std_faith"] for r in subset]),
            "gold_std_faith": _mean([r["gold_std_faith"] for r in subset]),
            "v2_ast_em": _mean([r["v2_ast_em"] for r in subset]),
            "gold_ast_em": _mean([r["gold_ast_em"] for r in subset]),
            "v2_ast_corr": _mean([r["v2_ast_corr"] for r in subset]),
            "gold_ast_corr": _mean([r["gold_ast_corr"] for r in subset]),
            "v2_ast_faith": _mean([r["v2_ast_faith"] for r in subset]),
            "gold_ast_faith": _mean([r["gold_ast_faith"] for r in subset]),
            "v2_precision": _mean([r["v2_precision"] for r in subset]),
        }

    summary_rows: list[dict[str, Any]] = []
    for ds in datasets_present:
        summary_rows.append(_agg([r for r in rows if r["dataset"] == ds], _ds_label(ds)))
    macro: dict[str, Any] = {"label": "Macro-Avg (4 ds)", "n": len(rows)}
    for k in summary_rows[0]:
        if k in ("label", "n"):
            continue
        macro[k] = _mean([sr[k] for sr in summary_rows])
    summary_rows.append(macro)
    summary_rows.append(_agg(rows, f"Micro-Avg ({len(rows)}q)"))

    # Transition & Noise vs Conflict breakdown (for both EM and Correctness >= threshold)
    diagnostics: dict[str, Any] = {}
    for metric_key, trans_field, diag_field, nr_ok_fn, v2_std_ok_fn, gd_std_ok_fn in (
        (
            "em",
            "trans_std_em",
            "diag_std_em",
            lambda r: r["no_rag_em"] >= 1.0,
            lambda r: r["v2_std_em"] >= 1.0,
            lambda r: r["gold_std_em"] >= 1.0,
        ),
        (
            "correctness",
            "trans_std_corr",
            "diag_std_corr",
            lambda r: r["no_rag_corr"] >= correctness_threshold,
            lambda r: r["v2_std_corr"] >= correctness_threshold,
            lambda r: r["gold_std_corr"] >= correctness_threshold,
        ),
    ):
        trans_counts = Counter(r[trans_field] for r in rows)
        diag_counts = Counter(r[diag_field] for r in rows)
        v2_wrong = [r for r in rows if not v2_std_ok_fn(r)]
        fixed_among_v2_wrong = sum(1 for r in v2_wrong if gd_std_ok_fn(r))
        still_wrong_among_v2_wrong = len(v2_wrong) - fixed_among_v2_wrong

        # Subsets by v2 retrieval quality
        by_ret_bucket: dict[str, dict[str, int]] = {}
        for b_label, cond in (
            ("v2_miss (hit=False)", lambda r: not r["v2_hit"]),
            ("v2_noisy (hit=True, prec<1)", lambda r: r["v2_hit"] and r["v2_precision"] < 1.0),
            ("v2_clean (prec==1.0)", lambda r: r["v2_precision"] >= 1.0 - 1e-9),
        ):
            sub = [r for r in rows if cond(r)]
            by_ret_bucket[b_label] = {
                "n": len(sub),
                "v2_ok": sum(1 for r in sub if v2_std_ok_fn(r)),
                "gold_ok": sum(1 for r in sub if gd_std_ok_fn(r)),
                "fixed": sum(1 for r in sub if r[trans_field] == "Fixed_by_Gold"),
                "broken": sum(1 for r in sub if r[trans_field] == "Broken_by_Gold"),
            }

        nr_wrong = [r for r in rows if not nr_ok_fn(r)]
        nr_right = [r for r in rows if nr_ok_fn(r)]

        diagnostics[metric_key] = {
            "transition_std": dict(trans_counts),
            "v2_std_wrong_total": len(v2_wrong),
            "fixed_among_v2_wrong": fixed_among_v2_wrong,
            "still_wrong_among_v2_wrong": still_wrong_among_v2_wrong,
            "by_v2_retrieval_bucket": by_ret_bucket,
            "no_rag_wrong_total": len(nr_wrong),
            "no_rag_wrong_gold_std_ok": sum(1 for r in nr_wrong if gd_std_ok_fn(r)),
            "no_rag_wrong_gold_std_fail_diag": dict(
                Counter(r[diag_field] for r in nr_wrong if not gd_std_ok_fn(r))
            ),
            "no_rag_right_total": len(nr_right),
            "no_rag_right_gold_std_ok": sum(1 for r in nr_right if gd_std_ok_fn(r)),
            "no_rag_right_gold_std_fail_diag": dict(
                Counter(r[diag_field] for r in nr_right if not gd_std_ok_fn(r))
            ),
            "gold_std_all_diag": dict(diag_counts),
            "transition_ast": dict(
                Counter(r["trans_ast_em" if metric_key == "em" else "trans_ast_corr"] for r in rows)
            ),
        }

    err_v2 = Counter(r["v2_err_code"] for r in rows)
    err_gold = Counter(r["gold_err_code"] for r in rows)

    return {
        "branch": branch_name,
        "v2_model": str(v2_meta.get("model") or ""),
        "gold_model": str(gold_meta.get("model") or ""),
        "judge_model": str(gold_meta.get("judge_model") or v2_meta.get("judge_model") or ""),
        "n_shared": len(rows),
        "no_rag_mismatches": no_rag_mismatches,
        "datasets": datasets_present,
        "summary_rows": summary_rows,
        "diagnostics": diagnostics,
        "error_taxonomy_v2": dict(err_v2),
        "error_taxonomy_gold": dict(err_gold),
        "rows": rows,
    }


def _style_header_row(ws, row_idx: int, headers: list[str], fill=None) -> None:
    for col, text in enumerate(headers, start=1):
        cell = ws.cell(row=row_idx, column=col, value=text)
        cell.font = _BOLD_WHITE
        cell.fill = fill or _HEADER_FILL
        cell.alignment = _CENTER
        cell.border = _BORDER


def _autofit(ws, max_width: int = 44) -> None:
    for col_cells in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            val = cell.value
            if val is None:
                continue
            s = f"{val:.4f}" if isinstance(val, float) else str(val)
            first_line = s.split("\n")[0]
            max_len = max(max_len, len(first_line))
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), max_width)


def export_comparison_excel(results_by_branch: list[dict[str, Any]], output_path: Path) -> Path:
    wb = Workbook()

    # Sheet 1: Overall_Paired_Summary
    ws1 = wb.active
    ws1.title = "Overall_Paired_Summary"
    r_idx = 1
    for res in results_by_branch:
        title_cell = ws1.cell(
            row=r_idx,
            column=1,
            value=(
                f"BRANCH: {res['branch'].upper()} ({res['gold_model']}) | "
                f"Judge: {res['judge_model']} | Paired N={res['n_shared']} | "
                f"No-RAG parity mismatches: {res['no_rag_mismatches']}"
            ),
        )
        ws1.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=15)
        title_cell.font = _BOLD_DARK
        title_cell.fill = _SECTION_FILL
        title_cell.alignment = _LEFT
        r_idx += 1

        headers = [
            "Dataset",
            "N",
            "v2 Prec",
            "NoRAG EM",
            "NoRAG Corr",
            "Std v2 EM",
            "Std Gold EM",
            "ΔNoise Std EM",
            "Std v2 Corr",
            "Std Gold Corr",
            "ΔNoise Std Corr",
            "Std Gold Faith",
            "AST v2 EM",
            "AST Gold EM",
            "ΔNoise AST EM",
        ]
        _style_header_row(ws1, r_idx, headers)
        r_idx += 1

        for sr in res["summary_rows"]:
            d_std_em = (sr["gold_std_em"] - sr["v2_std_em"]) if (sr["gold_std_em"] is not None and sr["v2_std_em"] is not None) else None
            d_std_corr = (sr["gold_std_corr"] - sr["v2_std_corr"]) if (sr["gold_std_corr"] is not None and sr["v2_std_corr"] is not None) else None
            d_ast_em = (sr["gold_ast_em"] - sr["v2_ast_em"]) if (sr["gold_ast_em"] is not None and sr["v2_ast_em"] is not None) else None
            vals = [
                sr["label"],
                sr["n"],
                sr["v2_precision"],
                sr["no_rag_em"],
                sr["no_rag_corr"],
                sr["v2_std_em"],
                sr["gold_std_em"],
                d_std_em,
                sr["v2_std_corr"],
                sr["gold_std_corr"],
                d_std_corr,
                sr["gold_std_faith"],
                sr["v2_ast_em"],
                sr["gold_ast_em"],
                d_ast_em,
            ]
            for c_i, v in enumerate(vals, start=1):
                cell = ws1.cell(row=r_idx, column=c_i, value=round(v, 4) if isinstance(v, float) else v)
                cell.border = _BORDER
                cell.alignment = _LEFT if c_i == 1 else _CENTER
                if isinstance(v, float):
                    cell.number_format = "+0.0000;-0.0000;0.0000" if c_i in (8, 11, 15) else "0.0000"
                if "Avg" in sr["label"]:
                    cell.font = _BOLD
            r_idx += 1
        r_idx += 1
    _autofit(ws1)

    # Sheet 2: Noise_vs_Conflict
    ws2 = wb.create_sheet(title="Noise_vs_Conflict")
    r_idx = 1
    for res in results_by_branch:
        hdr = ws2.cell(row=r_idx, column=1, value=f"NOISE vs CONFLICT — {res['branch'].upper()} ({res['gold_model']}, N={res['n_shared']})")
        ws2.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=6)
        hdr.font = _BOLD_DARK
        hdr.fill = _SECTION_FILL
        r_idx += 1

        for metric_key in ("em", "correctness"):
            diag = res["diagnostics"][metric_key]
            _style_header_row(
                ws2,
                r_idx,
                [f"Metric: {metric_key.upper()}", "Count", "% of Base", "Base N", "Meaning", ""],
                fill=_SUB_FILL,
            )
            r_idx += 1

            entries = [
                ("Std v2 WRONG total", diag["v2_std_wrong_total"], res["n_shared"], "Baseline Naive RAG failures"),
                ("  → Fixed by Gold (Retrieval Noise)", diag["fixed_among_v2_wrong"], diag["v2_std_wrong_total"], "Cured simply by removing distractors & restoring gold docs"),
                ("  → Still WRONG on Gold", diag["still_wrong_among_v2_wrong"], diag["v2_std_wrong_total"], "Persists even with 100% golden context"),
                ("Std Broken by Gold (Regression)", diag["transition_std"].get("Broken_by_Gold", 0), res["n_shared"], "Right on v2 but wrong on Gold"),
                ("NoRAG WRONG total", diag["no_rag_wrong_total"], res["n_shared"], "Internal memory wrong"),
                ("  → Std Gold OVERRODE memory (Correct)", diag["no_rag_wrong_gold_std_ok"], diag["no_rag_wrong_total"], "Successfully trusted gold doc over wrong memory"),
            ]
            for k, v in sorted(diag["no_rag_wrong_gold_std_fail_diag"].items(), key=lambda kv: -kv[1]):
                entries.append((f"  → Still fail: {k}", v, diag["no_rag_wrong_total"], "Failure subtype when NoRAG wrong & Gold context"))
            entries.append(("NoRAG RIGHT total", diag["no_rag_right_total"], res["n_shared"], "Internal memory right"))
            entries.append(("  → Std Gold KEPT right", diag["no_rag_right_gold_std_ok"], diag["no_rag_right_total"], "Both memory & gold agree / stayed correct"))
            for k, v in sorted(diag["no_rag_right_gold_std_fail_diag"].items(), key=lambda kv: -kv[1]):
                entries.append((f"  → Broke: {k}", v, diag["no_rag_right_total"], "Failure subtype when NoRAG right & Gold context"))

            for label, cnt, base, meaning in entries:
                pct = (100.0 * cnt / base) if base > 0 else 0.0
                row_vals = [label, cnt, f"{pct:.1f}%", base, meaning, ""]
                for c_i, val in enumerate(row_vals, start=1):
                    cell = ws2.cell(row=r_idx, column=c_i, value=val)
                    cell.border = _BORDER
                    cell.alignment = _LEFT if c_i in (1, 5) else _CENTER
                r_idx += 1

            # Retrieval bucket sub-table
            _style_header_row(ws2, r_idx, ["v2 Retrieval Bucket", "N", "Std v2 OK", "Std Gold OK", "Fixed_by_Gold", "Broken_by_Gold"], fill=_SUB_FILL)
            r_idx += 1
            for b_label, b_stats in diag["by_v2_retrieval_bucket"].items():
                for c_i, val in enumerate(
                    [b_label, b_stats["n"], b_stats["v2_ok"], b_stats["gold_ok"], b_stats["fixed"], b_stats["broken"]],
                    start=1,
                ):
                    cell = ws2.cell(row=r_idx, column=c_i, value=val)
                    cell.border = _BORDER
                    cell.alignment = _LEFT if c_i == 1 else _CENTER
                r_idx += 1
            r_idx += 1

        # ASTUTE Error Taxonomy shift (EM)
        _style_header_row(ws2, r_idx, ["ASTUTE Error Taxonomy (EM, 326q)", "v2 (Dense Top-5)", "Gold (Oracle Top-5)", "Delta", "", ""], fill=_SUB_FILL)
        r_idx += 1
        all_codes = [spec[0] for spec in ERROR_TAXONOMY_SPECS] + ["Correct"]
        for code in all_codes:
            c_v2 = res["error_taxonomy_v2"].get(code, 0)
            c_gd = res["error_taxonomy_gold"].get(code, 0)
            for c_i, val in enumerate([code, c_v2, c_gd, c_gd - c_v2, "", ""], start=1):
                cell = ws2.cell(row=r_idx, column=c_i, value=val)
                cell.border = _BORDER
                cell.alignment = _LEFT if c_i == 1 else _CENTER
            r_idx += 1
        r_idx += 2
    _autofit(ws2, max_width=52)

    # Sheet 3+: Per-question paired logs
    log_headers = [
        "dataset", "question_id", "question", "ground_truth", "is_yesno",
        "gold_chunks", "gold_pool", "strategy", "v2_hit", "v2_precision",
        "no_rag_ans", "no_rag_em", "no_rag_corr",
        "v2_std_ans", "v2_std_em", "v2_std_corr", "v2_std_faith",
        "gold_std_ans", "gold_std_em", "gold_std_corr", "gold_std_faith",
        "trans_std_em", "trans_std_corr", "diag_std_em", "diag_std_corr",
        "v2_ast_ans", "v2_ast_em", "gold_ast_ans", "gold_ast_em",
        "v2_err_code", "gold_err_code",
    ]
    for res in results_by_branch:
        ws = wb.create_sheet(title=f"Paired_Log_{res['branch'].capitalize()}"[:31])
        _style_header_row(ws, 1, log_headers)
        for idx, row in enumerate(res["rows"], start=2):
            for c_i, key in enumerate(log_headers, start=1):
                val = row.get(key)
                if isinstance(val, str):
                    val = _sanitize_excel_text(val, max_chars=4000)
                cell = ws.cell(row=idx, column=c_i, value=val)
                cell.border = _BORDER
                cell.alignment = _LEFT if key in ("question", "ground_truth", "no_rag_ans", "v2_std_ans", "gold_std_ans", "v2_ast_ans", "gold_ast_ans") else _CENTER
        _autofit(ws, max_width=36)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def build_markdown_report(results_by_branch: list[dict[str, Any]]) -> str:
    lines: list[str] = [
        "# Phân tích Paired Comparison: Oracle Golden Context vs Dense Top-5 (v2)",
        "",
        "Tất cả phép so sánh được tính trên **cùng một tập 326 câu hỏi có `TargetDocIds`** (`nq`: 70, `bioasq_short`: 100, `popqa`: 65, `triviaqa`: 91). ",
        "`no_rag` và `astute_rag.internal_passage` (`astute_gen`) được tái sử dụng 100% từ `outputs_wiki18_v2` để khóa cố định kiến thức nội tại. Đã bỏ `answer_refinement`.",
        "",
    ]

    for res in results_by_branch:
        lines.extend([
            f"## Nhánh {res['branch'].upper()} (`{res['gold_model']}` | Judge: `{res['judge_model']}` | N={res['n_shared']})",
            f"- **Kiểm tra khớp `no_rag` (parity check)**: `{res['no_rag_mismatches']}` sai khác / {res['n_shared']} câu.",
            "",
            "### 1. Bảng tổng hợp Paired Metrics",
            "",
            "| Dataset | N | v2 Prec | NoRAG EM | Std v2 EM | Std Gold EM | ΔNoise Std EM | Std v2 Corr | Std Gold Corr | ΔNoise Std Corr | Std v2 Faith | Std Gold Faith | AST v2 EM | AST Gold EM | ΔNoise AST EM |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ])
        for sr in res["summary_rows"]:
            d_se = (sr["gold_std_em"] - sr["v2_std_em"]) if (sr["gold_std_em"] is not None and sr["v2_std_em"] is not None) else None
            d_sc = (sr["gold_std_corr"] - sr["v2_std_corr"]) if (sr["gold_std_corr"] is not None and sr["v2_std_corr"] is not None) else None
            d_ae = (sr["gold_ast_em"] - sr["v2_ast_em"]) if (sr["gold_ast_em"] is not None and sr["v2_ast_em"] is not None) else None
            lines.append(
                f"| **{sr['label']}** | {sr['n']} | {_fmt(sr['v2_precision'])} | {_fmt(sr['no_rag_em'])} "
                f"| {_fmt(sr['v2_std_em'])} | {_fmt(sr['gold_std_em'])} | **{_fmt(d_se, True)}** "
                f"| {_fmt(sr['v2_std_corr'])} | {_fmt(sr['gold_std_corr'])} | **{_fmt(d_sc, True)}** "
                f"| {_fmt(sr['v2_std_faith'])} | {_fmt(sr['gold_std_faith'])} "
                f"| {_fmt(sr['v2_ast_em'])} | {_fmt(sr['gold_ast_em'])} | **{_fmt(d_ae, True)}** |"
            )

        for metric_key in ("em", "correctness"):
            diag = res["diagnostics"][metric_key]
            title_m = "Exact Match (EM)" if metric_key == "em" else "Judge Correctness ≥ 0.8"
            lines.extend([
                "",
                f"### 2. Chẩn đoán Nhiễu truy xuất vs Xung đột tri thức — `{title_m}`",
                f"- **Standard RAG sai ở v2 (Dense Top-5)**: `{diag['v2_std_wrong_total']}/{res['n_shared']}`",
                f"  - **Sửa đúng nhờ thay bằng Golden Context** (*nhiễu/miss truy xuất thuần*): **`{_fmt_pct(diag['fixed_among_v2_wrong'], diag['v2_std_wrong_total'])}`**",
                f"  - **Vẫn sai ngay cả khi 100% context là Golden Doc**: **`{_fmt_pct(diag['still_wrong_among_v2_wrong'], diag['v2_std_wrong_total'])}`**",
                f"- **Regression (`Broken_by_Gold`)**: `{diag['transition_std'].get('Broken_by_Gold', 0)}` câu",
                f"- **Khi `No RAG` SAI ({diag['no_rag_wrong_total']} câu)**: `Std Gold` ghi đè thành công `{_fmt_pct(diag['no_rag_wrong_gold_std_ok'], diag['no_rag_wrong_total'])}`.",
            ])
            for k, v in sorted(diag["no_rag_wrong_gold_std_fail_diag"].items(), key=lambda kv: -kv[1]):
                lines.append(f"  - `{k}`: {_fmt_pct(v, diag['no_rag_wrong_total'])}")
            lines.append(
                f"- **Khi `No RAG` ĐÚNG ({diag['no_rag_right_total']} câu)**: `Std Gold` giữ đúng `{_fmt_pct(diag['no_rag_right_gold_std_ok'], diag['no_rag_right_total'])}`."
            )
            for k, v in sorted(diag["no_rag_right_gold_std_fail_diag"].items(), key=lambda kv: -kv[1]):
                lines.append(f"  - `{k}`: {_fmt_pct(v, diag['no_rag_right_total'])}")

            lines.extend([
                "",
                f"| Nhóm chất lượng retrieval v2 ({metric_key}) | N | Std v2 OK | Std Gold OK | Fixed_by_Gold | Broken_by_Gold |",
                "|---|---:|---:|---:|---:|---:|",
            ])
            for b_label, b_stats in diag["by_v2_retrieval_bucket"].items():
                lines.append(
                    f"| `{b_label}` | {b_stats['n']} | {b_stats['v2_ok']} | {b_stats['gold_ok']} | {b_stats['fixed']} | {b_stats['broken']} |"
                )

        lines.extend([
            "",
            "### 3. Dịch chuyển phân loại lỗi ASTUTE RAG (EM, 326 câu)",
            "",
            "| Mã lỗi | v2 (Dense Top-5) | Gold (Oracle Top-5) | Chênh lệch |",
            "|---|---:|---:|---:|",
        ])
        for code in [spec[0] for spec in ERROR_TAXONOMY_SPECS] + ["Correct"]:
            c_v2 = res["error_taxonomy_v2"].get(code, 0)
            c_gd = res["error_taxonomy_gold"].get(code, 0)
            lines.append(f"| `{code}` | {c_v2} | {c_gd} | {c_gd - c_v2:+d} |")
        lines.append("")

    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="So sánh paired giữa outputs_wiki18_v2 (Dense Top-5) và outputs_wiki18_gold (Oracle Gold Top-5)."
    )
    parser.add_argument("--v2-gemini", default="outputs_wiki18_v2/gemini_batch/fullresult.json")
    parser.add_argument("--gold-gemini", default="outputs_wiki18_gold/gemini_batch/fullresult.json")
    parser.add_argument("--v2-qwen", default="outputs_wiki18_v2/qwen/fullresult.json")
    parser.add_argument("--gold-qwen", default="outputs_wiki18_gold/qwen/fullresult.json")
    parser.add_argument("--out-excel", default="outputs_wiki18_gold/paired_comparison_gold_vs_v2.xlsx")
    parser.add_argument("--out-md", default="outputs_wiki18_gold/GOLD_VS_BASELINE_ANALYSIS.md")
    parser.add_argument("--threshold", type=float, default=0.8)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    pairs = [
        ("gemini", Path(args.v2_gemini), Path(args.gold_gemini)),
        ("qwen", Path(args.v2_qwen), Path(args.gold_qwen)),
    ]
    results_by_branch: list[dict[str, Any]] = []
    for b_name, v2_p, gold_p in pairs:
        if v2_p.is_file() and gold_p.is_file():
            results_by_branch.append(
                analyze_branch_pair(b_name, v2_p, gold_p, correctness_threshold=args.threshold)
            )
    if not results_by_branch:
        raise FileNotFoundError("Không tìm thấy cặp file fullresult.json nào để so sánh.")

    excel_path = export_comparison_excel(results_by_branch, Path(args.out_excel))
    md_text = build_markdown_report(results_by_branch)
    md_path = Path(args.out_md)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(md_text, encoding="utf-8")

    print(f"Đã xuất Excel: {excel_path}")
    print(f"Đã xuất Markdown: {md_path}")
    print("\n" + md_text)


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

DATASETS_ORDER: tuple[tuple[str, str], ...] = (
    ("nq", "NQ (70q)"),
    ("bioasq_short", "BioASQ-Short (100q)"),
    ("popqa", "PopQA (65q)"),
    ("triviaqa", "TriviaQA (91q)"),
)
MODES_ORDER: tuple[tuple[str, str], ...] = (
    ("no_rag", "No RAG"),
    ("standard_rag", "Standard RAG"),
    ("astute_rag", "ASTUTE RAG"),
)
METRICS_ORDER: tuple[tuple[str, str], ...] = (
    ("em", "EM"),
    ("faithfulness", "Faithfulness"),
    ("correctness", "Correctness"),
)

# Palette
_BANNER_GEMINI = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
_BANNER_QWEN = PatternFill(start_color="375623", end_color="375623", fill_type="solid")
_FILL_V2_TOP = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
_FILL_V2_SUB = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
_FILL_GOLD_TOP = PatternFill(start_color="548235", end_color="548235", fill_type="solid")
_FILL_GOLD_SUB = PatternFill(start_color="70AD47", end_color="70AD47", fill_type="solid")
_FILL_DELTA_TOP = PatternFill(start_color="833C0C", end_color="833C0C", fill_type="solid")
_FILL_DELTA_SUB = PatternFill(start_color="C65911", end_color="C65911", fill_type="solid")
_FILL_OVERALL = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
_FILL_POS = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
_FILL_NEG = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
_FILL_NEUTRAL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
_FILL_COMPACT_TOP = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
_FILL_COMPACT_SUB = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")

_FONT_BANNER = Font(bold=True, color="FFFFFF", size=12)
_FONT_HDR = Font(bold=True, color="FFFFFF", size=10)
_FONT_ROW_LABEL = Font(bold=True, color="000000", size=10)
_FONT_DATA = Font(color="000000", size=10)
_FONT_DATA_BOLD = Font(bold=True, color="000000", size=10)
_FONT_POS = Font(bold=True, color="1E6B34", size=10)
_FONT_NEG = Font(bold=True, color="9C0006", size=10)
_FONT_NOTE = Font(italic=True, color="595959", size=9)

_THIN = Side(style="thin", color="BFBFBF")
_MED_DARK = Side(style="medium", color="808080")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_BORDER_OUTER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_MED_DARK)

_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _mean_optional(values: list[float | None]) -> float | None:
    valid = [float(v) for v in values if v is not None]
    return (sum(valid) / len(valid)) if valid else None


def _load_map(path: Path) -> tuple[dict[str, Any], dict[tuple[str, str], dict[str, Any]]]:
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file: '{path}'")
    data = json.loads(path.read_text(encoding="utf-8"))
    meta = data.get("metadata") or {}
    mapping: dict[tuple[str, str], dict[str, Any]] = {}
    for rec in data.get("results") or []:
        ds = str(rec.get("dataset") or "").strip().lower()
        qid = str(rec.get("question_id") or "").strip()
        if ds and qid:
            mapping[(ds, qid)] = rec
    return meta, mapping


def _compute_metrics_block(
    records_by_key: dict[tuple[str, str], dict[str, Any]],
    shared_keys: list[tuple[str, str]],
) -> dict[str, dict[str, dict[str, float | None]]]:
    """Trả về dict[group_key][mode_key][metric_key] cho 4 dataset + overall_macro + overall_micro."""
    out: dict[str, dict[str, dict[str, float | None]]] = {}
    for ds_key, _ in DATASETS_ORDER:
        ds_keys = [k for k in shared_keys if k[0] == ds_key]
        out[ds_key] = {}
        for mode_key, _ in MODES_ORDER:
            out[ds_key][mode_key] = {}
            for metric_key, _ in METRICS_ORDER:
                vals = [
                    (records_by_key[k].get("predictions") or {})
                    .get(mode_key, {})
                    .get("metrics", {})
                    .get(metric_key)
                    for k in ds_keys
                ]
                out[ds_key][mode_key][metric_key] = _mean_optional(vals)

    # Overall Macro (average of 4 dataset means)
    out["overall_macro"] = {}
    for mode_key, _ in MODES_ORDER:
        out["overall_macro"][mode_key] = {}
        for metric_key, _ in METRICS_ORDER:
            ds_means = [out[ds_key][mode_key][metric_key] for ds_key, _ in DATASETS_ORDER]
            out["overall_macro"][mode_key][metric_key] = _mean_optional(ds_means)

    # Overall Micro (average over all 326 questions)
    out["overall_micro"] = {}
    for mode_key, _ in MODES_ORDER:
        out["overall_micro"][mode_key] = {}
        for metric_key, _ in METRICS_ORDER:
            vals = [
                (records_by_key[k].get("predictions") or {})
                .get(mode_key, {})
                .get("metrics", {})
                .get(metric_key)
                for k in shared_keys
            ]
            out["overall_micro"][mode_key][metric_key] = _mean_optional(vals)

    return out


def _compute_delta_block(
    v2_block: dict[str, dict[str, dict[str, float | None]]],
    gold_block: dict[str, dict[str, dict[str, float | None]]],
) -> dict[str, dict[str, dict[str, float | None]]]:
    delta: dict[str, dict[str, dict[str, float | None]]] = {}
    for group_key in v2_block:
        delta[group_key] = {}
        for mode_key, _ in MODES_ORDER:
            delta[group_key][mode_key] = {}
            for metric_key, _ in METRICS_ORDER:
                a = v2_block[group_key][mode_key][metric_key]
                b = gold_block[group_key][mode_key][metric_key]
                delta[group_key][mode_key][metric_key] = (
                    (float(b) - float(a)) if (a is not None and b is not None) else None
                )
    return delta


def load_model_comparison(
    branch_label: str,
    v2_path: Path,
    gold_path: Path,
) -> dict[str, Any]:
    v2_meta, v2_map = _load_map(v2_path)
    gold_meta, gold_map = _load_map(gold_path)

    shared_keys = sorted(set(v2_map.keys()) & set(gold_map.keys()))
    if len(shared_keys) != 326:
        raise ValueError(
            f"[{branch_label}] Kỳ vọng đúng 326 câu chung giữa '{v2_path}' và '{gold_path}', "
            f"nhưng tìm thấy {len(shared_keys)}."
        )

    v2_block = _compute_metrics_block(v2_map, shared_keys)
    gold_block = _compute_metrics_block(gold_map, shared_keys)
    delta_block = _compute_delta_block(v2_block, gold_block)

    # Verify exact no_rag parity across all 326 shared questions
    for m_key in ("em", "correctness"):
        d_macro = delta_block["overall_macro"]["no_rag"][m_key]
        d_micro = delta_block["overall_micro"]["no_rag"][m_key]
        if (d_macro is not None and abs(d_macro) > 1e-9) or (
            d_micro is not None and abs(d_micro) > 1e-9
        ):
            raise ValueError(
                f"[{branch_label}] No RAG parity mismatch on {m_key}: "
                f"macro_delta={d_macro}, micro_delta={d_micro}"
            )

    return {
        "branch": branch_label,
        "model": str(gold_meta.get("model") or v2_meta.get("model") or ""),
        "judge_model": str(gold_meta.get("judge_model") or v2_meta.get("judge_model") or ""),
        "n_shared": len(shared_keys),
        "v2": v2_block,
        "gold": gold_block,
        "delta": delta_block,
    }


def _groups_with_labels(n_shared: int) -> list[tuple[str, str]]:
    return list(DATASETS_ORDER) + [
        ("overall_macro", "Overall Macro (4 ds)"),
        ("overall_micro", f"Overall Micro ({n_shared}q)"),
    ]


def _write_two_tier_block(
    ws,
    start_row: int,
    block_title: str,
    block_data: dict[str, dict[str, dict[str, float | None]]],
    n_shared: int,
    top_fill: PatternFill,
    sub_fill: PatternFill,
    is_delta: bool = False,
) -> int:
    groups = _groups_with_labels(n_shared)
    total_cols = 1 + len(groups) * len(METRICS_ORDER)

    # Block subtitle banner
    ws.merge_cells(start_row=start_row, start_column=1, end_row=start_row, end_column=total_cols)
    t_cell = ws.cell(row=start_row, column=1, value=block_title)
    t_cell.font = Font(bold=True, color="1F1F1F", size=10)
    t_cell.fill = PatternFill(start_color="E7E6E6", end_color="E7E6E6", fill_type="solid")
    t_cell.alignment = _LEFT
    for c in range(1, total_cols + 1):
        ws.cell(row=start_row, column=c).border = _BORDER
    ws.row_dimensions[start_row].height = 20

    r_top = start_row + 1
    r_sub = start_row + 2

    # First col header
    ws.merge_cells(start_row=r_top, start_column=1, end_row=r_sub, end_column=1)
    h0 = ws.cell(row=r_top, column=1, value="Generation Mode")
    h0.font = _FONT_HDR
    h0.fill = top_fill
    h0.alignment = _CENTER
    ws.cell(row=r_top, column=1).border = _BORDER
    ws.cell(row=r_sub, column=1).border = _BORDER

    col = 2
    for _, grp_label in groups:
        end_col = col + len(METRICS_ORDER) - 1
        ws.merge_cells(start_row=r_top, start_column=col, end_row=r_top, end_column=end_col)
        for c in range(col, end_col + 1):
            tc = ws.cell(row=r_top, column=c)
            if c == col:
                tc.value = grp_label
            tc.font = _FONT_HDR
            tc.fill = top_fill
            tc.alignment = _CENTER
            tc.border = _BORDER
        for off, (_, metric_label) in enumerate(METRICS_ORDER):
            sc = ws.cell(row=r_sub, column=col + off, value=metric_label)
            sc.font = _FONT_HDR
            sc.fill = sub_fill
            sc.alignment = _CENTER
            sc.border = _BORDER
        col = end_col + 1

    ws.row_dimensions[r_top].height = 22
    ws.row_dimensions[r_sub].height = 20

    # Data rows
    for m_idx, (mode_key, mode_label) in enumerate(MODES_ORDER):
        row_idx = r_sub + 1 + m_idx
        is_last = m_idx == len(MODES_ORDER) - 1
        bdr = _BORDER_OUTER if is_last else _BORDER

        lbl_cell = ws.cell(row=row_idx, column=1, value=mode_label)
        lbl_cell.font = _FONT_ROW_LABEL
        lbl_cell.alignment = _LEFT
        lbl_cell.fill = _FILL_NEUTRAL
        lbl_cell.border = bdr

        col = 2
        for grp_key, _ in groups:
            is_overall = grp_key.startswith("overall_")
            for metric_key, _ in METRICS_ORDER:
                raw_val = block_data[grp_key][mode_key][metric_key]
                cell = ws.cell(row=row_idx, column=col)
                cell.alignment = _CENTER
                cell.border = bdr
                if raw_val is None:
                    cell.value = "N/A"
                    cell.font = _FONT_DATA_BOLD if is_overall else _FONT_DATA
                    cell.fill = _FILL_OVERALL if is_overall else _FILL_NEUTRAL
                else:
                    val = round(float(raw_val), 4)
                    cell.value = val
                    if is_delta:
                        cell.number_format = "+0.0000;-0.0000;0.0000"
                        if val > 1e-6:
                            cell.fill = _FILL_POS
                            cell.font = _FONT_POS
                        elif val < -1e-6:
                            cell.fill = _FILL_NEG
                            cell.font = _FONT_NEG
                        else:
                            cell.fill = _FILL_OVERALL if is_overall else _FILL_NEUTRAL
                            cell.font = _FONT_DATA_BOLD if is_overall else _FONT_DATA
                    else:
                        cell.number_format = "0.0000"
                        cell.fill = _FILL_OVERALL if is_overall else _FILL_NEUTRAL
                        cell.font = _FONT_DATA_BOLD if is_overall else _FONT_DATA
                col += 1
        ws.row_dimensions[row_idx].height = 21

    return r_sub + len(MODES_ORDER) + 2  # leave 1 blank row after block


def _populate_model_section(ws, start_row: int, comp: dict[str, Any], banner_fill: PatternFill) -> int:
    total_cols = 1 + len(_groups_with_labels(comp["n_shared"])) * len(METRICS_ORDER)
    ws.merge_cells(start_row=start_row, start_column=1, end_row=start_row, end_column=total_cols)
    bc = ws.cell(
        row=start_row,
        column=1,
        value=(
            f"MODEL: {comp['branch'].upper()} ({comp['model']})  |  "
            f"Judge: {comp['judge_model']}  |  Paired Golden-Chunk Set: N = {comp['n_shared']} câu"
        ),
    )
    bc.font = _FONT_BANNER
    bc.fill = banner_fill
    bc.alignment = _LEFT
    ws.row_dimensions[start_row].height = 26

    r = start_row + 1
    r = _write_two_tier_block(
        ws,
        r,
        "1) Context bình thường — Baseline v2 (Dense Top-5, lọc đúng 326 câu có golden-chunk)",
        comp["v2"],
        comp["n_shared"],
        _FILL_V2_TOP,
        _FILL_V2_SUB,
        is_delta=False,
    )
    r = _write_two_tier_block(
        ws,
        r,
        "2) Context chỉ có Golden Chunk — Oracle Gold (Top-5, 0 distractor, Cách 1 cho BioASQ-Short)",
        comp["gold"],
        comp["n_shared"],
        _FILL_GOLD_TOP,
        _FILL_GOLD_SUB,
        is_delta=False,
    )
    r = _write_two_tier_block(
        ws,
        r,
        "3) Chênh lệch Δ = Gold − v2 (Dương = Golden Context cải thiện; No RAG = 0.0000 do reuse cố định)",
        comp["delta"],
        comp["n_shared"],
        _FILL_DELTA_TOP,
        _FILL_DELTA_SUB,
        is_delta=True,
    )
    return r


def _autofit_basic_sheet(ws, num_cols: int) -> None:
    ws.column_dimensions["A"].width = 20
    for c in range(2, num_cols + 1):
        ws.column_dimensions[get_column_letter(c)].width = 13


def _build_overall_compact_sheet(ws, comparisons: list[dict[str, Any]]) -> None:
    headers_t1 = [
        ("A1:A2", "Model / Overall Type", _FILL_COMPACT_TOP),
        ("B1:B2", "Mode", _FILL_COMPACT_TOP),
        ("C1:E1", "v2 (Context bình thường — Dense Top-5)", _FILL_V2_TOP),
        ("F1:H1", "Gold (Context chỉ Golden Chunk)", _FILL_GOLD_TOP),
        ("I1:K1", "Chênh lệch Δ (Gold − v2)", _FILL_DELTA_TOP),
    ]
    for rng, title, fill in headers_t1:
        ws.merge_cells(rng)
        top_left = rng.split(":")[0]
        cell = ws[top_left]
        cell.value = title
        cell.font = _FONT_HDR
        cell.fill = fill
        cell.alignment = _CENTER
    for c in range(1, 12):
        ws.cell(row=1, column=c).border = _BORDER
        ws.cell(row=2, column=c).border = _BORDER
    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 20

    sub_labels = (
        (3, "EM", _FILL_V2_SUB),
        (4, "Faithfulness", _FILL_V2_SUB),
        (5, "Correctness", _FILL_V2_SUB),
        (6, "EM", _FILL_GOLD_SUB),
        (7, "Faithfulness", _FILL_GOLD_SUB),
        (8, "Correctness", _FILL_GOLD_SUB),
        (9, "Δ EM", _FILL_DELTA_SUB),
        (10, "Δ Faithfulness", _FILL_DELTA_SUB),
        (11, "Δ Correctness", _FILL_DELTA_SUB),
    )
    for col, txt, fill in sub_labels:
        sc = ws.cell(row=2, column=col, value=txt)
        sc.font = _FONT_HDR
        sc.fill = fill
        sc.alignment = _CENTER
        sc.border = _BORDER

    row_idx = 3
    for comp in comparisons:
        for grp_key, grp_label in (
            ("overall_macro", f"{comp['branch']} ({comp['model']}) — Macro (4 ds)"),
            ("overall_micro", f"{comp['branch']} ({comp['model']}) — Micro ({comp['n_shared']}q)"),
        ):
            for m_idx, (mode_key, mode_label) in enumerate(MODES_ORDER):
                is_last = m_idx == len(MODES_ORDER) - 1
                bdr = _BORDER_OUTER if is_last else _BORDER

                c1 = ws.cell(row=row_idx, column=1, value=grp_label if m_idx == 0 else "")
                c1.font = _FONT_ROW_LABEL
                c1.alignment = _LEFT
                c1.fill = _FILL_OVERALL if "Micro" in grp_label else _FILL_NEUTRAL
                c1.border = bdr

                c2 = ws.cell(row=row_idx, column=2, value=mode_label)
                c2.font = _FONT_ROW_LABEL
                c2.alignment = _LEFT
                c2.fill = _FILL_OVERALL if "Micro" in grp_label else _FILL_NEUTRAL
                c2.border = bdr

                for off, (metric_key, _) in enumerate(METRICS_ORDER):
                    v2_v = comp["v2"][grp_key][mode_key][metric_key]
                    gd_v = comp["gold"][grp_key][mode_key][metric_key]
                    dl_v = comp["delta"][grp_key][mode_key][metric_key]

                    for col_pos, val, is_d in (
                        (3 + off, v2_v, False),
                        (6 + off, gd_v, False),
                        (9 + off, dl_v, True),
                    ):
                        cell = ws.cell(row=row_idx, column=col_pos)
                        cell.alignment = _CENTER
                        cell.border = bdr
                        if val is None:
                            cell.value = "N/A"
                            cell.font = _FONT_DATA
                            cell.fill = _FILL_OVERALL if "Micro" in grp_label else _FILL_NEUTRAL
                        else:
                            rv = round(float(val), 4)
                            cell.value = rv
                            if is_d:
                                cell.number_format = "+0.0000;-0.0000;0.0000"
                                if rv > 1e-6:
                                    cell.fill = _FILL_POS
                                    cell.font = _FONT_POS
                                elif rv < -1e-6:
                                    cell.fill = _FILL_NEG
                                    cell.font = _FONT_NEG
                                else:
                                    cell.fill = _FILL_OVERALL if "Micro" in grp_label else _FILL_NEUTRAL
                                    cell.font = _FONT_DATA
                            else:
                                cell.number_format = "0.0000"
                                cell.fill = _FILL_OVERALL if "Micro" in grp_label else _FILL_NEUTRAL
                                cell.font = _FONT_DATA_BOLD if "Macro" in grp_label else _FONT_DATA
                ws.row_dimensions[row_idx].height = 21
                row_idx += 1

    # Merge col A per 3-row block cleanly
    merge_start = 3
    while merge_start < row_idx:
        ws.merge_cells(start_row=merge_start, start_column=1, end_row=merge_start + 2, end_column=1)
        ws.cell(row=merge_start, column=1).alignment = _LEFT
        merge_start += 3

    note_row = row_idx + 1
    ws.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=11)
    nc = ws.cell(
        row=note_row,
        column=1,
        value=(
            "Ghi chú: Toàn bộ chỉ số tính trên đúng 326 câu hỏi có TargetDocIds (NQ: 70, BioASQ-Short: 100, PopQA: 65, TriviaQA: 91). "
            "No RAG có Δ = 0.0000 do tái sử dụng nguyên bản giữa 2 phiên bản. Faithfulness của No RAG là N/A."
        ),
    )
    nc.font = _FONT_NOTE
    nc.alignment = _LEFT

    ws.freeze_panes = "C3"
    ws.column_dimensions["A"].width = 36
    ws.column_dimensions["B"].width = 16
    for c in range(3, 12):
        ws.column_dimensions[get_column_letter(c)].width = 14


def export_workbook(comparisons: list[dict[str, Any]], output_path: Path) -> Path:
    wb = Workbook()
    total_cols = 1 + len(_groups_with_labels(comparisons[0]["n_shared"])) * len(METRICS_ORDER)

    # Sheet 1: All_Models_Overview
    ws_all = wb.active
    ws_all.title = "All_Models_Overview"
    r = 1
    for comp in comparisons:
        b_fill = _BANNER_GEMINI if comp["branch"].lower() == "gemini" else _BANNER_QWEN
        r = _populate_model_section(ws_all, r, comp, b_fill)
        r += 1
    ws_all.merge_cells(start_row=r, start_column=1, end_row=r, end_column=total_cols)
    note = ws_all.cell(
        row=r,
        column=1,
        value=(
            "Ghi chú: So sánh công bằng trên đúng cùng tập 326 câu hỏi có TargetDocIds (NQ: 70, BioASQ-Short: 100, PopQA: 65, TriviaQA: 91). "
            "Đã bỏ answer_refinement. Faithfulness của No RAG là N/A."
        ),
    )
    note.font = _FONT_NOTE
    note.alignment = _LEFT
    ws_all.freeze_panes = "B4"
    _autofit_basic_sheet(ws_all, total_cols)

    # Sheet 2 & 3: Per-model dedicated sheets
    for comp in comparisons:
        sheet_title = f"{comp['branch']}_v2_vs_Gold"
        ws_m = wb.create_sheet(title=sheet_title)
        b_fill = _BANNER_GEMINI if comp["branch"].lower() == "gemini" else _BANNER_QWEN
        _populate_model_section(ws_m, 1, comp, b_fill)
        ws_m.freeze_panes = "B4"
        _autofit_basic_sheet(ws_m, total_cols)

    # Sheet 4: Overall_Compact
    ws_compact = wb.create_sheet(title="Overall_Compact")
    _build_overall_compact_sheet(ws_compact, comparisons)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return output_path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Xuất Excel chỉ so sánh 3 chỉ số cơ bản (EM, Faithfulness, Correctness) của No RAG, Standard RAG, ASTUTE RAG trên đúng 326 câu có golden-chunk giữa v2 và Gold cho cả Gemini và Qwen."
    )
    parser.add_argument("--v2-gemini", default="outputs_wiki18_v2/gemini_batch/fullresult.json")
    parser.add_argument("--gold-gemini", default="outputs_wiki18_gold/gemini_batch/fullresult.json")
    parser.add_argument("--v2-qwen", default="outputs_wiki18_v2/qwen/fullresult.json")
    parser.add_argument("--gold-qwen", default="outputs_wiki18_gold/qwen/fullresult.json")
    parser.add_argument(
        "--output",
        default="outputs_wiki18_gold/basic_metrics_comparison_v2_vs_gold_326q.xlsx",
    )
    args = parser.parse_args(argv)

    comparisons = [
        load_model_comparison("Gemini", Path(args.v2_gemini), Path(args.gold_gemini)),
        load_model_comparison("Qwen", Path(args.v2_qwen), Path(args.gold_qwen)),
    ]
    out_path = export_workbook(comparisons, Path(args.output))
    print(f"Đã xuất thành công: {out_path}")

    for comp in comparisons:
        print(f"\n=== {comp['branch'].upper()} ({comp['model']}, N={comp['n_shared']}) ===")
        for grp_key, grp_label in (
            ("overall_macro", "Macro (4 ds)"),
            ("overall_micro", f"Micro ({comp['n_shared']}q)"),
        ):
            print(f"  [{grp_label}]")
            for mode_key, mode_label in MODES_ORDER:
                v2_m = comp["v2"][grp_key][mode_key]
                gd_m = comp["gold"][grp_key][mode_key]
                dl_m = comp["delta"][grp_key][mode_key]
                f_v2 = "N/A" if v2_m["faithfulness"] is None else f"{v2_m['faithfulness']:.4f}"
                f_gd = "N/A" if gd_m["faithfulness"] is None else f"{gd_m['faithfulness']:.4f}"
                f_dl = "N/A" if dl_m["faithfulness"] is None else f"{dl_m['faithfulness']:+.4f}"
                print(
                    f"    {mode_label:<12} | v2(EM={v2_m['em']:.4f}, F={f_v2}, C={v2_m['correctness']:.4f}) "
                    f"| Gold(EM={gd_m['em']:.4f}, F={f_gd}, C={gd_m['correctness']:.4f}) "
                    f"| Δ(EM={dl_m['em']:+.4f}, F={f_dl}, C={dl_m['correctness']:+.4f})"
                )


if __name__ == "__main__":
    main()

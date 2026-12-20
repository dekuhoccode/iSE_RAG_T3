import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from eval.loader import DATASET_CONFIGS, WIKI18_DATASET_CONFIGS

RETRIEVER_LABELS: dict[str, str] = {
    "bm25": "BM25",
    "dense": "Dense",
    "hybrid": "Hybrid",
}

GENERATION_MODE_LABELS: dict[str, str] = {
    "no_rag": "No RAG",
    "standard_rag": "Standard RAG",
    "answer_refinement": "Answer Refinement",
    "astute_rag": "ASTUTE RAG",
}


def _dataset_label(dataset_key: str) -> str:
    if dataset_key in WIKI18_DATASET_CONFIGS:
        return WIKI18_DATASET_CONFIGS[dataset_key]["display_name"]
    if dataset_key in DATASET_CONFIGS:
        return DATASET_CONFIGS[dataset_key]["display_name"]
    return dataset_key.upper()


def _compute_overall_retrieval(
    datasets: list[str],
    retrieval_summary: dict[str, dict[str, dict[str, float]]],
    retriever_keys: tuple[str, ...],
) -> dict[str, dict[str, float]]:
    """Tính trung bình Overall cho mỗi phương pháp Retrieval trên các dataset."""
    overall: dict[str, dict[str, float]] = {}
    n_ds = len(datasets) or 1
    for ret in retriever_keys:
        overall[ret] = {
            metric: sum(
                float(retrieval_summary.get(ds, {}).get(ret, {}).get(metric, 0.0))
                for ds in datasets
            )
            / n_ds
            for metric in ("hit_rate", "precision", "recall")
        }
    return overall


def _compute_overall_generation(
    datasets: list[str],
    generation_summary: dict[str, dict[str, dict[str, float | None]]],
    mode_keys: tuple[str, ...],
) -> dict[str, dict[str, float | None]]:
    """Tính trung bình Overall cho mỗi chế độ Generation trên các dataset."""
    overall: dict[str, dict[str, float | None]] = {}
    n_ds = len(datasets) or 1
    for mode in mode_keys:
        mode_res: dict[str, float | None] = {}
        for metric in ("em", "faithfulness", "correctness"):
            vals = [
                generation_summary.get(ds, {}).get(mode, {}).get(metric)
                for ds in datasets
            ]
            non_null = [float(v) for v in vals if v is not None]
            mode_res[metric] = (sum(non_null) / len(non_null)) if non_null else None
        overall[mode] = mode_res
    return overall


def _write_two_tier_sheet(
    ws,
    first_col_title: str,
    datasets: list[str],
    row_keys: tuple[str, ...],
    row_labels: dict[str, str],
    sub_headers: tuple[tuple[str, str], ...],
    data_by_dataset: dict[str, dict[str, dict[str, float | None]]],
    overall_data: dict[str, dict[str, float | None]],
) -> None:
    """Ghi 1 sheet Excel với header 2 tầng (merge ô dataset + Overall), căn giữa và auto-fit."""
    header_fill_top = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_fill_sub = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    row_label_font = Font(bold=True)
    thin_side = Side(style="thin", color="BFBFBF")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    center = Alignment(horizontal="center", vertical="center")
    left_center = Alignment(horizontal="left", vertical="center")

    # Cột đầu tiên: merge A1:A2
    ws.merge_cells("A1:A2")
    ws["A1"] = first_col_title
    for r in (1, 2):
        cell = ws.cell(row=r, column=1)
        cell.font = header_font
        cell.fill = header_fill_top
        cell.alignment = center
        cell.border = border

    # Tầng 1: tên các dataset + Overall; Tầng 2: 3 cột chỉ số con dưới mỗi khối
    groups = [(ds, _dataset_label(ds), data_by_dataset.get(ds, {})) for ds in datasets]
    groups.append(("overall", "Overall", overall_data))

    col_idx = 2
    for _, group_title, _ in groups:
        start_col = col_idx
        end_col = col_idx + len(sub_headers) - 1
        ws.merge_cells(start_row=1, start_column=start_col, end_row=1, end_column=end_col)

        for c in range(start_col, end_col + 1):
            top_cell = ws.cell(row=1, column=c)
            if c == start_col:
                top_cell.value = group_title
            top_cell.font = header_font
            top_cell.fill = header_fill_top
            top_cell.alignment = center
            top_cell.border = border

        for offset, (_, sub_title) in enumerate(sub_headers):
            sub_cell = ws.cell(row=2, column=start_col + offset, value=sub_title)
            sub_cell.font = header_font
            sub_cell.fill = header_fill_sub
            sub_cell.alignment = center
            sub_cell.border = border

        col_idx = end_col + 1

    # Các hàng dữ liệu
    for row_offset, r_key in enumerate(row_keys, start=3):
        label_cell = ws.cell(row=row_offset, column=1, value=row_labels.get(r_key, r_key))
        label_cell.font = row_label_font
        label_cell.alignment = left_center
        label_cell.border = border

        c_idx = 2
        for _, _, group_scores in groups:
            row_scores = group_scores.get(r_key, {})
            for metric_key, _ in sub_headers:
                raw_val = row_scores.get(metric_key)
                cell = ws.cell(row=row_offset, column=c_idx)
                cell.border = border
                cell.alignment = center
                if raw_val is None:
                    cell.value = "N/A"
                else:
                    cell.value = round(float(raw_val), 2)
                    cell.number_format = "0.00"
                c_idx += 1

    ws.row_dimensions[1].height = 24
    ws.row_dimensions[2].height = 22

    # Auto-fit độ rộng cột
    total_cols = 1 + len(groups) * len(sub_headers)
    total_rows = 2 + len(row_keys)
    for c in range(1, total_cols + 1):
        max_len = 0
        for r in range(1, total_rows + 1):
            val = ws.cell(row=r, column=c).value
            if val is not None:
                text = f"{val:.2f}" if isinstance(val, float) else str(val)
                max_len = max(max_len, len(text))
        ws.column_dimensions[get_column_letter(c)].width = max(max_len + 4, 13)


def save_basic_metrics_excel(
    output_dir: str | Path,
    datasets: list[str],
    retrieval_summary: dict[str, dict[str, dict[str, float]]],
    generation_summary: dict[str, dict[str, dict[str, float | None]]],
    retriever_keys: tuple[str, ...] = ("bm25", "dense", "hybrid"),
    mode_keys: tuple[str, ...] = ("no_rag", "standard_rag", "answer_refinement", "astute_rag"),
) -> Path:
    """Xuất file outputs/basic_metrics.xlsx gồm 2 sheet Retrieval_Comparison và Generation_Comparison."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    wb = Workbook()

    # Sheet 1: Retrieval_Comparison
    ws_ret = wb.active
    ws_ret.title = "Retrieval_Comparison"
    overall_ret = _compute_overall_retrieval(datasets, retrieval_summary, retriever_keys)
    _write_two_tier_sheet(
        ws=ws_ret,
        first_col_title="Retriever",
        datasets=datasets,
        row_keys=retriever_keys,
        row_labels=RETRIEVER_LABELS,
        sub_headers=(("hit_rate", "Hit Rate"), ("precision", "Precision"), ("recall", "Recall")),
        data_by_dataset=retrieval_summary,
        overall_data=overall_ret,
    )

    # Sheet 2: Generation_Comparison
    ws_gen = wb.create_sheet(title="Generation_Comparison")
    overall_gen = _compute_overall_generation(datasets, generation_summary, mode_keys)
    _write_two_tier_sheet(
        ws=ws_gen,
        first_col_title="Generation Mode",
        datasets=datasets,
        row_keys=mode_keys,
        row_labels=GENERATION_MODE_LABELS,
        sub_headers=(
            ("em", "Exact Match"),
            ("faithfulness", "Faithfulness"),
            ("correctness", "Correctness"),
        ),
        data_by_dataset=generation_summary,
        overall_data=overall_gen,
    )

    file_path = out_path / "basic_metrics.xlsx"
    wb.save(file_path)
    return file_path


def save_full_result(
    output_dir: str | Path,
    full_result: dict,
) -> Path:
    """Lưu toàn bộ dấu vết dữ liệu đánh giá ra file outputs/fullresult.json."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    file_path = out_path / "fullresult.json"
    file_path.write_text(
        json.dumps(full_result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return file_path


def build_console_summary(
    datasets: list[str],
    retrieval_summary: dict[str, dict[str, dict[str, float]]],
    generation_summary: dict[str, dict[str, dict[str, float | None]]],
    retriever_keys: tuple[str, ...] = ("bm25", "dense", "hybrid"),
    mode_keys: tuple[str, ...] = ("no_rag", "standard_rag", "answer_refinement", "astute_rag"),
) -> str:
    """Tạo bảng tóm tắt ngắn gọn để in ra console sau khi chạy xong."""
    lines = ["=== TỔNG HỢP KẾT QUẢ ĐÁNH GIÁ ==="]
    for ds in datasets:
        lines.append(f"\n[{_dataset_label(ds)}]")
        lines.append("  Retrieval:")
        for ret in retriever_keys:
            s = retrieval_summary.get(ds, {}).get(ret, {})
            labeled_suffix = ""
            if "hit_rate_labeled" in s and s["hit_rate_labeled"] is not None:
                labeled_cnt = s.get("labeled_count")
                cnt_tag = f"/{int(labeled_cnt)}q" if labeled_cnt is not None else ""
                labeled_suffix = (
                    f" | Labeled{cnt_tag}: Hit={float(s['hit_rate_labeled']):.2f}, "
                    f"R={float(s.get('recall_labeled', 0.0)):.2f}"
                )
            lines.append(
                f"    - {RETRIEVER_LABELS.get(ret, ret):<8} | "
                f"Hit Rate: {s.get('hit_rate', 0.0):.2f} | "
                f"Precision: {s.get('precision', 0.0):.2f} | "
                f"Recall: {s.get('recall', 0.0):.2f}{labeled_suffix}"
            )
        lines.append("  Generation:")
        for mode in mode_keys:
            s = generation_summary.get(ds, {}).get(mode, {})
            faith = s.get("faithfulness")
            faith_str = "N/A" if faith is None else f"{faith:.2f}"
            lines.append(
                f"    - {GENERATION_MODE_LABELS.get(mode, mode):<13} | "
                f"EM: {float(s.get('em', 0.0)):.2f} | "
                f"Faithfulness: {faith_str} | "
                f"Correctness: {float(s.get('correctness', 0.0)):.2f}"
            )
    return "\n".join(lines)


def export_evaluation_outputs(
    output_dir: str | Path,
    full_result: dict,
    datasets: list[str],
    retrieval_summary: dict[str, dict[str, dict[str, float]]],
    generation_summary: dict[str, dict[str, dict[str, float | None]]],
    retriever_keys: tuple[str, ...] = ("bm25", "dense", "hybrid"),
    mode_keys: tuple[str, ...] = ("no_rag", "standard_rag", "answer_refinement", "astute_rag"),
) -> tuple[dict[str, Path], str]:
    """Xuất đồng bộ fullresult.json và basic_metrics.xlsx vào thư mục outputs/."""
    json_path = save_full_result(output_dir=output_dir, full_result=full_result)
    excel_path = save_basic_metrics_excel(
        output_dir=output_dir,
        datasets=datasets,
        retrieval_summary=retrieval_summary,
        generation_summary=generation_summary,
        retriever_keys=retriever_keys,
        mode_keys=mode_keys,
    )
    console_summary = build_console_summary(
        datasets=datasets,
        retrieval_summary=retrieval_summary,
        generation_summary=generation_summary,
        retriever_keys=retriever_keys,
        mode_keys=mode_keys,
    )
    return {"fullresult": json_path, "basic_metrics": excel_path}, console_summary

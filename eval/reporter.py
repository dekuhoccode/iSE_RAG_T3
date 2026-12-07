import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def build_summary_text(
    retrieval_summary: dict[str, dict[str, float]],
    rag_summary: dict[str, dict[str, float]],
    top_k: int,
    rag_retrieval_method: str,
    total_questions: int,
) -> str:
    """Tạo chuỗi tóm tắt 2 bảng kết quả để in ra màn hình console."""
    method_labels = {
        "bm25": "BM25",
        "dense": "Dense",
        "hybrid": "Hybrid",
    }
    prompt_labels = {
        "naive_rag": "Naive RAG",
        "astute_rag": "Astute RAG",
    }

    lines = [
        "=== BÁO CÁO ĐÁNH GIÁ HỆ THỐNG RAG ===",
        f"- Tổng số câu hỏi: {total_questions} | Top-K: {top_k} | "
        f"Retrieval cho RAG: {method_labels.get(rag_retrieval_method, rag_retrieval_method)}",
        "",
        f"Bảng 1: Đánh giá Retrieval (Top-{top_k})",
        f"{'Phương thức':<15} {'Hit Rate':>10} {'Precision':>12} {'Recall':>10}",
        "-" * 50,
    ]
    for method_key in ("bm25", "dense", "hybrid"):
        scores = retrieval_summary.get(method_key, {})
        label = method_labels.get(method_key, method_key)
        lines.append(
            f"{label:<15} {scores.get('hit_rate', 0.0):>10.4f} "
            f"{scores.get('precision', 0.0):>12.4f} {scores.get('recall', 0.0):>10.4f}"
        )

    lines.extend([
        "",
        "Bảng 2: Đánh giá RAG (So sánh Prompt)",
        f"{'Phương thức Prompt':<20} {'Exact Match':>13} {'Faithfulness':>14} {'Correctness':>13}",
        "-" * 63,
    ])
    for mode_key in ("naive_rag", "astute_rag"):
        scores = rag_summary.get(mode_key, {})
        label = prompt_labels.get(mode_key, mode_key)
        lines.append(
            f"{label:<20} {scores.get('exact_match', 0.0) * 100:>12.2f}% "
            f"{scores.get('faithfulness', 0.0) * 100:>13.2f}% "
            f"{scores.get('correctness', 0.0) * 100:>12.2f}%"
        )

    lines.append("")
    return "\n".join(lines)


def save_summary_excel(
    output_dir: str | Path,
    retrieval_summary: dict[str, dict[str, float]],
    rag_summary: dict[str, dict[str, float]],
    top_k: int,
    rag_retrieval_method: str,
    total_questions: int,
) -> tuple[Path, str]:
    """Xuất 2 bảng tổng hợp ra file Excel outputs/summary_tables.xlsx."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    method_labels = {"bm25": "BM25", "dense": "Dense", "hybrid": "Hybrid"}
    prompt_labels = {"naive_rag": "Naive RAG", "astute_rag": "Astute RAG"}

    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"#type:ignore

    title_font = Font(bold=True, size=13)
    section_font = Font(bold=True, size=11)
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    thin_side = Side(style="thin", color="BFBFBF")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # Thông tin chung
    ws["A1"] = "BÁO CÁO ĐÁNH GIÁ HỆ THỐNG RAG"#type:ignore
    ws["A1"].font = title_font#type:ignore
    ws["A2"] = "Tổng số câu hỏi đánh giá"#type:ignore
    ws["B2"] = total_questions#type:ignore
    ws["A3"] = "Top-K truy xuất"#type:ignore
    ws["B3"] = top_k#type:ignore
    ws["A4"] = "Phương thức Retrieval dùng cho RAG"#type:ignore
    ws["B4"] = method_labels.get(rag_retrieval_method, rag_retrieval_method)#type:ignore

    # Bảng 1: Đánh giá Retrieval
    ws["A6"] = f"Bảng 1: Đánh giá Retrieval (Top-{top_k})"#type:ignore
    ws["A6"].font = section_font#type:ignore
    b1_headers = ["Phương thức", "Hit Rate", "Precision", "Recall"]
    for col_idx, text in enumerate(b1_headers, start=1):
        cell = ws.cell(row=7, column=col_idx, value=text)#type:ignore
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = cell_border

    for row_offset, method_key in enumerate(("bm25", "dense", "hybrid"), start=8):
        scores = retrieval_summary.get(method_key, {})
        row_values = [
            method_labels.get(method_key, method_key),
            float(scores.get("hit_rate", 0.0)),
            float(scores.get("precision", 0.0)),
            float(scores.get("recall", 0.0)),
        ]
        for col_idx, val in enumerate(row_values, start=1):
            cell = ws.cell(row=row_offset, column=col_idx, value=val)#type:ignore
            cell.border = cell_border
            if col_idx > 1:
                cell.number_format = "0.0000"
                cell.alignment = Alignment(horizontal="center")

    # Bảng 2: Đánh giá RAG (So sánh Prompt)
    ws["A12"] = "Bảng 2: Đánh giá RAG (So sánh Prompt)"#type:ignore
    ws["A12"].font = section_font#type:ignore
    b2_headers = ["Phương thức Prompt", "Exact Match (%)", "Faithfulness (%)", "Correctness (%)"]
    for col_idx, text in enumerate(b2_headers, start=1):
        cell = ws.cell(row=13, column=col_idx, value=text)#type:ignore
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = cell_border

    for row_offset, mode_key in enumerate(("naive_rag", "astute_rag"), start=14):
        scores = rag_summary.get(mode_key, {})
        row_values = [
            prompt_labels.get(mode_key, mode_key),
            float(scores.get("exact_match", 0.0)),
            float(scores.get("faithfulness", 0.0)),
            float(scores.get("correctness", 0.0)),
        ]
        for col_idx, val in enumerate(row_values, start=1):
            cell = ws.cell(row=row_offset, column=col_idx, value=val)#type:ignore
            cell.border = cell_border
            if col_idx > 1:
                cell.number_format = "0.00%"
                cell.alignment = Alignment(horizontal="center")

    # Tự động căn độ rộng các cột để không bị che chữ
    for col_idx in range(1, 5):
        max_len = 0
        for row in ws.iter_rows(min_row=2, max_row=15, min_col=col_idx, max_col=col_idx):#type:ignore
            val = row[0].value
            if val is not None:
                max_len = max(max_len, len(str(val)))
        ws.column_dimensions[get_column_letter(col_idx)].width = max(max_len + 5, 16)#type:ignore

    file_path = out_path / "summary_tables.xlsx"
    wb.save(file_path)

    console_text = build_summary_text(
        retrieval_summary=retrieval_summary,
        rag_summary=rag_summary,
        top_k=top_k,
        rag_retrieval_method=rag_retrieval_method,
        total_questions=total_questions,
    )
    return file_path, console_text


def save_full_results(
    output_dir: str | Path,
    full_results: list[dict],
) -> Path:
    """Lưu toàn bộ dữ liệu đầu vào, nguồn retrieved, câu trả lời và điểm số ra full_results.json."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    file_path = out_path / "full_results.json"
    file_path.write_text(
        json.dumps(full_results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return file_path


def save_error_analysis(
    output_dir: str | Path,
    full_results: list[dict],
) -> Path:
    """Lọc các câu trả lời sai (correctness == 0 hoặc exact_match == 0) và lưu error_analysis.md."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    prompt_labels = {
        "naive_rag": "Naive RAG",
        "astute_rag": "Astute RAG",
    }

    error_sections: list[str] = []
    total_error_cases = 0

    for item in full_results:
        rag_results = item.get("rag_results", {})
        method_used = item.get("retrieval_method_for_rag", "hybrid")
        retrieval_info = item.get("retrieval_metrics_by_method", {}).get(method_used, {})
        hit_rate = retrieval_info.get("hit_rate", 0)

        # Gắn nhãn nguyên nhân dựa trên việc Retrieval có tìm thấy tài liệu đích hay không
        error_tag = "[LỖI RETRIEVAL]" if hit_rate == 0 else "[LỖI GENERATION]"

        # Kiểm tra cả 2 chế độ prompt xem chế độ nào bị sai
        failed_modes = []
        for mode_key in ("naive_rag", "astute_rag"):
            mode_res = rag_results.get(mode_key)
            if not mode_res:
                continue
            if mode_res.get("correctness", 0) == 0 or mode_res.get("exact_match", 0) == 0:
                failed_modes.append((mode_key, mode_res))

        if not failed_modes:
            continue

        total_error_cases += len(failed_modes)
        section = [
            f"## {item['question_id']} — {error_tag}",
            "",
            f"- **Câu hỏi:** {item['question']}",
            f"- **Đáp án chuẩn (`ground_truth`):** {item['ground_truth']}",
            f"- **Tài liệu đích (`target_doc_ids`):** {', '.join(item.get('target_doc_ids', []))}",
            f"- **Retrieval Hit Rate ({method_used}):** {hit_rate}",
            "",
            "### Chi tiết câu trả lời bị sai",
            "",
        ]

        for mode_key, mode_res in failed_modes:
            label = prompt_labels.get(mode_key, mode_key)
            section.extend([
                f"#### {label}",
                f"- **Đáp án LLM:** {mode_res.get('prediction', '')}",
                f"- **Điểm số:** Exact Match = `{mode_res.get('exact_match', 0)}` | "
                f"Faithfulness = `{mode_res.get('faithfulness', 0.0):.2f}` | "
                f"Correctness = `{mode_res.get('correctness', 0.0):.2f}`",
                f"- **Lý do Judge chấm:** {mode_res.get('reasons', '') or '(Không có)'}",
                "",
            ])

        section.append("### Nguồn Retrieval đã trả về")
        section.append("")
        retrieved_chunks = item.get("retrieved_chunks", [])
        if not retrieved_chunks:
            section.append("_(Không có chunk nào được trả về)_")
            section.append("")
        else:
            for idx, chunk in enumerate(retrieved_chunks, start=1):
                chunk_text = str(chunk.get("text", "")).replace("~~~", "'''")
                section.extend([
                    f"**Chunk {idx}** — `doc_id`: `{chunk.get('doc_id', '')}` | "
                    f"`chunk_id`: `{chunk.get('chunk_id', '')}` | "
                    f"`score`: `{float(chunk.get('score', 0.0)):.4f}`",
                    "~~~text",
                    chunk_text,
                    "~~~",
                    "",
                ])

        section.append("---")
        section.append("")
        error_sections.extend(section)

    header = [
        "# Phân tích lỗi (Error Analysis)",
        "",
        f"- Tổng số câu hỏi đánh giá: **{len(full_results)}**",
        f"- Tổng số lượt trả lời sai (`correctness == 0` hoặc `exact_match == 0`): **{total_error_cases}**",
        "",
        "---",
        "",
    ]

    if not error_sections:
        error_sections = ["Không có câu trả lời sai nào trong lần đánh giá này.\n"]

    file_path = out_path / "error_analysis.md"
    file_path.write_text("\n".join(header + error_sections), encoding="utf-8")
    return file_path


def export_all_reports(
    output_dir: str | Path,
    retrieval_summary: dict[str, dict[str, float]],
    rag_summary: dict[str, dict[str, float]],
    full_results: list[dict],
    top_k: int,
    rag_retrieval_method: str,
) -> tuple[dict[str, Path], str]:
    """Xuất đồng bộ cả 3 file báo cáo vào thư mục outputs/."""
    summary_path, console_text = save_summary_excel(
        output_dir=output_dir,
        retrieval_summary=retrieval_summary,
        rag_summary=rag_summary,
        top_k=top_k,
        rag_retrieval_method=rag_retrieval_method,
        total_questions=len(full_results),
    )
    full_path = save_full_results(output_dir=output_dir, full_results=full_results)
    error_path = save_error_analysis(output_dir=output_dir, full_results=full_results)

    paths = {
        "summary_tables": summary_path,
        "full_results": full_path,
        "error_analysis": error_path,
    }
    return paths, console_text

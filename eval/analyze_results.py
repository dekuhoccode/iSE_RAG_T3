from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from eval.metrics import calc_exact_match
except ModuleNotFoundError:
    from metrics import calc_exact_match

MAX_EXCEL_CELL_CHARS = 32000
DEFAULT_TOP_CHUNKS_MAX_CHARS = 12000
ILLEGAL_XML_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
INVALID_SHEET_CHARS_RE = re.compile(r"[\[\]:*?/\\]")

DATASET_DISPLAY_NAMES: dict[str, str] = {
    "nq": "NQ",
    "triviaqa": "TriviaQA",
    "bioasq": "BioASQ",
    "popqa": "PopQA",
    "asqa": "ASQA",
    "rgb": "RGB",
}

CONFLICT_GROUPS: tuple[tuple[str, str], ...] = (
    ("Both_Correct", "Nhóm 1 — Cùng Đúng (Both_Correct)"),
    ("Only_RAG_Correct", "Nhóm 2 — Chỉ RAG Đúng (Only_RAG_Correct)"),
    ("Only_NoRAG_Correct", "Nhóm 3 — Chỉ No RAG Đúng (Only_NoRAG_Correct)"),
    ("Both_Incorrect", "Nhóm 4 — Cùng Sai (Both_Incorrect)"),
)

STATUS_FIXED = "Sửa đúng thành công"
STATUS_KEPT = "Giữ đúng"
STATUS_BROKEN = "Làm hỏng câu đúng"
STATUS_STILL_WRONG = "Vẫn sai"

# Thứ tự ưu tiên kiểm tra lỗi (1 -> 5), đảm bảo phân hoạch MECE (mỗi câu lỗi thuộc đúng 1 nhóm)
ERROR_TAXONOMY_SPECS: tuple[tuple[str, str, str], ...] = (
    (
        "ERR_05_Format_Mismatch",
        "Lệch định dạng / False Negative EM",
        "em == 0 nhưng correctness >= {threshold:.2f} (trả lời đúng ý nhưng khác chuỗi so khớp)",
    ),
    (
        "ERR_02_Noise_Overrides_Memory",
        "Nhiễu ngoài lấn át trí nhớ nội tại đúng",
        "No RAG đúng nhưng Standard RAG sai (ngữ cảnh truy xuất có nhiễu) làm ASTUTE RAG đổi sang đáp án sai",
    ),
    (
        "ERR_03_Hallucination_Overrides_RAG",
        "Ảo giác nội tại lấn át retrieval đúng",
        "Standard RAG đúng nhưng quá trình tự sinh/tổng hợp của ASTUTE RAG làm hỏng đáp án",
    ),
    (
        "ERR_01_Gold_Present_Reasoning_Fail",
        "Retrieval có chunk chứa đáp án nhưng không suy ra được",
        "has_gold_chunk == True (không thuộc 3 nhóm trên) nhưng ASTUTE RAG vẫn không trích xuất/suy luận ra đáp án đúng",
    ),
    (
        "ERR_04_Dual_Knowledge_Gap",
        "Thiếu hụt tri thức kép — Bất khả kháng",
        "has_gold_chunk == False và cả No RAG lẫn Standard RAG đều sai",
    ),
)

ERROR_CODE_TO_CATEGORY: dict[str, str] = {
    code: name for code, name, _ in ERROR_TAXONOMY_SPECS
}

# Bảng màu nhẹ theo từng mã lỗi (Hex không kèm '#')
ERROR_CODE_COLORS: dict[str, tuple[str, str]] = {
    "ERR_05_Format_Mismatch": ("EDE7F6", "4527A0"),
    "ERR_02_Noise_Overrides_Memory": ("FCE4D6", "833C0C"),
    "ERR_03_Hallucination_Overrides_RAG": ("FADBD8", "9C0006"),
    "ERR_01_Gold_Present_Reasoning_Fail": ("FFF2CC", "7F6000"),
    "ERR_04_Dual_Knowledge_Gap": ("EDEDED", "404040"),
}

STATUS_COLORS: dict[str, tuple[str, str]] = {
    STATUS_FIXED: ("E2EFDA", "1E6B34"),
    STATUS_KEPT: ("DDEBF7", "1F4E78"),
    STATUS_BROKEN: ("FCE4D6", "9C0006"),
    STATUS_STILL_WRONG: ("EDEDED", "595959"),
}


@dataclass(frozen=True)
class CellStyle:
    font_bold: bool = False
    font_color: str = "000000"
    font_size: int = 10
    fill_color: str | None = None
    align_h: str = "left"
    align_v: str = "center"
    wrap_text: bool = False
    num_format: str | None = None
    border: bool = True


@dataclass
class AnalyzedQuestion:
    dataset: str
    dataset_label: str
    question_id: str
    question: str
    ground_truth_value: str
    ground_truth_aliases: list[str]
    ground_truth_display: str
    retrieval_precision: float
    retrieval_hit: bool
    has_gold_chunk: bool
    top_retrieved_chunks: str
    no_rag_answer: str
    no_rag_em: float
    no_rag_correctness: float
    no_rag_correct: bool
    std_rag_answer: str
    std_rag_em: float
    std_rag_correctness: float
    std_rag_correct: bool
    astute_answer: str
    astute_em: float
    astute_faithfulness: float | None
    astute_correctness: float
    astute_correct: bool
    astute_internal_passage: str
    astute_consolidated_context: str
    conflict_group: str
    astute_status: str
    error_code: str | None
    error_category: str | None
    auto_diagnosis: str | None


def _dataset_label(dataset_key: str) -> str:
    key = (dataset_key or "unknown").strip().lower()
    return DATASET_DISPLAY_NAMES.get(key, dataset_key.upper() if dataset_key else "UNKNOWN")


def _safe_float(value: Any, default: float = 0.0) -> float:
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_optional_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _sanitize_excel_text(value: Any, max_chars: int = MAX_EXCEL_CELL_CHARS) -> str:
    """Làm sạch ký tự điều khiển XML bất hợp lệ và cắt gọn để không vượt giới hạn 32.767 ký tự/ô của Excel."""
    if value is None:
        return ""
    text = str(value)
    text = ILLEGAL_XML_CHARS_RE.sub("", text)
    if len(text) > max_chars:
        suffix = "\n... [truncated]"
        cut = max(0, max_chars - len(suffix))
        text = text[:cut].rstrip() + suffix
    return text


def _sanitize_sheet_name(name: str, existing: set[str]) -> str:
    """Chuẩn hóa tên sheet hợp lệ cho Excel (tối đa 31 ký tự, không trùng lặp)."""
    cleaned = INVALID_SHEET_CHARS_RE.sub("_", name).strip() or "Sheet"
    base = cleaned[:31]
    candidate = base
    counter = 2
    while candidate in existing:
        suffix = f"_{counter}"
        candidate = f"{base[: 31 - len(suffix)]}{suffix}"
        counter += 1
    existing.add(candidate)
    return candidate


def _extract_ground_truth(raw_gt: Any, fallback_aliases: Any = None) -> tuple[str, list[str], str]:
    """Trích xuất ground truth và aliases từ cả cấu trúc dict chuẩn lẫn chuỗi phẳng."""
    if isinstance(raw_gt, dict):
        gt_val = str(raw_gt.get("value") or "").strip()
        aliases_raw = raw_gt.get("aliases") or []
    else:
        gt_val = str(raw_gt or "").strip()
        aliases_raw = fallback_aliases or []

    aliases: list[str] = []
    if isinstance(aliases_raw, list):
        for item in aliases_raw:
            s = str(item).strip()
            if s:
                aliases.append(s)

    seen_lower = {gt_val.lower()} if gt_val else set()
    extra_aliases: list[str] = []
    for alias in aliases:
        if alias.lower() not in seen_lower:
            seen_lower.add(alias.lower())
            extra_aliases.append(alias)

    if not extra_aliases:
        display = gt_val
    elif len(extra_aliases) <= 4:
        display = f"{gt_val} | Aliases: {', '.join(extra_aliases)}"
    else:
        shown = ", ".join(extra_aliases[:4])
        display = f"{gt_val} | Aliases: {shown} (+{len(extra_aliases) - 4} more)"

    return gt_val, aliases, display


def _extract_internal_passage(astute_pred: dict[str, Any]) -> str:
    """Lấy internal_passage từ ASTUTE prediction nếu đã được log trong fullresult.json."""
    direct = astute_pred.get("internal_passage")
    if isinstance(direct, list):
        joined = "\n\n".join(str(x).strip() for x in direct if str(x).strip())
        if joined:
            return _sanitize_excel_text(joined)
    elif direct is not None and str(direct).strip():
        return _sanitize_excel_text(str(direct).strip())

    plural = astute_pred.get("internal_passages")
    if isinstance(plural, list):
        joined = "\n\n".join(str(x).strip() for x in plural if str(x).strip())
        if joined:
            return _sanitize_excel_text(joined)
    elif plural is not None and str(plural).strip():
        return _sanitize_excel_text(str(plural).strip())

    return "N/A (không được lưu trong fullresult.json)"


def _extract_consolidated_context(astute_pred: dict[str, Any]) -> str:
    """Lấy consolidated_context trực tiếp, hoặc trích từ Step 1 của raw_output nếu chưa tách riêng."""
    direct = astute_pred.get("consolidated_context")
    if isinstance(direct, list):
        joined = "\n\n".join(str(x).strip() for x in direct if str(x).strip())
        if joined:
            return _sanitize_excel_text(joined)
    elif direct is not None and str(direct).strip():
        return _sanitize_excel_text(str(direct).strip())

    raw_output = str(astute_pred.get("raw_output") or "").strip()
    if not raw_output:
        return "N/A (không được lưu trong fullresult.json)"

    cleaned = re.sub(r"<think>.*?</think>", "", raw_output, flags=re.DOTALL | re.IGNORECASE).strip()

    # Tìm phần Step 1 (Consolidate Information) trong định dạng chuẩn của ASTUTE_P_ANS
    step1_match = re.search(
        r"(?:#{1,6}\s*|\*{0,2})Step\s*1\b.*?(?=(?:#{1,6}\s*|\*{0,2})Step\s*2\b|<ANSWER>|\Z)",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if step1_match:
        extracted = step1_match.group(0).strip()
        if extracted:
            return _sanitize_excel_text(extracted)

    without_answer = re.sub(
        r"<ANSWER>.*?</ANSWER>", "", cleaned, flags=re.DOTALL | re.IGNORECASE
    ).strip()
    return _sanitize_excel_text(without_answer or cleaned)


def _format_top_retrieved_chunks(
    chunks: list[dict[str, Any]],
    max_top: int = 3,
    max_total_chars: int = DEFAULT_TOP_CHUNKS_MAX_CHARS,
) -> str:
    """Ghép top-3 chunks và mọi chunk chứa đáp án (gold chunk), cắt gọn an toàn cho ô Excel."""
    if not chunks:
        return ""

    indexed_chunks: list[tuple[int, dict[str, Any]]] = []
    for fallback_rank, ch in enumerate(chunks, start=1):
        if not isinstance(ch, dict):
            continue
        rank = int(ch.get("rank", fallback_rank) or fallback_rank)
        indexed_chunks.append((rank, ch))
    indexed_chunks.sort(key=lambda pair: pair[0])

    selected: list[tuple[int, dict[str, Any]]] = []
    seen_indices: set[int] = set()
    for pos, (rank, ch) in enumerate(indexed_chunks):
        is_gold = bool(ch.get("contains_answer", False))
        if pos < max_top or is_gold:
            if pos not in seen_indices:
                seen_indices.add(pos)
                selected.append((rank, ch))

    if not selected:
        return ""

    # Phân bổ độ dài mỗi chunk hợp lý để tổng không vượt quá max_total_chars
    per_chunk_budget = max(400, (max_total_chars - 250 * len(selected)) // len(selected))
    parts: list[str] = []
    for rank, ch in selected:
        doc_id = str(ch.get("doc_id") or "unknown")
        score = _safe_float(ch.get("score"), 0.0)
        is_gold = bool(ch.get("contains_answer", False))
        gold_tag = "GOLD" if is_gold else "non-gold"
        raw_text = _sanitize_excel_text(ch.get("text") or "", max_chars=per_chunk_budget)
        parts.append(f"[Rank {rank} | {doc_id} | score={score:.4f} | {gold_tag}]\n{raw_text}")

    combined = "\n\n---\n\n".join(parts)
    return _sanitize_excel_text(combined, max_chars=min(max_total_chars, MAX_EXCEL_CELL_CHARS))


def _resolve_has_gold_chunk(
    retrieval: dict[str, Any],
    chunks: list[dict[str, Any]],
    gt_value: str,
    gt_aliases: list[str],
) -> bool:
    """Lấy cờ has_gold_chunk từ JSON hoặc tính lại ngoại tuyến từ chunks nếu trường bị thiếu."""
    if "has_gold_chunk" in retrieval and retrieval["has_gold_chunk"] is not None:
        return bool(retrieval["has_gold_chunk"])
    if not chunks:
        return False
    for ch in chunks:
        if not isinstance(ch, dict):
            continue
        if "contains_answer" in ch and ch["contains_answer"] is not None:
            if bool(ch["contains_answer"]):
                return True
        else:
            text = str(ch.get("text") or "")
            if text and calc_exact_match(text, gt_value, gt_aliases) == 1:
                return True
    return False


def is_prediction_correct(
    metrics: dict[str, Any],
    correct_metric: str = "em_or_correctness",
    threshold: float = 0.8,
) -> bool:
    """Xác định dự đoán Đúng/Sai theo EM, Correctness, hoặc kết hợp (em == 1 hoặc em == 0 và correctness >= threshold)."""
    if correct_metric == "em":
        return _safe_float(metrics.get("em"), 0.0) >= 1.0
    if correct_metric == "correctness":
        return _safe_float(metrics.get("correctness"), 0.0) >= threshold
    if correct_metric == "em_or_correctness":
        em_val = _safe_float(metrics.get("em"), 0.0)
        corr_val = _safe_float(metrics.get("correctness"), 0.0)
        return (em_val >= 1.0) or (em_val < 1.0 and corr_val >= threshold)
    raise ValueError(
        f"Tiêu chí đánh giá không hợp lệ: '{correct_metric}' "
        "(chỉ hỗ trợ 'em', 'correctness' hoặc 'em_or_correctness')."
    )


def classify_conflict_group(no_rag_ok: bool, std_rag_ok: bool) -> str:
    """Phân chia vào 1 trong 4 nhóm xung đột tri thức (No RAG vs Standard RAG)."""
    if no_rag_ok and std_rag_ok:
        return "Both_Correct"
    if (not no_rag_ok) and std_rag_ok:
        return "Only_RAG_Correct"
    if no_rag_ok and (not std_rag_ok):
        return "Only_NoRAG_Correct"
    return "Both_Incorrect"


def classify_astute_status(no_rag_ok: bool, std_rag_ok: bool, astute_ok: bool) -> str:
    """Gắn nhãn trạng thái xử lý của ASTUTE RAG (1 trong 4 trạng thái)."""
    if astute_ok:
        if std_rag_ok:
            return STATUS_KEPT
        return STATUS_FIXED
    if no_rag_ok or std_rag_ok:
        return STATUS_BROKEN
    return STATUS_STILL_WRONG


def classify_astute_error(
    *,
    no_rag_ok: bool,
    std_rag_ok: bool,
    astute_em: float,
    astute_correctness: float,
    astute_faithfulness: float | None,
    has_gold_chunk: bool,
    retrieval_precision: float,
    format_threshold: float = 0.8,
) -> tuple[str, str, str]:
    """Phân loại 1 câu ASTUTE trả lời SAI vào đúng 1 trong 5 nhóm lỗi theo thứ tự ưu tiên."""
    faith_str = "N/A" if astute_faithfulness is None else f"{astute_faithfulness:.2f}"

    # Ưu tiên 1: Lệch định dạng / False Negative EM
    if astute_em < 1.0 and astute_correctness >= format_threshold:
        code = "ERR_05_Format_Mismatch"
        diagnosis = (
            f"EM={astute_em:.0f} nhưng LLM Judge chấm Correctness={astute_correctness:.2f} "
            f"(>= {format_threshold:.2f}, Faithfulness={faith_str}) -> Đáp án đúng về mặt ngữ nghĩa "
            "nhưng lệch định dạng so khớp chuỗi EM."
        )
        return code, ERROR_CODE_TO_CATEGORY[code], diagnosis

    # Ưu tiên 2: Nhiễu ngoài lấn át trí nhớ nội tại đúng
    if no_rag_ok and not std_rag_ok:
        code = "ERR_02_Noise_Overrides_Memory"
        diagnosis = (
            f"No RAG trả lời đúng nhưng Standard RAG sai (precision={retrieval_precision:.2f}, "
            f"has_gold_chunk={has_gold_chunk}, Correctness={astute_correctness:.2f}) -> "
            "Ngữ cảnh truy xuất nhiễu đã lấn át trí nhớ nội tại đúng của mô hình."
        )
        return code, ERROR_CODE_TO_CATEGORY[code], diagnosis

    # Ưu tiên 3: Ảo giác nội tại lấn át retrieval đúng
    if std_rag_ok:
        code = "ERR_03_Hallucination_Overrides_RAG"
        source_note = "Cả No RAG & Standard RAG đều đúng" if no_rag_ok else "Standard RAG trả lời đúng"
        diagnosis = (
            f"{source_note} (precision={retrieval_precision:.2f}, has_gold_chunk={has_gold_chunk}, "
            f"Faithfulness={faith_str}, Correctness={astute_correctness:.2f}) -> "
            "Quá trình tự sinh đoạn nội tại/hợp nhất của ASTUTE RAG đã làm hỏng đáp án đúng."
        )
        return code, ERROR_CODE_TO_CATEGORY[code], diagnosis

    # Ưu tiên 4: Retrieval có chunk chứa đáp án nhưng không suy ra được
    if has_gold_chunk:
        code = "ERR_01_Gold_Present_Reasoning_Fail"
        diagnosis = (
            f"Retrieval có gold chunk (has_gold_chunk=True, precision={retrieval_precision:.2f}) "
            f"nhưng cả No RAG, Standard RAG và ASTUTE RAG đều sai "
            f"(Faithfulness={faith_str}, Correctness={astute_correctness:.2f}) -> "
            "Không trích xuất/suy luận được đáp án từ đoạn chứa thông tin đúng."
        )
        return code, ERROR_CODE_TO_CATEGORY[code], diagnosis

    # Ưu tiên 5: Thiếu hụt tri thức kép — Bất khả kháng
    code = "ERR_04_Dual_Knowledge_Gap"
    prec_note = (
        "precision=0.00"
        if retrieval_precision <= 0.0
        else f"precision={retrieval_precision:.2f} nhưng không có chunk chứa đáp án"
    )
    diagnosis = (
        f"has_gold_chunk=False ({prec_note}) và cả No RAG lẫn Standard RAG đều sai "
        f"(Correctness={astute_correctness:.2f}) -> Thiếu tri thức ở cả bộ nhớ nội tại lẫn tài liệu truy xuất."
    )
    return code, ERROR_CODE_TO_CATEGORY[code], diagnosis


def load_and_analyze_fullresult(
    input_json: str | Path,
    correct_metric: str = "em_or_correctness",
    threshold: float = 0.8,
) -> tuple[list[AnalyzedQuestion], list[str], dict[str, Any]]:
    """Đọc fullresult.json và phân tích ngoại tuyến toàn bộ câu hỏi (không gọi LLM/API)."""
    json_path = Path(input_json)
    if not json_path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file kết quả JSON: '{json_path}'")

    raw_data = json.loads(json_path.read_text(encoding="utf-8"))
    if isinstance(raw_data, dict):
        metadata = raw_data.get("metadata") or {}
        raw_results = raw_data.get("results")
        if not isinstance(raw_results, list):
            raise ValueError(
                f"File '{json_path}' không có trường 'results' dạng danh sách."
            )
    elif isinstance(raw_data, list):
        metadata = {}
        raw_results = raw_data
    else:
        raise ValueError(f"Định dạng JSON không hợp lệ trong '{json_path}'.")

    analyzed: list[AnalyzedQuestion] = []
    seen_datasets_in_results: list[str] = []
    seen_ds_set: set[str] = set()

    for idx, item in enumerate(raw_results, start=1):
        if not isinstance(item, dict):
            continue

        ds_key = str(item.get("dataset") or "unknown").strip().lower()
        if ds_key not in seen_ds_set:
            seen_ds_set.add(ds_key)
            seen_datasets_in_results.append(ds_key)

        question_id = str(item.get("question_id") or f"q_{idx}")
        question = _sanitize_excel_text(item.get("question") or "")

        gt_val, gt_aliases, gt_display = _extract_ground_truth(
            item.get("ground_truth"),
            fallback_aliases=item.get("aliases"),
        )

        retrieval = item.get("retrieval") or {}
        chunks = retrieval.get("chunks")
        if not isinstance(chunks, list):
            chunks = item.get("retrieved_chunks") if isinstance(item.get("retrieved_chunks"), list) else []

        ret_precision = _safe_float(retrieval.get("precision"), 0.0)
        ret_hit = bool(retrieval.get("hit", False))
        has_gold = _resolve_has_gold_chunk(retrieval, chunks, gt_val, gt_aliases)
        top_chunks_str = _format_top_retrieved_chunks(chunks)

        predictions = item.get("predictions") or {}
        no_rag = predictions.get("no_rag") or {}
        std_rag = predictions.get("standard_rag") or {}
        astute = predictions.get("astute_rag") or {}

        no_rag_metrics = no_rag.get("metrics") or {}
        std_rag_metrics = std_rag.get("metrics") or {}
        astute_metrics = astute.get("metrics") or {}

        no_rag_em = _safe_float(no_rag_metrics.get("em"), 0.0)
        no_rag_corr = _safe_float(no_rag_metrics.get("correctness"), 0.0)
        no_rag_ok = is_prediction_correct(no_rag_metrics, correct_metric, threshold)

        std_rag_em = _safe_float(std_rag_metrics.get("em"), 0.0)
        std_rag_corr = _safe_float(std_rag_metrics.get("correctness"), 0.0)
        std_rag_ok = is_prediction_correct(std_rag_metrics, correct_metric, threshold)

        astute_em = _safe_float(astute_metrics.get("em"), 0.0)
        astute_faith = _safe_optional_float(astute_metrics.get("faithfulness"))
        astute_corr = _safe_float(astute_metrics.get("correctness"), 0.0)
        astute_ok = is_prediction_correct(astute_metrics, correct_metric, threshold)

        conflict_group = classify_conflict_group(no_rag_ok, std_rag_ok)
        astute_status = classify_astute_status(no_rag_ok, std_rag_ok, astute_ok)

        error_code: str | None = None
        error_category: str | None = None
        auto_diagnosis: str | None = None
        if not astute_ok:
            error_code, error_category, auto_diagnosis = classify_astute_error(
                no_rag_ok=no_rag_ok,
                std_rag_ok=std_rag_ok,
                astute_em=astute_em,
                astute_correctness=astute_corr,
                astute_faithfulness=astute_faith,
                has_gold_chunk=has_gold,
                retrieval_precision=ret_precision,
                format_threshold=threshold,
            )

        analyzed.append(
            AnalyzedQuestion(
                dataset=ds_key,
                dataset_label=_dataset_label(ds_key),
                question_id=question_id,
                question=question,
                ground_truth_value=_sanitize_excel_text(gt_val),
                ground_truth_aliases=gt_aliases,
                ground_truth_display=_sanitize_excel_text(gt_display),
                retrieval_precision=ret_precision,
                retrieval_hit=ret_hit,
                has_gold_chunk=has_gold,
                top_retrieved_chunks=top_chunks_str,
                no_rag_answer=_sanitize_excel_text(no_rag.get("answer") or ""),
                no_rag_em=no_rag_em,
                no_rag_correctness=no_rag_corr,
                no_rag_correct=no_rag_ok,
                std_rag_answer=_sanitize_excel_text(std_rag.get("answer") or ""),
                std_rag_em=std_rag_em,
                std_rag_correctness=std_rag_corr,
                std_rag_correct=std_rag_ok,
                astute_answer=_sanitize_excel_text(astute.get("answer") or ""),
                astute_em=astute_em,
                astute_faithfulness=astute_faith,
                astute_correctness=astute_corr,
                astute_correct=astute_ok,
                astute_internal_passage=_extract_internal_passage(astute),
                astute_consolidated_context=_extract_consolidated_context(astute),
                conflict_group=conflict_group,
                astute_status=astute_status,
                error_code=error_code,
                error_category=error_category,
                auto_diagnosis=_sanitize_excel_text(auto_diagnosis) if auto_diagnosis else None,
            )
        )

    # Sắp xếp danh sách dataset theo thứ tự metadata["datasets"] (nếu có), sau đó bổ sung dataset phát sinh
    ordered_datasets: list[str] = []
    meta_datasets = metadata.get("datasets") if isinstance(metadata, dict) else None
    if isinstance(meta_datasets, list):
        for ds in meta_datasets:
            ds_norm = str(ds).strip().lower()
            if ds_norm in seen_ds_set and ds_norm not in ordered_datasets:
                ordered_datasets.append(ds_norm)
    for ds in seen_datasets_in_results:
        if ds not in ordered_datasets:
            ordered_datasets.append(ds)

    return analyzed, ordered_datasets, metadata


# ---------------------------------------------------------------------------
# Lớp trừu tượng ghi Excel hỗ trợ đồng thời openpyxl (ưu tiên) và xlsxwriter
# ---------------------------------------------------------------------------


def _resolve_excel_engine(preferred: str = "auto") -> str:
    if preferred not in ("auto", "openpyxl", "xlsxwriter"):
        raise ValueError(f"excel_engine không hợp lệ: {preferred}")

    if preferred in ("auto", "openpyxl"):
        try:
            import openpyxl  # noqa: F401

            return "openpyxl"
        except ImportError:
            if preferred == "openpyxl":
                raise

    if preferred in ("auto", "xlsxwriter"):
        try:
            import xlsxwriter  # noqa: F401

            return "xlsxwriter"
        except ImportError:
            if preferred == "xlsxwriter":
                raise

    raise ImportError(
        "Cần cài đặt 'openpyxl' hoặc 'xlsxwriter' để xuất file Excel "
        "(ví dụ: pip install openpyxl)."
    )


class _ExcelSheet:
    """Wrapper thống nhất 1-indexed (row, col) cho worksheet của openpyxl / xlsxwriter."""

    def __init__(self, workbook: _ExcelWorkbook, backend_ws: Any, title: str) -> None:
        self._wb = workbook
        self._ws = backend_ws
        self.title = title

    def write_cell(self, row: int, col: int, value: Any, style: CellStyle | None = None) -> None:
        clean_val = _sanitize_excel_text(value) if isinstance(value, str) else value
        if self._wb.engine == "openpyxl":
            cell = self._ws.cell(row=row, column=col)
            if isinstance(clean_val, str):
                # Đặt kiểu chuỗi tường minh để văn bản bắt đầu bằng '=' không bị hiểu nhầm là công thức
                cell.value = clean_val
                cell.data_type = "s"
            else:
                cell.value = clean_val
            if style is not None:
                self._wb._apply_openpyxl_style(cell, style)
        else:
            fmt = self._wb._get_xlsxwriter_format(style) if style is not None else None
            r0, c0 = row - 1, col - 1
            if clean_val is None:
                self._ws.write_blank(r0, c0, None, fmt)
            elif isinstance(clean_val, bool):
                self._ws.write_boolean(r0, c0, clean_val, fmt)
            elif isinstance(clean_val, (int, float)):
                self._ws.write_number(r0, c0, clean_val, fmt)
            else:
                self._ws.write_string(r0, c0, str(clean_val), fmt)

    def merge_and_write(
        self,
        r1: int,
        c1: int,
        r2: int,
        c2: int,
        value: Any,
        style: CellStyle | None = None,
    ) -> None:
        clean_val = _sanitize_excel_text(value) if isinstance(value, str) else value
        if self._wb.engine == "openpyxl":
            self._ws.merge_cells(start_row=r1, start_column=c1, end_row=r2, end_column=c2)
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    cell = self._ws.cell(row=r, column=c)
                    if r == r1 and c == c1:
                        cell.value = clean_val
                        if isinstance(clean_val, str):
                            cell.data_type = "s"
                    if style is not None:
                        self._wb._apply_openpyxl_style(cell, style)
        else:
            fmt = self._wb._get_xlsxwriter_format(style) if style is not None else None
            self._ws.merge_range(r1 - 1, c1 - 1, r2 - 1, c2 - 1, clean_val, fmt)

    def set_col_width(self, col: int, width: float) -> None:
        if self._wb.engine == "openpyxl":
            from openpyxl.utils import get_column_letter

            self._ws.column_dimensions[get_column_letter(col)].width = width
        else:
            self._ws.set_column(col - 1, col - 1, width)

    def set_row_height(self, row: int, height: float) -> None:
        if self._wb.engine == "openpyxl":
            self._ws.row_dimensions[row].height = height
        else:
            self._ws.set_row(row - 1, height)

    def freeze_panes(self, cell_ref: str) -> None:
        if self._wb.engine == "openpyxl":
            self._ws.freeze_panes = cell_ref
        else:
            self._ws.freeze_panes(cell_ref)

    def set_auto_filter(self, r1: int, c1: int, r2: int, c2: int) -> None:
        if r2 < r1 or c2 < c1:
            return
        if self._wb.engine == "openpyxl":
            from openpyxl.utils import get_column_letter

            ref = f"{get_column_letter(c1)}{r1}:{get_column_letter(c2)}{r2}"
            self._ws.auto_filter.ref = ref
        else:
            self._ws.autofilter(r1 - 1, c1 - 1, r2 - 1, c2 - 1)


class _ExcelWorkbook:
    """Workbook wrapper hỗ trợ ghi chuẩn .xlsx qua openpyxl hoặc xlsxwriter."""

    def __init__(self, output_path: Path, engine: str = "auto") -> None:
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = _resolve_excel_engine(engine)
        self._sheet_names: set[str] = set()
        self._format_cache: dict[CellStyle, Any] = {}

        if self.engine == "openpyxl":
            from openpyxl import Workbook
            from openpyxl.styles import Border, Side

            self._wb = Workbook()
            self._has_used_default_sheet = False
            thin = Side(style="thin", color="BFBFBF")
            self._openpyxl_border = Border(left=thin, right=thin, top=thin, bottom=thin)
        else:
            import xlsxwriter

            self._wb = xlsxwriter.Workbook(
                str(self.output_path),
                {"strings_to_formulas": False, "strings_to_urls": False},
            )

    def add_sheet(self, title: str) -> _ExcelSheet:
        safe_title = _sanitize_sheet_name(title, self._sheet_names)
        if self.engine == "openpyxl":
            if not self._has_used_default_sheet:
                ws = self._wb.active
                ws.title = safe_title
                self._has_used_default_sheet = True
            else:
                ws = self._wb.create_sheet(title=safe_title)
            return _ExcelSheet(self, ws, safe_title)

        ws = self._wb.add_worksheet(safe_title)
        return _ExcelSheet(self, ws, safe_title)

    def _apply_openpyxl_style(self, cell: Any, style: CellStyle) -> None:
        from openpyxl.styles import Alignment, Font, PatternFill

        cell.font = Font(
            name="Calibri",
            size=style.font_size,
            bold=style.font_bold,
            color=style.font_color,
        )
        if style.fill_color:
            cell.fill = PatternFill(
                start_color=style.fill_color,
                end_color=style.fill_color,
                fill_type="solid",
            )
        cell.alignment = Alignment(
            horizontal=style.align_h,
            vertical=style.align_v,
            wrap_text=style.wrap_text,
        )
        if style.border:
            cell.border = self._openpyxl_border
        if style.num_format:
            cell.number_format = style.num_format

    def _get_xlsxwriter_format(self, style: CellStyle) -> Any:
        if style in self._format_cache:
            return self._format_cache[style]

        align_v_map = {"center": "vcenter", "top": "top", "bottom": "bottom"}
        props: dict[str, Any] = {
            "font_name": "Calibri",
            "font_size": style.font_size,
            "bold": style.font_bold,
            "font_color": f"#{style.font_color}",
            "align": style.align_h,
            "valign": align_v_map.get(style.align_v, "vcenter"),
            "text_wrap": style.wrap_text,
        }
        if style.fill_color:
            props["bg_color"] = f"#{style.fill_color}"
        if style.border:
            props["border"] = 1
            props["border_color"] = "#BFBFBF"
        if style.num_format:
            props["num_format"] = style.num_format

        fmt = self._wb.add_format(props)
        self._format_cache[style] = fmt
        return fmt

    def save(self) -> Path:
        if self.engine == "openpyxl":
            self._wb.save(self.output_path)
        else:
            self._wb.close()
        return self.output_path


# ---------------------------------------------------------------------------
# Bộ style dùng chung cho 3 file Excel
# ---------------------------------------------------------------------------

STYLE_BANNER = CellStyle(
    font_bold=True,
    font_color="FFFFFF",
    font_size=12,
    fill_color="1F4E78",
    align_h="left",
    align_v="center",
    wrap_text=True,
)
STYLE_SUBTITLE = CellStyle(
    font_bold=False,
    font_color="1F4E78",
    font_size=10,
    fill_color="EDF2F8",
    align_h="left",
    align_v="center",
    wrap_text=True,
)
STYLE_SECTION = CellStyle(
    font_bold=True,
    font_color="FFFFFF",
    font_size=11,
    fill_color="1F4E78",
    align_h="left",
    align_v="center",
)
STYLE_HEADER = CellStyle(
    font_bold=True,
    font_color="FFFFFF",
    font_size=10,
    fill_color="2F5597",
    align_h="center",
    align_v="center",
    wrap_text=True,
)
STYLE_TEXT_LEFT = CellStyle(align_h="left", align_v="center", wrap_text=True)
STYLE_TEXT_CENTER = CellStyle(align_h="center", align_v="center", wrap_text=True)
STYLE_TEXT_TOP = CellStyle(align_h="left", align_v="top", wrap_text=True)
STYLE_INT = CellStyle(align_h="right", align_v="center", num_format="#,##0")
STYLE_FLOAT = CellStyle(align_h="right", align_v="center", num_format="0.00")
STYLE_PCT = CellStyle(align_h="right", align_v="center", num_format="0.00%")
STYLE_TOTAL_LABEL = CellStyle(
    font_bold=True,
    font_color="1F4E78",
    fill_color="D9E1F2",
    align_h="left",
    align_v="center",
)
STYLE_TOTAL_INT = CellStyle(
    font_bold=True,
    font_color="1F4E78",
    fill_color="D9E1F2",
    align_h="right",
    align_v="center",
    num_format="#,##0",
)
STYLE_TOTAL_PCT = CellStyle(
    font_bold=True,
    font_color="1F4E78",
    fill_color="D9E1F2",
    align_h="right",
    align_v="center",
    num_format="0.00%",
)


def _format_criterion_text(correct_metric: str, threshold: float) -> str:
    if correct_metric == "em":
        return f"Exact Match (em == 1 là Đúng; ERR_05 dùng correctness >= {threshold:.2f})"
    if correct_metric == "em_or_correctness":
        return f"Kết hợp EM / Correctness (em == 1 hoặc em == 0 và correctness >= {threshold:.2f} là Đúng)"
    return f"LLM Judge Correctness (correctness >= {threshold:.2f} là Đúng)"


# ---------------------------------------------------------------------------
# Tính toán tổng hợp & kiểm tra chéo 100% tính nhất quán
# ---------------------------------------------------------------------------


def compute_conflict_table(records: list[AnalyzedQuestion]) -> list[dict[str, Any]]:
    """Tính số liệu 4 nhóm xung đột tri thức + dòng tổng cộng cho 1 tập câu hỏi."""
    total_n = len(records)
    rows: list[dict[str, Any]] = []
    total_astute_ok = 0
    total_astute_err = 0

    for group_key, group_label in CONFLICT_GROUPS:
        subset = [r for r in records if r.conflict_group == group_key]
        cnt = len(subset)
        astute_ok = sum(1 for r in subset if r.astute_correct)
        astute_err = cnt - astute_ok
        total_astute_ok += astute_ok
        total_astute_err += astute_err
        rows.append(
            {
                "group_key": group_key,
                "label": group_label,
                "count": cnt,
                "share": (cnt / total_n) if total_n else 0.0,
                "astute_ok": astute_ok,
                "astute_ok_pct": (astute_ok / cnt) if cnt else 0.0,
                "astute_err": astute_err,
                "astute_err_pct": (astute_err / cnt) if cnt else 0.0,
            }
        )

    rows.append(
        {
            "group_key": "TOTAL",
            "label": "Tổng cộng (Total)",
            "count": total_n,
            "share": 1.0 if total_n else 0.0,
            "astute_ok": total_astute_ok,
            "astute_ok_pct": (total_astute_ok / total_n) if total_n else 0.0,
            "astute_err": total_astute_err,
            "astute_err_pct": (total_astute_err / total_n) if total_n else 0.0,
        }
    )
    return rows


def compute_taxonomy_counts(records: list[AnalyzedQuestion]) -> dict[str, int]:
    """Đếm số lượng lỗi ASTUTE theo từng trong 5 mã lỗi."""
    counts = {code: 0 for code, _, _ in ERROR_TAXONOMY_SPECS}
    for rec in records:
        if not rec.astute_correct:
            if rec.error_code not in counts:
                raise AssertionError(f"Mã lỗi không hợp lệ: {rec.error_code}")
            counts[rec.error_code] += 1
    return counts


def validate_consistency(
    records: list[AnalyzedQuestion],
    datasets: list[str],
) -> dict[str, Any]:
    """Kiểm tra chéo 100% tính khớp số liệu giữa 3 bảng phân tích trước khi xuất Excel."""
    total_q = len(records)
    overall_conflict = compute_conflict_table(records)
    overall_groups_sum = sum(r["count"] for r in overall_conflict if r["group_key"] != "TOTAL")
    overall_total_row = overall_conflict[-1]

    if overall_groups_sum != total_q or overall_total_row["count"] != total_q:
        raise AssertionError(
            f"Lệch tổng câu hỏi ở Conflict Summary: groups={overall_groups_sum}, total={total_q}"
        )

    astute_errors = [r for r in records if not r.astute_correct]
    overall_tax = compute_taxonomy_counts(records)
    if sum(overall_tax.values()) != len(astute_errors):
        raise AssertionError(
            f"Lệch tổng lỗi giữa Taxonomy ({sum(overall_tax.values())}) và ASTUTE Errors ({len(astute_errors)})"
        )
    if overall_total_row["astute_err"] != len(astute_errors):
        raise AssertionError(
            f"Lệch tổng lỗi giữa Conflict Summary ({overall_total_row['astute_err']}) và ASTUTE Errors ({len(astute_errors)})"
        )

    ds_q_sum = 0
    ds_err_sum = 0
    per_ds_tax: dict[str, dict[str, int]] = {}
    for ds in datasets:
        ds_records = [r for r in records if r.dataset == ds]
        ds_conflict = compute_conflict_table(ds_records)
        ds_tax = compute_taxonomy_counts(ds_records)
        ds_err_cnt = sum(1 for r in ds_records if not r.astute_correct)

        if sum(r["count"] for r in ds_conflict if r["group_key"] != "TOTAL") != len(ds_records):
            raise AssertionError(f"Lệch tổng câu hỏi trên dataset '{ds}'.")
        if sum(ds_tax.values()) != ds_err_cnt or ds_conflict[-1]["astute_err"] != ds_err_cnt:
            raise AssertionError(f"Lệch tổng lỗi trên dataset '{ds}'.")

        ds_q_sum += len(ds_records)
        ds_err_sum += ds_err_cnt
        per_ds_tax[ds] = ds_tax

    if ds_q_sum != total_q:
        raise AssertionError(f"Tổng số câu các dataset ({ds_q_sum}) != Overall ({total_q}).")
    if ds_err_sum != len(astute_errors):
        raise AssertionError(
            f"Tổng số lỗi các dataset ({ds_err_sum}) != Overall ({len(astute_errors)})."
        )

    for code, _, _ in ERROR_TAXONOMY_SPECS:
        if sum(per_ds_tax[ds][code] for ds in datasets) != overall_tax[code]:
            raise AssertionError(f"Lệch tổng mã lỗi '{code}' giữa các dataset và Overall.")

    return {
        "total_questions": total_q,
        "total_astute_correct": total_q - len(astute_errors),
        "total_astute_errors": len(astute_errors),
        "overall_conflict": overall_conflict,
        "overall_taxonomy": overall_tax,
        "per_dataset_taxonomy": per_ds_tax,
    }


# ---------------------------------------------------------------------------
# Xuất 3 file Excel chuyên sâu
# ---------------------------------------------------------------------------


def export_conflict_analysis_excel(
    records: list[AnalyzedQuestion],
    datasets: list[str],
    output_path: Path,
    correct_metric: str,
    threshold: float,
    input_name: str,
    excel_engine: str = "auto",
) -> Path:
    """Xuất file conflict_analysis.xlsx gồm 2 sheet: Conflict_Summary và Question_Breakdown."""
    wb = _ExcelWorkbook(output_path, engine=excel_engine)

    # ---------------- Sheet 1: Conflict_Summary ----------------
    ws_sum = wb.add_sheet("Conflict_Summary")
    headers = (
        "Nhóm (No RAG vs RAG)",
        "Tổng số câu",
        "Tỷ trọng (%)",
        "ASTUTE Đúng (Số câu)",
        "ASTUTE Đúng (%)",
        "ASTUTE Sai (Số câu)",
        "ASTUTE Sai (%)",
    )
    n_cols = len(headers)

    ws_sum.merge_and_write(
        1,
        1,
        1,
        n_cols,
        "PHÂN TÍCH 4 NHÓM XUNG ĐỘT TRI THỨC (No RAG vs Standard RAG) & HIỆU QUẢ ASTUTE RAG",
        STYLE_BANNER,
    )
    ws_sum.set_row_height(1, 28)

    ws_sum.merge_and_write(
        2,
        1,
        2,
        n_cols,
        f"Nguồn dữ liệu: {input_name} | Tiêu chí Đúng/Sai: {_format_criterion_text(correct_metric, threshold)} | Tổng số câu: {len(records)}",
        STYLE_SUBTITLE,
    )
    ws_sum.set_row_height(2, 22)

    sections: list[tuple[str, list[AnalyzedQuestion]]] = [
        (f"Bảng 1: Overall — Toàn bộ dữ liệu ({len(records)} câu)", records)
    ]
    for idx, ds in enumerate(datasets, start=2):
        ds_recs = [r for r in records if r.dataset == ds]
        sections.append((f"Bảng {idx}: Dataset {_dataset_label(ds)} ({len(ds_recs)} câu)", ds_recs))

    current_row = 4
    for section_title, subset in sections:
        ws_sum.merge_and_write(current_row, 1, current_row, n_cols, section_title, STYLE_SECTION)
        ws_sum.set_row_height(current_row, 24)
        current_row += 1

        for col_idx, title in enumerate(headers, start=1):
            ws_sum.write_cell(current_row, col_idx, title, STYLE_HEADER)
        ws_sum.set_row_height(current_row, 26)
        current_row += 1

        table_rows = compute_conflict_table(subset)
        for row_data in table_rows:
            is_total = row_data["group_key"] == "TOTAL"
            ws_sum.write_cell(
                current_row,
                1,
                row_data["label"],
                STYLE_TOTAL_LABEL if is_total else STYLE_TEXT_LEFT,
            )
            ws_sum.write_cell(
                current_row,
                2,
                row_data["count"],
                STYLE_TOTAL_INT if is_total else STYLE_INT,
            )
            ws_sum.write_cell(
                current_row,
                3,
                row_data["share"],
                STYLE_TOTAL_PCT if is_total else STYLE_PCT,
            )
            ws_sum.write_cell(
                current_row,
                4,
                row_data["astute_ok"],
                STYLE_TOTAL_INT if is_total else STYLE_INT,
            )
            ws_sum.write_cell(
                current_row,
                5,
                row_data["astute_ok_pct"],
                STYLE_TOTAL_PCT if is_total else STYLE_PCT,
            )
            ws_sum.write_cell(
                current_row,
                6,
                row_data["astute_err"],
                STYLE_TOTAL_INT if is_total else STYLE_INT,
            )
            ws_sum.write_cell(
                current_row,
                7,
                row_data["astute_err_pct"],
                STYLE_TOTAL_PCT if is_total else STYLE_PCT,
            )
            ws_sum.set_row_height(current_row, 21)
            current_row += 1

        current_row += 2  # Khoảng trống giữa các bảng

    summary_widths = (44, 15, 15, 22, 18, 22, 18)
    for col_idx, width in enumerate(summary_widths, start=1):
        ws_sum.set_col_width(col_idx, width)

    # ---------------- Sheet 2: Question_Breakdown ----------------
    ws_brk = wb.add_sheet("Question_Breakdown")
    brk_headers = (
        "Dataset",
        "QuestionId",
        "Nhóm 4 loại",
        "Kết quả ASTUTE",
        "Ground Truth",
        "No RAG Answer",
        "Standard RAG Answer",
        "ASTUTE Answer",
    )
    for col_idx, title in enumerate(brk_headers, start=1):
        ws_brk.write_cell(1, col_idx, title, STYLE_HEADER)
    ws_brk.set_row_height(1, 26)

    for row_idx, rec in enumerate(records, start=2):
        status_bg, status_fg = STATUS_COLORS.get(rec.astute_status, ("FFFFFF", "000000"))
        status_style = CellStyle(
            font_bold=True,
            font_color=status_fg,
            fill_color=status_bg,
            align_h="center",
            align_v="top",
            wrap_text=True,
        )
        ws_brk.write_cell(row_idx, 1, rec.dataset_label, CellStyle(align_h="center", align_v="top"))
        ws_brk.write_cell(row_idx, 2, rec.question_id, CellStyle(align_h="left", align_v="top"))
        ws_brk.write_cell(row_idx, 3, rec.conflict_group, CellStyle(align_h="center", align_v="top"))
        ws_brk.write_cell(row_idx, 4, rec.astute_status, status_style)
        ws_brk.write_cell(row_idx, 5, rec.ground_truth_display, STYLE_TEXT_TOP)
        ws_brk.write_cell(row_idx, 6, rec.no_rag_answer, STYLE_TEXT_TOP)
        ws_brk.write_cell(row_idx, 7, rec.std_rag_answer, STYLE_TEXT_TOP)
        ws_brk.write_cell(row_idx, 8, rec.astute_answer, STYLE_TEXT_TOP)

    brk_widths = (13, 18, 22, 24, 34, 40, 40, 44)
    for col_idx, width in enumerate(brk_widths, start=1):
        ws_brk.set_col_width(col_idx, width)
    ws_brk.freeze_panes("A2")
    ws_brk.set_auto_filter(1, 1, max(1, len(records) + 1), len(brk_headers))

    return wb.save()


def export_error_taxonomy_excel(
    records: list[AnalyzedQuestion],
    datasets: list[str],
    output_path: Path,
    correct_metric: str,
    threshold: float,
    input_name: str,
    excel_engine: str = "auto",
) -> Path:
    """Xuất file error_taxonomy.xlsx gồm 2 sheet: Taxonomy_Overall và Taxonomy_By_Dataset."""
    wb = _ExcelWorkbook(output_path, engine=excel_engine)
    total_q = len(records)
    overall_counts = compute_taxonomy_counts(records)
    total_err = sum(overall_counts.values())
    total_ok = total_q - total_err

    # ---------------- Sheet 1: Taxonomy_Overall ----------------
    ws_ov = wb.add_sheet("Taxonomy_Overall")
    ov_headers = (
        "Mã lỗi",
        "Tên nhóm lỗi",
        "Điều kiện nhận diện",
        "Số lượng",
        "Tỷ trọng trên tổng lỗi (%)",
        "Tỷ trọng trên tổng dataset (%)",
    )
    n_ov_cols = len(ov_headers)

    ws_ov.merge_and_write(
        1,
        1,
        1,
        n_ov_cols,
        "PHÂN LOẠI NGUYÊN NHÂN LỖI CỦA ASTUTE RAG (5 NHÓM THEO THỨ TỰ ƯU TIÊN)",
        STYLE_BANNER,
    )
    ws_ov.set_row_height(1, 28)

    err_rate = (total_err / total_q * 100) if total_q else 0.0
    ok_rate = (total_ok / total_q * 100) if total_q else 0.0
    ws_ov.merge_and_write(
        2,
        1,
        2,
        n_ov_cols,
        (
            f"Nguồn: {input_name} | Tiêu chí: {_format_criterion_text(correct_metric, threshold)} | "
            f"Tổng câu: {total_q} | ASTUTE Đúng: {total_ok} ({ok_rate:.2f}%) | "
            f"ASTUTE Sai: {total_err} ({err_rate:.2f}%)"
        ),
        STYLE_SUBTITLE,
    )
    ws_ov.set_row_height(2, 22)

    header_row = 4
    for col_idx, title in enumerate(ov_headers, start=1):
        ws_ov.write_cell(header_row, col_idx, title, STYLE_HEADER)
    ws_ov.set_row_height(header_row, 28)

    row_idx = header_row + 1
    for priority, (code, name, cond_tpl) in enumerate(ERROR_TAXONOMY_SPECS, start=1):
        cnt = overall_counts[code]
        share_err = (cnt / total_err) if total_err else 0.0
        share_all = (cnt / total_q) if total_q else 0.0
        bg, fg = ERROR_CODE_COLORS[code]

        code_style = CellStyle(
            font_bold=True,
            font_color=fg,
            fill_color=bg,
            align_h="left",
            align_v="center",
            wrap_text=True,
        )
        text_tinted = CellStyle(
            font_color="000000",
            fill_color=bg,
            align_h="left",
            align_v="center",
            wrap_text=True,
        )
        int_tinted = CellStyle(
            font_bold=True,
            font_color=fg,
            fill_color=bg,
            align_h="right",
            align_v="center",
            num_format="#,##0",
        )
        pct_tinted = CellStyle(
            font_color="000000",
            fill_color=bg,
            align_h="right",
            align_v="center",
            num_format="0.00%",
        )

        cond_text = f"[Ưu tiên {priority}] " + cond_tpl.format(threshold=threshold)
        ws_ov.write_cell(row_idx, 1, code, code_style)
        ws_ov.write_cell(row_idx, 2, name, text_tinted)
        ws_ov.write_cell(row_idx, 3, cond_text, text_tinted)
        ws_ov.write_cell(row_idx, 4, cnt, int_tinted)
        ws_ov.write_cell(row_idx, 5, share_err, pct_tinted)
        ws_ov.write_cell(row_idx, 6, share_all, pct_tinted)
        ws_ov.set_row_height(row_idx, 30)
        row_idx += 1

    # Hàng Tổng lỗi
    ws_ov.write_cell(row_idx, 1, "TOTAL_ERRORS", STYLE_TOTAL_LABEL)
    ws_ov.write_cell(row_idx, 2, "Tổng lỗi ASTUTE RAG", STYLE_TOTAL_LABEL)
    ws_ov.write_cell(
        row_idx,
        3,
        f"Tổng cộng {total_err} câu ASTUTE trả lời sai trên tổng số {total_q} câu hỏi",
        STYLE_TOTAL_LABEL,
    )
    ws_ov.write_cell(row_idx, 4, total_err, STYLE_TOTAL_INT)
    ws_ov.write_cell(row_idx, 5, 1.0 if total_err else 0.0, STYLE_TOTAL_PCT)
    ws_ov.write_cell(row_idx, 6, (total_err / total_q) if total_q else 0.0, STYLE_TOTAL_PCT)
    ws_ov.set_row_height(row_idx, 24)

    ov_widths = (34, 42, 60, 14, 24, 26)
    for col_idx, width in enumerate(ov_widths, start=1):
        ws_ov.set_col_width(col_idx, width)

    # ---------------- Sheet 2: Taxonomy_By_Dataset ----------------
    ws_ds = wb.add_sheet("Taxonomy_By_Dataset")
    ds_labels = [_dataset_label(ds) for ds in datasets]
    matrix_headers = ["Mã lỗi", "Tên nhóm lỗi"] + ds_labels + ["Overall"]
    n_ds_cols = len(matrix_headers)

    per_ds_records = {ds: [r for r in records if r.dataset == ds] for ds in datasets}
    per_ds_counts = {ds: compute_taxonomy_counts(per_ds_records[ds]) for ds in datasets}
    per_ds_total_err = {ds: sum(per_ds_counts[ds].values()) for ds in datasets}
    per_ds_total_q = {ds: len(per_ds_records[ds]) for ds in datasets}

    ws_ds.merge_and_write(
        1,
        1,
        1,
        n_ds_cols,
        "MA TRẬN PHÂN BỐ NGUYÊN NHÂN LỖI ASTUTE RAG THEO TỪNG DATASET (CROSS-TAB)",
        STYLE_BANNER,
    )
    ws_ds.set_row_height(1, 28)

    # Bảng 1: Số lượng lỗi tuyệt đối
    r = 3
    ws_ds.merge_and_write(r, 1, r, n_ds_cols, "Bảng 1: Số lượng câu lỗi theo Dataset", STYLE_SECTION)
    ws_ds.set_row_height(r, 24)
    r += 1

    for col_idx, title in enumerate(matrix_headers, start=1):
        ws_ds.write_cell(r, col_idx, title, STYLE_HEADER)
    ws_ds.set_row_height(r, 26)
    r += 1

    for code, name, _ in ERROR_TAXONOMY_SPECS:
        bg, fg = ERROR_CODE_COLORS[code]
        code_style = CellStyle(font_bold=True, font_color=fg, fill_color=bg, align_h="left")
        name_style = CellStyle(fill_color=bg, align_h="left", wrap_text=True)
        val_style = CellStyle(fill_color=bg, align_h="right", num_format="#,##0")
        ov_val_style = CellStyle(font_bold=True, font_color=fg, fill_color=bg, align_h="right", num_format="#,##0")

        ws_ds.write_cell(r, 1, code, code_style)
        ws_ds.write_cell(r, 2, name, name_style)
        for idx, ds in enumerate(datasets, start=3):
            ws_ds.write_cell(r, idx, per_ds_counts[ds][code], val_style)
        ws_ds.write_cell(r, n_ds_cols, overall_counts[code], ov_val_style)
        ws_ds.set_row_height(r, 22)
        r += 1

    # Hàng Tổng lỗi
    ws_ds.write_cell(r, 1, "TOTAL_ERRORS", STYLE_TOTAL_LABEL)
    ws_ds.write_cell(r, 2, "Tổng lỗi ASTUTE", STYLE_TOTAL_LABEL)
    for idx, ds in enumerate(datasets, start=3):
        ws_ds.write_cell(r, idx, per_ds_total_err[ds], STYLE_TOTAL_INT)
    ws_ds.write_cell(r, n_ds_cols, total_err, STYLE_TOTAL_INT)
    ws_ds.set_row_height(r, 22)
    r += 1

    # Hàng Tổng số câu & Tỷ lệ lỗi ASTUTE (%) để so sánh bối cảnh
    ws_ds.write_cell(r, 1, "TOTAL_QUESTIONS", STYLE_TEXT_LEFT)
    ws_ds.write_cell(r, 2, "Tổng số câu hỏi", STYLE_TEXT_LEFT)
    for idx, ds in enumerate(datasets, start=3):
        ws_ds.write_cell(r, idx, per_ds_total_q[ds], STYLE_INT)
    ws_ds.write_cell(r, n_ds_cols, total_q, STYLE_INT)
    ws_ds.set_row_height(r, 21)
    r += 1

    ws_ds.write_cell(r, 1, "ERROR_RATE", STYLE_TEXT_LEFT)
    ws_ds.write_cell(r, 2, "Tỷ lệ lỗi ASTUTE (%)", STYLE_TEXT_LEFT)
    for idx, ds in enumerate(datasets, start=3):
        rate = (per_ds_total_err[ds] / per_ds_total_q[ds]) if per_ds_total_q[ds] else 0.0
        ws_ds.write_cell(r, idx, rate, STYLE_PCT)
    ws_ds.write_cell(r, n_ds_cols, (total_err / total_q) if total_q else 0.0, STYLE_PCT)
    ws_ds.set_row_height(r, 21)
    r += 3

    # Bảng 2: Tỷ trọng trên tổng lỗi của từng Dataset (%)
    ws_ds.merge_and_write(
        r,
        1,
        r,
        n_ds_cols,
        "Bảng 2: Tỷ trọng từng nhóm lỗi trên tổng lỗi của mỗi Dataset (%)",
        STYLE_SECTION,
    )
    ws_ds.set_row_height(r, 24)
    r += 1

    for col_idx, title in enumerate(matrix_headers, start=1):
        ws_ds.write_cell(r, col_idx, title, STYLE_HEADER)
    ws_ds.set_row_height(r, 26)
    r += 1

    for code, name, _ in ERROR_TAXONOMY_SPECS:
        bg, fg = ERROR_CODE_COLORS[code]
        code_style = CellStyle(font_bold=True, font_color=fg, fill_color=bg, align_h="left")
        name_style = CellStyle(fill_color=bg, align_h="left", wrap_text=True)
        pct_style = CellStyle(fill_color=bg, align_h="right", num_format="0.00%")
        ov_pct_style = CellStyle(font_bold=True, font_color=fg, fill_color=bg, align_h="right", num_format="0.00%")

        ws_ds.write_cell(r, 1, code, code_style)
        ws_ds.write_cell(r, 2, name, name_style)
        for idx, ds in enumerate(datasets, start=3):
            denom = per_ds_total_err[ds]
            ws_ds.write_cell(r, idx, (per_ds_counts[ds][code] / denom) if denom else 0.0, pct_style)
        ws_ds.write_cell(
            r,
            n_ds_cols,
            (overall_counts[code] / total_err) if total_err else 0.0,
            ov_pct_style,
        )
        ws_ds.set_row_height(r, 22)
        r += 1

    ws_ds.write_cell(r, 1, "TOTAL_PCT", STYLE_TOTAL_LABEL)
    ws_ds.write_cell(r, 2, "Tổng tỷ trọng lỗi (%)", STYLE_TOTAL_LABEL)
    for idx, ds in enumerate(datasets, start=3):
        ws_ds.write_cell(r, idx, 1.0 if per_ds_total_err[ds] else 0.0, STYLE_TOTAL_PCT)
    ws_ds.write_cell(r, n_ds_cols, 1.0 if total_err else 0.0, STYLE_TOTAL_PCT)
    ws_ds.set_row_height(r, 22)

    ws_ds.set_col_width(1, 34)
    ws_ds.set_col_width(2, 42)
    for col_idx in range(3, n_ds_cols + 1):
        ws_ds.set_col_width(col_idx, 15)

    return wb.save()


def _write_error_log_sheet(ws: _ExcelSheet, error_records: list[AnalyzedQuestion]) -> None:
    """Ghi bảng nhật ký chi tiết các câu lỗi ASTUTE RAG với đầy đủ định dạng đọc dễ."""
    headers = (
        "Dataset",
        "QuestionId",
        "Error_Code",
        "Error_Category",
        "Auto_Diagnosis",
        "Retrieval_Precision",
        "Has_Gold_Chunk",
        "Question",
        "Ground_Truth",
        "No_RAG_Answer",
        "Standard_RAG_Answer",
        "ASTUTE_Answer",
        "ASTUTE_EM",
        "ASTUTE_Faithfulness",
        "ASTUTE_Correctness",
        "ASTUTE_Internal_Passage",
        "ASTUTE_Consolidated_Context",
        "Top_Retrieved_Chunks",
    )
    for col_idx, title in enumerate(headers, start=1):
        ws.write_cell(1, col_idx, title, STYLE_HEADER)
    ws.set_row_height(1, 28)

    for row_idx, rec in enumerate(error_records, start=2):
        bg, fg = ERROR_CODE_COLORS.get(rec.error_code or "", ("FFFFFF", "000000"))

        st_center = CellStyle(fill_color=bg, align_h="center", align_v="top", wrap_text=True)
        st_code = CellStyle(
            font_bold=True,
            font_color=fg,
            fill_color=bg,
            align_h="left",
            align_v="top",
            wrap_text=True,
        )
        st_text = CellStyle(fill_color=bg, align_h="left", align_v="top", wrap_text=True)
        st_num = CellStyle(
            fill_color=bg,
            align_h="right",
            align_v="top",
            num_format="0.00",
        )

        ws.write_cell(row_idx, 1, rec.dataset_label, st_center)
        ws.write_cell(row_idx, 2, rec.question_id, st_text)
        ws.write_cell(row_idx, 3, rec.error_code or "", st_code)
        ws.write_cell(row_idx, 4, rec.error_category or "", st_text)
        ws.write_cell(row_idx, 5, rec.auto_diagnosis or "", st_text)
        ws.write_cell(row_idx, 6, round(rec.retrieval_precision, 4), st_num)
        ws.write_cell(row_idx, 7, "TRUE" if rec.has_gold_chunk else "FALSE", st_center)
        ws.write_cell(row_idx, 8, rec.question, st_text)
        ws.write_cell(row_idx, 9, rec.ground_truth_display, st_text)
        ws.write_cell(row_idx, 10, rec.no_rag_answer, st_text)
        ws.write_cell(row_idx, 11, rec.std_rag_answer, st_text)
        ws.write_cell(row_idx, 12, rec.astute_answer, st_text)
        ws.write_cell(row_idx, 13, round(rec.astute_em, 4), st_num)
        if rec.astute_faithfulness is None:
            ws.write_cell(row_idx, 14, "N/A", st_center)
        else:
            ws.write_cell(row_idx, 14, round(rec.astute_faithfulness, 4), st_num)
        ws.write_cell(row_idx, 15, round(rec.astute_correctness, 4), st_num)
        ws.write_cell(row_idx, 16, rec.astute_internal_passage, st_text)
        ws.write_cell(row_idx, 17, rec.astute_consolidated_context, st_text)
        ws.write_cell(row_idx, 18, rec.top_retrieved_chunks, st_text)

    col_widths = (
        12,  # Dataset
        18,  # QuestionId
        32,  # Error_Code
        36,  # Error_Category
        46,  # Auto_Diagnosis
        18,  # Retrieval_Precision
        15,  # Has_Gold_Chunk
        40,  # Question
        34,  # Ground_Truth
        36,  # No_RAG_Answer
        36,  # Standard_RAG_Answer
        42,  # ASTUTE_Answer
        13,  # ASTUTE_EM
        19,  # ASTUTE_Faithfulness
        19,  # ASTUTE_Correctness
        42,  # ASTUTE_Internal_Passage
        58,  # ASTUTE_Consolidated_Context
        64,  # Top_Retrieved_Chunks
    )
    for col_idx, width in enumerate(col_widths, start=1):
        ws.set_col_width(col_idx, width)

    ws.freeze_panes("A2")
    ws.set_auto_filter(1, 1, max(1, len(error_records) + 1), len(headers))


def export_astute_error_logs_excel(
    records: list[AnalyzedQuestion],
    datasets: list[str],
    output_path: Path,
    per_dataset_sheets: bool = True,
    excel_engine: str = "auto",
) -> Path:
    """Xuất file astute_error_logs.xlsx chứa toàn bộ câu hỏi ASTUTE RAG trả lời sai."""
    wb = _ExcelWorkbook(output_path, engine=excel_engine)
    error_records = [r for r in records if not r.astute_correct]

    ws_all = wb.add_sheet("All_ASTUTE_Errors")
    _write_error_log_sheet(ws_all, error_records)

    if per_dataset_sheets and len(datasets) > 1:
        for ds in datasets:
            ds_errors = [r for r in error_records if r.dataset == ds]
            ws_ds = wb.add_sheet(f"Errors_{_dataset_label(ds)}")
            _write_error_log_sheet(ws_ds, ds_errors)

    return wb.save()


def build_analysis_console_summary(
    input_json: Path,
    datasets: list[str],
    stats: dict[str, Any],
    correct_metric: str,
    threshold: float,
) -> str:
    """Tạo tóm tắt phân tích ngoại tuyến in ra console."""
    total_q = stats["total_questions"]
    total_ok = stats["total_astute_correct"]
    total_err = stats["total_astute_errors"]
    ok_pct = (total_ok / total_q * 100) if total_q else 0.0
    err_pct = (total_err / total_q * 100) if total_q else 0.0

    lines = [
        "=== KẾT QUẢ PHÂN TÍCH NGOẠI TUYẾN (OFFLINE ANALYSIS) ===",
        f"File đầu vào : {input_json}",
        f"Tiêu chí     : {_format_criterion_text(correct_metric, threshold)}",
        f"Tổng số câu  : {total_q} | ASTUTE Đúng: {total_ok} ({ok_pct:.2f}%) | ASTUTE Sai: {total_err} ({err_pct:.2f}%)",
        "",
        "[1] Phân bố 4 nhóm xung đột tri thức (Overall):",
    ]
    for row in stats["overall_conflict"]:
        if row["group_key"] == "TOTAL":
            continue
        lines.append(
            f"  - {row['group_key']:<20} | Tổng: {row['count']:>4} ({row['share']*100:5.1f}%) | "
            f"ASTUTE Đúng: {row['astute_ok']:>4} ({row['astute_ok_pct']*100:5.1f}%) | "
            f"ASTUTE Sai: {row['astute_err']:>4} ({row['astute_err_pct']*100:5.1f}%)"
        )

    lines.append("")
    lines.append("[2] Phân loại 5 nhóm nguyên nhân lỗi ASTUTE RAG (Overall):")
    for code, name, _ in ERROR_TAXONOMY_SPECS:
        cnt = stats["overall_taxonomy"][code]
        err_share = (cnt / total_err * 100) if total_err else 0.0
        ds_share = (cnt / total_q * 100) if total_q else 0.0
        lines.append(
            f"  - {code:<36} | {cnt:>4} câu | {err_share:5.1f}% lỗi | {ds_share:5.1f}% tổng"
        )

    if datasets:
        lines.append("")
        lines.append("[3] Số lỗi ASTUTE theo Dataset: " + ", ".join(
            f"{_dataset_label(ds)}={sum(stats['per_dataset_taxonomy'][ds].values())}"
            for ds in datasets
        ))

    return "\n".join(lines)


def run_offline_analysis(
    input_json: str | Path,
    output_dir: str | Path | None = None,
    correct_metric: str = "em_or_correctness",
    threshold: float = 0.8,
    per_dataset_sheets: bool = True,
    excel_engine: str = "auto",
) -> tuple[dict[str, Path], dict[str, Any], str]:
    """Chạy toàn bộ pipeline phân tích ngoại tuyến từ fullresult.json và xuất 3 file Excel."""
    json_path = Path(input_json)
    out_dir = Path(output_dir) if output_dir is not None else json_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    records, datasets, _ = load_and_analyze_fullresult(
        input_json=json_path,
        correct_metric=correct_metric,
        threshold=threshold,
    )
    stats = validate_consistency(records, datasets)

    conflict_path = export_conflict_analysis_excel(
        records=records,
        datasets=datasets,
        output_path=out_dir / "conflict_analysis.xlsx",
        correct_metric=correct_metric,
        threshold=threshold,
        input_name=json_path.name,
        excel_engine=excel_engine,
    )
    taxonomy_path = export_error_taxonomy_excel(
        records=records,
        datasets=datasets,
        output_path=out_dir / "error_taxonomy.xlsx",
        correct_metric=correct_metric,
        threshold=threshold,
        input_name=json_path.name,
        excel_engine=excel_engine,
    )
    logs_path = export_astute_error_logs_excel(
        records=records,
        datasets=datasets,
        output_path=out_dir / "astute_error_logs.xlsx",
        per_dataset_sheets=per_dataset_sheets,
        excel_engine=excel_engine,
    )

    output_paths = {
        "conflict_analysis": conflict_path,
        "error_taxonomy": taxonomy_path,
        "astute_error_logs": logs_path,
    }
    summary_text = build_analysis_console_summary(
        input_json=json_path,
        datasets=datasets,
        stats=stats,
        correct_metric=correct_metric,
        threshold=threshold,
    )
    return output_paths, stats, summary_text


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Phân tích ngoại tuyến (offline analysis) từ fullresult.json để sinh 3 file Excel: "
            "conflict_analysis.xlsx, error_taxonomy.xlsx và astute_error_logs.xlsx."
        )
    )
    parser.add_argument(
        "--input-json",
        required=True,
        help="Đường dẫn tới file fullresult.json cần phân tích.",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Thư mục lưu 3 file Excel đầu ra (mặc định: cùng thư mục chứa --input-json).",
    )
    parser.add_argument(
        "--correct-metric",
        default="em_or_correctness",
        choices=["em", "correctness", "em_or_correctness"],
        help=(
            "Tiêu chí xác định câu trả lời Đúng/Sai: 'em_or_correctness' "
            "(mặc định: em == 1 hoặc em == 0 và correctness >= threshold), 'em' hoặc 'correctness'."
        ),
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.8,
        help=(
            "Ngưỡng điểm correctness (mặc định: 0.8). Dùng cho --correct-metric correctness "
            "và điều kiện phát hiện ERR_05_Format_Mismatch."
        ),
    )
    parser.add_argument(
        "--no-per-dataset-sheets",
        action="store_true",
        help="Chỉ tạo sheet All_ASTUTE_Errors trong astute_error_logs.xlsx (không tách sheet theo từng dataset).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths, _, summary_text = run_offline_analysis(
        input_json=args.input_json,
        output_dir=args.output_dir,
        correct_metric=args.correct_metric,
        threshold=args.threshold,
        per_dataset_sheets=not args.no_per_dataset_sheets,
    )
    print(summary_text)
    print("\nĐã xuất 3 file Excel phân tích:")
    for key, path in paths.items():
        print(f"  - {key}: {path}")


if __name__ == "__main__":
    main()

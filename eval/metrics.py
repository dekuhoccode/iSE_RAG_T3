import re
import string

from schema import format_chunk_text_with_title

# Bổ sung các ký tự dấu câu/gạch nối Unicode phổ biến (en-dash, em-dash, ngoặc cong, dấu ba chấm...)
_EXTRA_PUNCTUATION = frozenset("–—−‐‑‒―‘’“”‚„…·•«»")
_ALL_PUNCTUATION = frozenset(string.punctuation) | _EXTRA_PUNCTUATION


def calc_retrieval_metrics(
    retrieved_doc_ids: list[str],
    target_doc_ids: list[str],
) -> dict[str, float | int]:
    """Tính hit_rate (0 hoặc 1), precision và recall cho 1 câu hỏi ở top-K."""
    if not retrieved_doc_ids or not target_doc_ids:
        return {"hit_rate": 0, "precision": 0.0, "recall": 0.0}

    target_set = set(target_doc_ids)
    unique_retrieved = set(retrieved_doc_ids)

    # Hit Rate@K = 1 nếu có ít nhất 1 doc_id đúng nằm trong top-K, ngược lại = 0
    matched_docs = unique_retrieved & target_set
    hit_rate = 1 if matched_docs else 0

    # Precision@K = số chunk thuộc tài liệu đích / tổng số chunk lấy ra ở top-K
    relevant_count = sum(1 for doc_id in retrieved_doc_ids if doc_id in target_set)
    precision = relevant_count / len(retrieved_doc_ids)

    # Recall@K = số tài liệu đích tìm thấy / tổng số tài liệu đích của câu hỏi
    recall = len(matched_docs) / len(target_set)

    return {
        "hit_rate": hit_rate,
        "precision": precision,
        "recall": recall,
    }


def extract_answer(raw_response: str) -> str:
    """Adapter tách phần trả lời nằm trong thẻ <ANSWER>...</ANSWER> của LLM."""
    if not raw_response:
        return ""

    cleaned = re.sub(r"<think>.*?</think>", "", raw_response, flags=re.DOTALL | re.IGNORECASE)
    matches = [
        m.strip()
        for m in re.findall(r"<ANSWER>(.*?)</ANSWER>", cleaned, flags=re.DOTALL | re.IGNORECASE)
        if m.strip()
    ]
    if matches:
        return matches[-1]
    return cleaned.strip()


def normalize_text(text: str) -> str:
    """Chuẩn hóa văn bản: chữ thường, bỏ dấu câu ASCII/Unicode, bỏ mạo từ (a, an, the) và khoảng trắng thừa."""
    if not text:
        return ""

    # Đưa về chữ thường, chuẩn hóa \xa0 và thay dấu câu (kể cả en-dash/em-dash) bằng khoảng trắng
    text = text.replace("\xa0", " ").lower()
    text = "".join(" " if ch in _ALL_PUNCTUATION else ch for ch in text)

    # Xóa các mạo từ tiếng Anh đứng độc lập
    text = re.sub(r"\b(a|an|the)\b", " ", text)

    # Xóa khoảng trắng thừa
    return " ".join(text.split())


def calc_exact_match(
    prediction: str,
    ground_truth: str,
    aliases: list[str],
) -> int:
    """So khớp prediction với ground_truth và danh sách aliases sau khi chuẩn hóa.

    Trả về 1 nếu khớp hoàn toàn hoặc chứa đáp án đúng (theo ranh giới từ), ngược lại 0.
    """
    clean_pred = extract_answer(prediction)
    norm_pred = normalize_text(clean_pred)
    if not norm_pred:
        return 0

    # Gộp đáp án chuẩn và toàn bộ aliases để đối chiếu
    candidates = [ground_truth] + list(aliases or [])
    for ans in candidates:
        norm_ans = normalize_text(ans)
        if not norm_ans:
            continue
        if norm_pred == norm_ans:
            return 1
        # Kiểm tra chuỗi prediction có chứa trọn vẹn cụm từ đáp án đúng không
        if re.search(rf"(?:^|\s){re.escape(norm_ans)}(?:$|\s)", norm_pred):
            return 1

    return 0


def calc_chunk_contains_answer(
    text: str,
    ground_truth: str,
    aliases: list[str],
    title: str | None = None,
) -> int:
    """Kiểm tra một chunk (kèm tiêu đề nếu mang ngữ nghĩa) có chứa đáp án chuẩn/alias hay không."""
    combined = format_chunk_text_with_title(title, text)
    return calc_exact_match(combined, ground_truth, aliases)

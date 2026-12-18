from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, NotRequired, Protocol, TypedDict, runtime_checkable

# Các tiêu đề giả/ID không mang thông tin thực thể (không nên ghép vào ngữ cảnh truy xuất/LLM)
_NON_INFORMATIVE_TITLE_RE = re.compile(
    r"^(?:bioasq\s+(?:passage|distractor)\s+\d+|rgb\s+(?:negative|distractor)\s*\([^)]*\))$",
    flags=re.IGNORECASE,
)


def is_informative_title(title: str | None) -> bool:
    """Kiểm tra tiêu đề có mang thông tin ngữ nghĩa thực thể thực sự hay không."""
    if not title:
        return False
    cleaned = " ".join(title.strip().split())
    if not cleaned:
        return False
    return _NON_INFORMATIVE_TITLE_RE.match(cleaned) is None


def format_chunk_text_with_title(title: str | None, text: str) -> str:
    """Ghép tiêu đề chuẩn ``Title: <title>`` vào nội dung chunk một cách nhất quán.

    - Bỏ qua các tiêu đề giả dạng ID (ví dụ ``BioASQ Passage 17229322``).
    - Giữ nguyên trọn vẹn phần thân ``text`` (không cắt xén chủ ngữ đầu câu và giữ trọn trọng số
      tự nhiên của đoạn mở đầu bài viết trên BM25/Dense — thực nghiệm trên PopQA cao hơn +5%% Hit@5).
    - Nếu ``text`` đã có sẵn tiền tố ``Title: ...`` thì giữ nguyên, đảm bảo tính lũy đẳng (idempotent).
    """
    body = (text or "").strip()
    if not is_informative_title(title):
        return body

    clean_title = " ".join(str(title).strip().split())
    if body.startswith(f"Title: {clean_title}\n") or body == f"Title: {clean_title}":
        return body
    if not body:
        return f"Title: {clean_title}"

    return f"Title: {clean_title}\n{body}"


@dataclass
class Document:
    """Đại diện cho một bài/section thô đọc từ file Markdown trong tập TriviaQA.

    Attributes:
        doc_id: Mã tài liệu gốc, khớp với ``TargetDocIds`` trong
            ``dataset_triviaqa/triviaqa_50_fixed.json`` (ví dụ: ``"doc0001"`` .. ``"doc0050"``).
        section_idx: Thứ tự bài viết/section theo heading ``# `` bên trong file ``.md``
            (bắt đầu từ 0; nhiều file ``.md`` ghép nhiều bài Wikipedia).
        title: Tiêu đề của section (phần chữ sau ``# ``).
        text: Nội dung văn bản đã làm sạch của section.
        source: Đường dẫn tương đối tới file nguồn
            (ví dụ: ``"dataset_triviaqa/corpus_50_md/doc0001.md"``).
    """

    doc_id: str
    section_idx: int
    title: str
    text: str
    source: str


@dataclass
class Chunk:
    """Đại diện cho một đoạn văn bản (chunk) sau bước chia văn bản.

    Attributes:
        chunk_id: Định danh duy nhất của chunk, dạng ``f"{doc_id}_c{idx:04d}"``.
        doc_id: Mã tài liệu gốc (``"doc0001"`` .. ``"doc0050"``).
        title: Tiêu đề ``# Heading`` chứa chunk này.
        text: Nội dung văn bản của chunk (khớp tên trường với ``RetrievedChunk``).
        start_char: Vị trí ký tự bắt đầu trong ``Document.text``.
        end_char: Vị trí ký tự kết thúc trong ``Document.text``.
    """

    chunk_id: str
    doc_id: str
    title: str
    text: str
    start_char: int
    end_char: int

    def to_dict(self) -> dict[str, Any]:
        """Chuyển ``Chunk`` thành dictionary để ghi 1 dòng JSON vào ``storage/chunk.jsonl``.

        Returns:
            dict[str, Any]: Dictionary chứa đầy đủ 6 trường của chunk.
        """
        return {
            "chunk_id": self.chunk_id,
            "doc_id": self.doc_id,
            "title": self.title,
            "text": self.text,
            "start_char": self.start_char,
            "end_char": self.end_char,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Chunk:
        """Khởi tạo đối tượng ``Chunk`` từ một dictionary đọc từ ``storage/chunk.jsonl``.

        Args:
            data: Dictionary được parse từ một dòng JSON trong ``chunk.jsonl``.

        Returns:
            Chunk: Đối tượng ``Chunk`` đã được ép kiểu chuẩn.
        """
        return cls(
            chunk_id=str(data["chunk_id"]),
            doc_id=str(data["doc_id"]),
            title=str(data["title"]),
            text=str(data["text"]),
            start_char=int(data["start_char"]),
            end_char=int(data["end_char"]),
        )


class RetrievedChunk(TypedDict):
    """Định dạng kết quả truy xuất chung cho phần Retrieval của Người 2.

    Attributes:
        chunk_id: Định danh duy nhất của chunk được truy xuất.
        doc_id: Mã tài liệu gốc để đối chiếu với ``TargetDocIds`` khi đánh giá.
        title: Tiêu đề ``# Heading`` gốc của tài liệu chứa chunk (tùy chọn để tương thích checkpoint cũ).
        text: Nội dung văn bản của chunk.
        score: Điểm tương đồng đã chuẩn hóa về thang ``[0.0, 1.0]``.
        raw_score: Điểm gốc chưa chuẩn hóa (Cosine Similarity, Okapi BM25 hoặc Hybrid RRF).
    """

    chunk_id: str
    doc_id: str
    title: NotRequired[str]
    text: str
    score: float
    raw_score: NotRequired[float]


@runtime_checkable
class BM25IndexProtocol(Protocol):
    """Hợp đồng (interface) cho chỉ mục BM25 tự rebuild trên RAM từ ``chunk.jsonl``.

    Người 1 chịu trách nhiệm ``tokenize()`` và ``build_from_chunks()`` để điền
    đầy đủ 5 thuộc tính dữ liệu bên dưới; Người 2 dùng trực tiếp chúng để viết
    logic ``search`` theo công thức BM25 mong muốn.
    """

    chunks: list[Chunk]
    inverted_index: dict[str, list[tuple[int, int]]]
    idf: dict[str, float]
    doc_lens: list[int]
    avgdl: float

    def tokenize(self, text: str) -> list[str]:
        """Tách từ và chuẩn hóa văn bản thành danh sách token dùng chung cho build và query."""
        ...

    def build_from_chunks(self, chunks: list[Chunk]) -> None:
        """Rebuild toàn bộ cấu trúc chỉ mục BM25 trên RAM từ danh sách ``Chunk``."""
        ...


@dataclass
class EvalSample:
    question_id: str
    question: str
    ground_truth: str            
    aliases: list[str]           
    relevant_doc_ids: list[str]  

def load_eval_samples(filepath: str) -> list[EvalSample]:
    with open(filepath, "r", encoding="utf-8") as f:
        raw_data = json.load(f)["Data"]
    
    samples = []
    for item in raw_data:
        ans = item["Answer"]
        # Gộp Value và Aliases, loại bỏ trùng lặp
        all_aliases = list(set([ans["Value"]] + ans.get("Aliases", [])))
        
        samples.append(EvalSample(
            question_id=item["QuestionId"],
            question=item["Question"].strip('"'), # Làm sạch dấu ngoặc kép thừa nếu có
            ground_truth=ans["Value"],
            aliases=all_aliases,
            relevant_doc_ids=item["TargetDocIds"]
        ))
    return samples
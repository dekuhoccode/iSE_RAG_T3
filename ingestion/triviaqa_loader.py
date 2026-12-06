from __future__ import annotations

from schema import Document
from pathlib import Path
import re


def clean_text(text: str) -> str:
    """Làm sạch văn bản thô đọc từ file Markdown của tập TriviaQA.

    Args:
        text: Chuỗi văn bản thô đọc từ file ``.md``.

    Returns:
        str: Chuỗi văn bản đã được làm sạch.
    """
    # TODO: Thay ký tự non-breaking space (\xa0) thành khoảng trắng thường.
    # TODO: Chuẩn hóa xuống dòng (\r\n, \r -> \n).
    text = text.replace("\r\n", "\n").replace("\r","\n")
    # TODO: Gộp nhiều khoảng trắng liên tiếp trên cùng dòng và thu gọn >2 dòng trống liên tiếp thành \n\n.
    text = re.sub(r"[ \t]+", " ", text)
    # TODO: Xóa khoảng trắng thừa đầu/cuối (.strip()) và trả về chuỗi sạch.
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_corpus_documents(
    corpus_dir: str = "dataset_triviaqa/corpus_50_md",
) -> list[Document]:
    """Đọc toàn bộ 50 file Markdown trong corpus TriviaQA và tách thành danh sách ``Document``.

    Args:
        corpus_dir: Đường dẫn thư mục chứa các file ``doc0001.md`` .. ``doc0050.md``.

    Returns:
        list[Document]: Danh sách các ``Document`` đã làm sạch.
    """
    base = Path(corpus_dir) 
    if not base.is_dir(): 
        raise FileNotFoundError("Không tìm thấy folder chứa dataset") 
    # TODO: Duyệt tất cả file *.md trong corpus_dir theo thứ tự tên tăng dần (sorted).
    documents: list[Document] = []

    for path in sorted(base.glob("*.md")):
        doc_id = path.stem
        source = path.as_posix() # Chuẩn hóa path thành "\" thay vì "/"
        raw = path.read_text(encoding="utf-8")

        sections = re.split(r"(?m)^(?=# )", raw)
        section_idx = 0

        for sec in sections:
            sec = sec.strip()
            if not sec:
                continue

            lines = sec.splitlines()
            if lines[0].startswith("# "):
                title = lines[0][2:].strip()
                body = "\n".join(lines[1:]).strip()
            else:
                title = ""
                body = sec

            cleaned = clean_text(body)
            if not cleaned:
                continue

            documents.append(
                Document(
                    doc_id=doc_id,
                    section_idx=section_idx,
                    title=title,
                    text=cleaned,
                    source = source
                )
            )
            section_idx += 1
    # TODO: Lấy doc_id = path.stem (ví dụ "doc0001" .. "doc0050").
    # TODO: Tách nội dung file theo dòng tiêu đề cấp 1 ("# ") để mỗi section thành 1 Document (section_idx, title).
    # TODO: Gọi clean_text() cho nội dung từng section, bỏ qua section rỗng và trả về list[Document].
    return documents

from __future__ import annotations

from schema import Document


def clean_text(text: str) -> str:
    """Làm sạch văn bản thô đọc từ file Markdown của tập TriviaQA.

    Args:
        text: Chuỗi văn bản thô đọc từ file ``.md``.

    Returns:
        str: Chuỗi văn bản đã được làm sạch.
    """
    raise NotImplementedError


def load_corpus_documents(
    corpus_dir: str = "dataset_triviaqa/corpus_50_md",
) -> list[Document]:
    """Đọc toàn bộ 50 file Markdown trong corpus TriviaQA và tách thành danh sách ``Document``.

    Args:
        corpus_dir: Đường dẫn thư mục chứa các file ``doc0001.md`` .. ``doc0050.md``.

    Returns:
        list[Document]: Danh sách các ``Document`` đã làm sạch.
    """
    raise NotImplementedError

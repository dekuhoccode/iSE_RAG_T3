from __future__ import annotations

from schema import Chunk


class BM25Index:
    """Chỉ mục BM25 tự rebuild trên RAM từ ``chunk.jsonl`` (không lưu file cứng, không chứa ``search``)."""

    def __init__(self) -> None:
        """Khởi tạo các cấu trúc dữ liệu chỉ mục BM25 rỗng trên RAM."""
        self.chunks: list[Chunk] = []
        self.inverted_index: dict[str, list[tuple[int, int]]] = {}
        self.idf: dict[str, float] = {}
        self.doc_lens: list[int] = []
        self.avgdl: float = 0.0

    def tokenize(self, text: str) -> list[str]:
        """Tách từ và chuẩn hóa văn bản thành danh sách token cho BM25.

        Lưu ý:
            Người 1 dùng hàm này trong ``build_from_chunks()``, và Người 2 gọi lại
            đúng hàm này cho ``query`` khi viết hàm ``search`` để tránh lệch tokenizer.

        Args:
            text: Chuỗi văn bản đầu vào (nội dung chunk hoặc câu hỏi truy vấn).

        Returns:
            list[str]: Danh sách token viết thường (chữ/số, có thể bỏ stopwords).
        """
        raise NotImplementedError

    def build_from_chunks(self, chunks: list[Chunk]) -> None:
        """Rebuild toàn bộ cấu trúc chỉ mục BM25 trên RAM từ danh sách ``Chunk``.

        Args:
            chunks: Danh sách ``Chunk`` đọc từ ``IndexStore.load_chunks()``
                (tức từ ``storage/chunk.jsonl``).

        Returns:
            None
        """
        raise NotImplementedError

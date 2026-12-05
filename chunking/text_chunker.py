from __future__ import annotations

from schema import Chunk, Document


class TextChunker:
    """Bộ chia văn bản từ ``Document`` thành các ``Chunk`` theo kích thước và độ gối (overlap)."""

    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 150) -> None:
        """Khởi tạo cấu hình chia chunk.

        Args:
            chunk_size: Độ dài tối đa của mỗi chunk (tính theo số ký tự).
            chunk_overlap: Số ký tự gối đầu giữa hai chunk liên tiếp
                (yêu cầu ``0 <= chunk_overlap < chunk_size``).
        """
        self.chunk_size: int = chunk_size
        self.chunk_overlap: int = chunk_overlap

    def chunk_document(
        self,
        doc: Document,
        start_chunk_idx: int = 0,
    ) -> list[Chunk]:
        """Chia một ``Document`` thành danh sách các ``Chunk`` có overlap.

        Args:
            doc: Đối tượng ``Document`` đầu vào.
            start_chunk_idx: Chỉ số bắt đầu để đánh số ``chunk_id`` trong ``doc.doc_id``.

        Returns:
            list[Chunk]: Danh sách các ``Chunk`` được tạo từ ``doc``.
        """
        raise NotImplementedError

    def chunk_documents(self, docs: list[Document]) -> list[Chunk]:
        """Chia toàn bộ danh sách ``Document`` thành một danh sách ``Chunk`` phẳng.

        Args:
            docs: Danh sách ``Document`` đầu vào từ ``load_corpus_documents()``.

        Returns:
            list[Chunk]: Toàn bộ danh sách ``Chunk`` của tập dữ liệu.
        """
        raise NotImplementedError

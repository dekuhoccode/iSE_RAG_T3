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
        # TODO: Kiểm tra điều kiện 0 <= chunk_overlap < chunk_size (raise ValueError nếu không hợp lệ).
        if chunk_size <= 0:
            raise ValueError("Chunk_size phai lon hon 0")
        if not (0 <= chunk_overlap < chunk_size):
            raise ValueError("chunk overlap khong hop le")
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
        chunks: list[Chunk] = []
        # TODO: Trượt cửa sổ kích thước self.chunk_size với độ gối self.chunk_overlap trên doc.text.
        text = doc.text
        if not text.strip():
            return []
        n = len(text)

        start = 0
        idx = start_chunk_idx
        while start < n:
            max_end = min(start + self.chunk_size, n)

            if max_end == n:
                end = n
            else:
                min_cut = start + max(self.chunk_overlap + 1, self.chunk_size // 2)
                end = max_end
                for sep, keep_len in (("\n\n", 0), (". ", 1), (" ", 0)): #keep_len là số ký tự muốn giữ lại ở cuối chunk
                    pos = text.rfind(sep, min_cut, max_end)
                    if pos != -1:
                        end = pos + keep_len
                        break
            chunk_text = text[start:end]
            chunk_id = f"{doc.doc_id}_c{idx:04d}"

            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc.doc_id,
                    title=doc.title,
                    text=chunk_text,
                    start_char=start,
                    end_char=end
                )
            )
            
            idx += 1
            
            if end >= n:
                break

            next_start = end - self.chunk_overlap
            start = next_start if next_start > start else end

        return chunks



        # TODO: Ưu tiên cắt tại ranh giới tự nhiên gần cuối cửa sổ (\n\n, ". ", hoặc khoảng trắng) để không cắt đứt giữa từ.
        # TODO: Tạo Chunk với chunk_id = f"{doc.doc_id}_c{idx:04d}", doc_id, title, text, start_char, end_char.
        # TODO: Tăng chỉ số chunk và lặp đến hết văn bản, trả về list[Chunk].

    def chunk_documents(self, docs: list[Document]) -> list[Chunk]:
        """Chia toàn bộ danh sách ``Document`` thành một danh sách ``Chunk`` phẳng.

        Args:
            docs: Danh sách ``Document`` đầu vào từ ``load_corpus_documents()``.

        Returns:
            list[Chunk]: Toàn bộ danh sách ``Chunk`` của tập dữ liệu.
        """
        # TODO: Duy trì bộ đếm chunk riêng theo từng doc.doc_id (dict[str, int]) để tránh trùng chunk_id khi 1 file .md có nhiều section.
        counters: dict[str, int] = {}
        all_chunks: list[Chunk] = []
        # TODO: Duyệt từng doc trong docs, gọi self.chunk_document(doc, start_chunk_idx=...) và cập nhật bộ đếm.
        for doc in docs:
            cur_idx = counters.get(doc.doc_id, 0)
            doc_chunks = self.chunk_document(doc,
                                             start_chunk_idx=cur_idx)
            counters[doc.doc_id] = cur_idx + len(doc_chunks)
            all_chunks.extend(doc_chunks)
        # TODO: Gộp và trả về toàn bộ list[Chunk].
        return all_chunks

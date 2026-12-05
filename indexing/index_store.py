from __future__ import annotations

from pathlib import Path

import numpy as np

from schema import Chunk


class IndexStore:
    """Quản lý lưu và đọc cố định đúng 2 file index: ``chunk.jsonl`` và ``embed.npz``."""

    def __init__(self, index_dir: str = "storage") -> None:
        """Khởi tạo đường dẫn thư mục và 2 file lưu trữ cố định.

        Args:
            index_dir: Thư mục lưu 2 file ``chunk.jsonl`` và ``embed.npz``
                (mặc định ``"storage"``).
        """
        self.index_dir: Path = Path(index_dir)
        self.chunk_path: Path = self.index_dir / "chunk.jsonl"
        self.embed_path: Path = self.index_dir / "embed.npz"

    def save_chunks(self, chunks: list[Chunk]) -> None:
        """Ghi danh sách ``Chunk`` ra file cố định ``chunk.jsonl``.

        Args:
            chunks: Danh sách ``Chunk`` cần lưu.

        Returns:
            None
        """
        raise NotImplementedError

    def load_chunks(self) -> list[Chunk]:
        """Đọc danh sách ``Chunk`` từ file ``chunk.jsonl``.

        Returns:
            list[Chunk]: Danh sách ``Chunk`` theo đúng thứ tự dòng trong ``self.chunk_path``.
        """
        raise NotImplementedError

    def save_embeddings(self, chunk_ids: list[str], vectors: np.ndarray) -> None:
        """Chuẩn hóa và lưu ma trận embedding nhận từ Người B vào ``embed.npz``.

        Args:
            chunk_ids: Danh sách ID độ dài ``N`` tương ứng từng hàng của ``vectors``.
            vectors: Ma trận embedding shape ``(N, D)`` nhận từ Người B.

        Returns:
            None
        """
        raise NotImplementedError

    def load_embeddings(self) -> tuple[list[str], np.ndarray]:
        """Đọc ``chunk_ids`` và ma trận ``vectors`` từ file ``embed.npz``.

        Returns:
            tuple[list[str], np.ndarray]: Bộ ``(chunk_ids, vectors)`` với ``vectors``
            kiểu ``np.float32`` có shape ``(N, D)``.
        """
        raise NotImplementedError

    def load_all(self) -> tuple[list[Chunk], np.ndarray]:
        """Đọc cả ``chunk.jsonl`` và ``embed.npz``, căn khớp đúng thứ tự 1-1 theo ``chunk_id``.

        Returns:
            tuple[list[Chunk], np.ndarray]: Bộ ``(chunks, vectors)`` đã căn khớp 1-1.
        """
        raise NotImplementedError

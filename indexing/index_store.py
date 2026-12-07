from __future__ import annotations

from pathlib import Path

import numpy as np

from schema import Chunk

import json 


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
        self.index_dir.mkdir(parents= True, exist_ok= True)
        with self.chunk_path.open("w", encoding="utf-8") as f:
            for chunk in chunks:
                line = json.dumps(chunk.to_dict(), ensure_ascii=False)
                f.write(line + "\n")

    def load_chunks(self) -> list[Chunk]:
        """Đọc danh sách ``Chunk`` từ file ``chunk.jsonl``.

        Returns:
            list[Chunk]: Danh sách ``Chunk`` theo đúng thứ tự dòng trong ``self.chunk_path``.
        """

        if not self.chunk_path.exists(): raise FileNotFoundError("Khong tim thay file hop le")
        chunks: list[Chunk] = []
        with self.chunk_path.open("r", encoding="utf-8") as f:
            for raw_line in f:
                line = raw_line.strip()
                if not line: continue
                chunks.append(Chunk.from_dict(json.loads(line)))
        return chunks

    def save_embeddings(self, chunk_ids: list[str], vectors: np.ndarray) -> None:
        """Chuẩn hóa và lưu ma trận embedding nhận từ Người B vào ``embed.npz``.

        Args:
            chunk_ids: Danh sách ID độ dài ``N`` tương ứng từng hàng của ``vectors``.
            vectors: Ma trận embedding shape ``(N, D)`` nhận từ Người B.

        Returns:
            None
        """
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.ndim != 2: raise ValueError("vectors.ndim != 2")

        if len(chunk_ids) != arr.shape[0]:
            raise ValueError("so luong chunk khong trung khop")
        if len(set(chunk_ids)) != len(chunk_ids): # set(chunk_ids) chỉ giữ lại các id chunk phân biệt
            raise ValueError("co xuat hien viec trung id chunk")

        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms = np.clip(norms, np.float32(1e-12), None)
        normalized = (arr / norms).astype(np.float32, copy=False)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.embed_path, chunk_ids=np.asarray(chunk_ids, dtype=str), vectors=normalized)

        


    def load_embeddings(self) -> tuple[list[str], np.ndarray]:
        """Đọc ``chunk_ids`` và ma trận ``vectors`` từ file ``embed.npz``.

        Returns:
            tuple[list[str], np.ndarray]: Bộ ``(chunk_ids, vectors)`` với ``vectors``
            kiểu ``np.float32`` có shape ``(N, D)``.
        """
        if not self.embed_path.exists():
            raise FileNotFoundError("Khong tim thay file luu embedding")
        with np.load(self.embed_path) as data:
            chunk_ids: list[str] = [str(cid) for cid in data["chunk_ids"].tolist()]
            vectors: np.ndarray = np.asarray(data["vectors"], dtype=np.float32)

        return chunk_ids, vectors

    def load_all(self) -> tuple[list[Chunk], np.ndarray]:
        """Đọc cả ``chunk.jsonl`` và ``embed.npz``, căn khớp đúng thứ tự 1-1 theo ``chunk_id``.

        Returns:
            tuple[list[Chunk], np.ndarray]: Bộ ``(chunks, vectors)`` đã căn khớp 1-1.
        """
        chunks = self.load_chunks()
        embed_ids, vectors = self.load_embeddings()

        id_to_row = {cid: idx for idx, cid in enumerate(embed_ids)}
        chunk_id_list = [c.chunk_id for c in chunks]

        if len(chunk_id_list) != len(set(chunk_id_list)):
            raise ValueError("Co chunk_id trung lap trong chunk.jsonl")
        if len(embed_ids) != len(id_to_row) or len(embed_ids) != vectors.shape[0]:
            raise ValueError("Du lieu embed.npz khong hop le hoac trung chunk_id")
        if set(chunk_id_list) != set(embed_ids):
            raise ValueError("Tap chunk_id giua chunk.jsonl va embed.npz khong khop 1-1")

        order = [id_to_row[c.chunk_id] for c in chunks]
        aligned_vectors = np.asarray(vectors[order], dtype= np.float32)

        return chunks, aligned_vectors

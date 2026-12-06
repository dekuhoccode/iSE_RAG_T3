import time
from pathlib import Path

import numpy as np

from chunking import TextChunker
from indexing import IndexStore
from ingestion import load_corpus_documents
from retrieval import RetrievalClient
from schema import Chunk, EvalSample, load_eval_samples


def load_test_samples(
    eval_data_path: str,
    max_samples: int | None = None,
) -> list[EvalSample]:
    """Đọc danh sách câu hỏi đánh giá từ file JSON chuẩn TriviaQA."""
    samples = load_eval_samples(eval_data_path)
    if max_samples is not None:
        return samples[:max_samples]
    return samples


def load_chunks(
    index_dir: str = "storage",
    corpus_dir: str = "dataset_triviaqa/corpus_50_md",
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[Chunk]:
    """Đọc chunks từ IndexStore; nếu chưa có file chunk.jsonl thì gọi ingestion + chunking."""
    store = IndexStore(index_dir=index_dir)
    if store.chunk_path.is_file():
        print(f"[1/4] Đang đọc chunks từ '{store.chunk_path}'...")
        return store.load_chunks()

    print(
        f"[1/4] Chưa có '{store.chunk_path}', gọi ingestion & chunking từ '{corpus_dir}'..."
    )
    docs = load_corpus_documents(corpus_dir)
    return TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap).chunk_documents(docs)


def load_vectors(
    chunks: list[Chunk],
    retrieval_client: RetrievalClient,
    index_dir: str = "storage",
    output_dir: str = "outputs",
    batch_size: int = 20,
    request_delay: float = 0.0,
    resume: bool = True,
) -> np.ndarray:
    """Đọc vector từ IndexStore; nếu chưa có embed.npz thì gọi API embed có lưu checkpoint."""
    store = IndexStore(index_dir=index_dir)
    if store.embed_path.is_file():
        print(f"[1/4] Đang đọc embeddings từ '{store.embed_path}'...")
        _, vectors = store.load_embeddings()
        return vectors

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    ckpt_vec_path = out_path / "checkpoint_embeddings.npy"
    ckpt_ids_path = out_path / "checkpoint_chunk_ids.txt"
    chunk_ids = [c.chunk_id for c in chunks]

    all_vectors: list[list[float]] = []
    start_idx = 0

    # Khôi phục các vector đã embed trước đó nếu khớp danh sách chunk_id
    if resume and ckpt_vec_path.is_file() and ckpt_ids_path.is_file():
        saved_ids = ckpt_ids_path.read_text(encoding="utf-8").splitlines()
        if saved_ids == chunk_ids:
            saved_arr = np.load(ckpt_vec_path)
            if saved_arr.ndim == 2 and len(saved_arr) <= len(chunks):
                all_vectors = saved_arr.tolist()
                start_idx = len(all_vectors)
                print(
                    f"[1/4] Tiếp tục embed từ checkpoint: đã có {start_idx}/{len(chunks)} chunks."
                )

    if start_idx == 0:
        ckpt_ids_path.write_text("\n".join(chunk_ids), encoding="utf-8")
        print(
            f"[1/4] Chưa có '{store.embed_path}', đang gọi API embed cho {len(chunks)} chunks "
            f"(batch_size={batch_size})..."
        )

    texts = [c.text for c in chunks]
    for start in range(start_idx, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        batch_embs = retrieval_client.ai_client.embed(
            batch, model=retrieval_client.embedding_model
        )
        all_vectors.extend(batch_embs)

        # Lưu checkpoint ngay sau mỗi batch để không mất dữ liệu nếu dừng giữa chừng
        np.save(ckpt_vec_path, np.asarray(all_vectors, dtype=np.float32))

        done_count = start + len(batch)
        if done_count % 200 == 0 or done_count == len(texts):
            print(f"      Đã embed {done_count}/{len(texts)} chunks")
        if request_delay > 0 and start + batch_size < len(texts):
            time.sleep(request_delay)

    return np.asarray(all_vectors, dtype=np.float32)


def load_chunks_and_vectors(
    retrieval_client: RetrievalClient,
    index_dir: str = "storage",
    corpus_dir: str = "dataset_triviaqa/corpus_50_md",
    output_dir: str = "outputs",
    chunk_size: int = 800,
    chunk_overlap: int = 150,
    batch_size: int = 20,
    request_delay: float = 0.0,
    resume: bool = True,
) -> tuple[list[Chunk], np.ndarray]:
    """Đọc đồng bộ (chunks, vectors) từ IndexStore nếu đã có sẵn cả 2 file index."""
    store = IndexStore(index_dir=index_dir)
    if store.chunk_path.is_file() and store.embed_path.is_file():
        print(f"[1/4] Đang đọc chunks và embeddings từ '{Path(index_dir)}'...")
        return store.load_all()

    chunks = load_chunks(
        index_dir=index_dir,
        corpus_dir=corpus_dir,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    vectors = load_vectors(
        chunks=chunks,
        retrieval_client=retrieval_client,
        index_dir=index_dir,
        output_dir=output_dir,
        batch_size=batch_size,
        request_delay=request_delay,
        resume=resume,
    )
    return chunks, vectors

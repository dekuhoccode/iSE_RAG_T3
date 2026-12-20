import time
from pathlib import Path

import numpy as np

from chunking import TextChunker
from indexing import IndexStore
from ingestion import load_corpus_documents
from retrieval import RetrievalClient
from schema import Chunk, EvalSample, format_chunk_text_with_title, load_eval_samples

DATASET_CONFIGS: dict[str, dict[str, str]] = {
    "nq": {
        "display_name": "NQ",
        "eval_path": "astute_rag_benchmarks/nq/nq_100.json",
        "corpus_dir": "astute_rag_benchmarks/nq/corpus_100_md",
    },
    "triviaqa": {
        "display_name": "TriviaQA",
        "eval_path": "astute_rag_benchmarks/triviaqa/triviaqa_100.json",
        "corpus_dir": "astute_rag_benchmarks/triviaqa/corpus_100_md",
    },
    "bioasq": {
        "display_name": "BioASQ",
        "eval_path": "astute_rag_benchmarks/bioasq/bioasq_100.json",
        "corpus_dir": "astute_rag_benchmarks/bioasq/corpus_100_md",
    },
    "popqa": {
        "display_name": "PopQA",
        "eval_path": "astute_rag_benchmarks/popqa/popqa_100.json",
        "corpus_dir": "astute_rag_benchmarks/popqa/corpus_100_md",
    },
    "asqa": {
        "display_name": "ASQA",
        "eval_path": "astute_rag_benchmarks/asqa/asqa_100.json",
        "corpus_dir": "astute_rag_benchmarks/asqa/corpus_100_md",
    },
    "rgb": {
        "display_name": "RGB",
        "eval_path": "astute_rag_benchmarks/rgb/rgb_100.json",
        "corpus_dir": "astute_rag_benchmarks/rgb/corpus_100_md",
    },
}

WIKI18_DATASET_CONFIGS: dict[str, dict[str, str]] = {
    "nq": {
        "display_name": "NQ",
        "eval_path": "wiki18_benchmarks/nq/nq_100.json",
        "corpus_dir": "wiki18_benchmarks/nq/corpus_100_md",
    },
    "triviaqa": {
        "display_name": "TriviaQA",
        "eval_path": "wiki18_benchmarks/triviaqa/triviaqa_100.json",
        "corpus_dir": "wiki18_benchmarks/triviaqa/corpus_100_md",
    },
    "bioasq": {
        "display_name": "BioASQ",
        "eval_path": "wiki18_benchmarks/bioasq/bioasq_100.json",
        "corpus_dir": "wiki18_benchmarks/bioasq/corpus_100_md",
    },
    "bioasq_short": {
        "display_name": "BioASQ-Short",
        "eval_path": "wiki18_benchmarks/bioasq_short/bioasq_short_100.json",
        "corpus_dir": "wiki18_benchmarks/bioasq_short/corpus_100_md",
    },
    "popqa": {
        "display_name": "PopQA",
        "eval_path": "wiki18_benchmarks/popqa/popqa_100.json",
        "corpus_dir": "wiki18_benchmarks/popqa/corpus_100_md",
    },
}

BENCHMARK_SUITES: dict[str, dict[str, dict[str, str]]] = {
    "astute": DATASET_CONFIGS,
    "wiki18": WIKI18_DATASET_CONFIGS,
}


def list_supported_datasets(suite: str = "astute") -> list[str]:
    """Liệt kê tên các dataset hợp lệ thuộc một bộ benchmark (``astute`` hoặc ``wiki18``)."""
    suite_key = suite.strip().lower()
    if suite_key not in BENCHMARK_SUITES:
        supported_suites = ", ".join(BENCHMARK_SUITES.keys())
        raise ValueError(f"Benchmark suite '{suite}' không hợp lệ. Hỗ trợ: {supported_suites}")
    return list(BENCHMARK_SUITES[suite_key].keys())


def get_dataset_config(dataset_name: str, suite: str = "astute") -> dict[str, str]:
    """Lấy cấu hình đường dẫn của từng benchmark theo tên dataset và bộ benchmark (``suite``)."""
    suite_key = suite.strip().lower()
    if suite_key not in BENCHMARK_SUITES:
        supported_suites = ", ".join(BENCHMARK_SUITES.keys())
        raise ValueError(f"Benchmark suite '{suite}' không hợp lệ. Hỗ trợ: {supported_suites}")

    configs = BENCHMARK_SUITES[suite_key]
    key = dataset_name.strip().lower()
    if key not in configs:
        supported = ", ".join(configs.keys())
        raise ValueError(
            f"Dataset '{dataset_name}' không hợp lệ cho suite '{suite_key}'. Hỗ trợ: {supported}"
        )
    return configs[key]


def load_test_samples(
    eval_data_path: str,
    max_samples: int | None = None,
) -> list[EvalSample]:
    """Đọc danh sách câu hỏi đánh giá từ file JSON chuẩn benchmark."""
    samples = load_eval_samples(eval_data_path)
    if max_samples is not None:
        return samples[:max_samples]
    return samples


def load_chunks(
    index_dir: str = "storage",
    corpus_dir: str = "astute_rag_benchmarks/triviaqa/corpus_100_md",
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[Chunk]:
    """Đọc chunks từ IndexStore; nếu chưa có file chunk.jsonl thì gọi ingestion + chunking."""
    store = IndexStore(index_dir=index_dir)
    if store.chunk_path.is_file():
        print(f"  [Loader] Đang đọc chunks từ '{store.chunk_path}'...")
        return store.load_chunks()

    print(f"  [Loader] Chưa có '{store.chunk_path}', gọi ingestion & chunking từ '{corpus_dir}'...")
    docs = load_corpus_documents(corpus_dir)
    return TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap).chunk_documents(docs)


def load_vectors(
    chunks: list[Chunk],
    retrieval_client: RetrievalClient,
    index_dir: str = "storage",
    checkpoint_dir: str | Path = "outputs/checkpoints",
    batch_size: int = 20,
    request_delay: float = 0.0,
    resume: bool = True,
    include_title: bool = True,
) -> np.ndarray:
    """Đọc vector từ IndexStore; nếu chưa có embed.npz thì gọi API embed có lưu checkpoint."""
    store = IndexStore(index_dir=index_dir)
    if store.embed_path.is_file():
        print(f"  [Loader] Đang đọc embeddings từ '{store.embed_path}'...")
        _, vectors = store.load_embeddings()
        return vectors

    ckpt_path = Path(checkpoint_dir)
    ckpt_path.mkdir(parents=True, exist_ok=True)
    ckpt_vec_path = ckpt_path / "checkpoint_embeddings.npy"
    ckpt_ids_path = ckpt_path / "checkpoint_chunk_ids.txt"
    chunk_ids = [c.chunk_id for c in chunks]

    all_vectors: list[list[float]] = []
    start_idx = 0

    if resume and ckpt_vec_path.is_file() and ckpt_ids_path.is_file():
        saved_ids = ckpt_ids_path.read_text(encoding="utf-8").splitlines()
        if saved_ids == chunk_ids:
            saved_arr = np.load(ckpt_vec_path)
            if saved_arr.ndim == 2 and len(saved_arr) <= len(chunks):
                all_vectors = saved_arr.tolist()
                start_idx = len(all_vectors)
                print(
                    f"  [Loader] Tiếp tục embed từ checkpoint: đã có {start_idx}/{len(chunks)} chunks."
                )

    if start_idx == 0:
        ckpt_ids_path.write_text("\n".join(chunk_ids), encoding="utf-8")
        print(
            f"  [Loader] Chưa có '{store.embed_path}', đang embed {len(chunks)} chunks "
            f"(batch_size={batch_size})..."
        )

    texts = [
        format_chunk_text_with_title(c.title, c.text) if include_title else c.text
        for c in chunks
    ]
    for start in range(start_idx, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        batch_embs = retrieval_client.ai_client.embed(
            batch, model=retrieval_client.embedding_model
        )
        all_vectors.extend(batch_embs)

        np.save(ckpt_vec_path, np.asarray(all_vectors, dtype=np.float32))

        done_count = start + len(batch)
        if done_count % 200 == 0 or done_count == len(texts):
            print(f"           Đã embed {done_count}/{len(texts)} chunks")
        if request_delay > 0 and start + batch_size < len(texts):
            time.sleep(request_delay)

    return np.asarray(all_vectors, dtype=np.float32)


def load_chunks_and_vectors(
    retrieval_client: RetrievalClient,
    index_dir: str = "storage",
    corpus_dir: str = "astute_rag_benchmarks/triviaqa/corpus_100_md",
    checkpoint_dir: str | Path = "outputs/checkpoints",
    chunk_size: int = 800,
    chunk_overlap: int = 150,
    batch_size: int = 20,
    request_delay: float = 0.0,
    resume: bool = True,
) -> tuple[list[Chunk], np.ndarray]:
    """Đọc đồng bộ (chunks, vectors) từ IndexStore nếu đã có sẵn cả 2 file index."""
    store = IndexStore(index_dir=index_dir)
    if store.chunk_path.is_file() and store.embed_path.is_file():
        print(f"  [Loader] Đang đọc chunks và embeddings từ '{Path(index_dir)}'...")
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
        checkpoint_dir=checkpoint_dir,
        batch_size=batch_size,
        request_delay=request_delay,
        resume=resume,
    )
    return chunks, vectors

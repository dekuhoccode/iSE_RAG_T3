import json
from pathlib import Path

import numpy as np

from chunking import TextChunker
from eval.metrics import calc_exact_match, calc_retrieval_metrics, extract_answer
from eval.reporter import export_all_reports
from generation import GenerationClient
from ingestion import load_corpus_documents
from retrieval import RetrievalClient
from schema import Chunk, RetrievedChunk, load_eval_samples

#CẤU HÌNH ĐƯỜNG DẪN & THAM SỐ
EVAL_DATA_PATH = "dataset_triviaqa/triviaqa_50_fixed.json"
CORPUS_DIR = "dataset_triviaqa/corpus_50_md"
CHUNKS_PATH = "storage/chunk.jsonl"
EMBEDDINGS_PATH = "storage/embed.npz"
OUTPUT_DIR = "outputs"

TOP_K = 5
RAG_RETRIEVAL_METHOD = "auto"
ASTUTE_ITERATIONS = 1      
EMBED_BATCH_SIZE = 25    
MAX_SAMPLES = None


def load_chunks_with_fallback(
    chunks_path: str,
    corpus_dir: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[Chunk]:
    """Đọc chunks từ storage/chunk.jsonl; nếu chưa có thì tự đọc từ corpus_50_md."""
    path = Path(chunks_path)
    if path.is_file():
        print(f"[1/4] Đang đọc chunks từ '{chunks_path}'...")
        lines = path.read_text(encoding="utf-8").splitlines()
        return [Chunk.from_dict(json.loads(line)) for line in lines if line.strip()]

    # Thử dùng module ingestion & chunking của nhóm nếu đã được cài đặt
    try:
        docs = load_corpus_documents(corpus_dir)
        chunks = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap).chunk_documents(docs)
        if chunks:
            print(f"[1/4] Đã tạo {len(chunks)} chunks từ ingestion/chunking.")
            return chunks
    except NotImplementedError:
        pass
    return []


def load_vectors_with_fallback(
    embeddings_path: str,
    chunks: list[Chunk],
    retrieval_client: RetrievalClient,
    batch_size: int = 20,
) -> np.ndarray:
    """Đọc ma trận vector từ storage/embed.npz; nếu chưa có thì gọi embed theo batch nhỏ."""
    path = Path(embeddings_path)
    if path.is_file():
        print(f"[1/4] Đang đọc embeddings từ '{embeddings_path}'...")
        data = np.load(path)
        vectors = None
        for key in ("vectors", "embeddings"):
            if key in data:
                vectors = np.asarray(data[key], dtype=np.float32)
                break
        if vectors is None:
            for key in data.files:
                arr = np.asarray(data[key])
                if arr.ndim == 2:
                    vectors = arr.astype(np.float32)
                    break
        if vectors is not None and len(vectors) == len(chunks):
            return vectors

    print(
        f"[1/4] Chưa có '{embeddings_path}'. Đang tạo embedding cho {len(chunks)} chunks "
        f"(batch_size={batch_size})..."
    )
    all_vectors: list[list[float]] = []
    texts = [c.text for c in chunks]
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        batch_embs = retrieval_client.ai_client.embed(
            batch, model=retrieval_client.embedding_model
        )
        all_vectors.extend(batch_embs)
        if (start + len(batch)) % 200 == 0 or start + len(batch) == len(texts):
            print(f"      Đã embed {start + len(batch)}/{len(texts)} chunks")

    return np.asarray(all_vectors, dtype=np.float32)


def retrieve_by_method(
    client: RetrievalClient,
    method: str,
    query: str,
    chunks: list[Chunk],
    vectors: np.ndarray,
    top_k: int,
) -> list[RetrievedChunk]:
    """Adapter gọi đúng hàm Retrieval tương ứng với tên phương thức."""
    if method == "bm25":
        return client.bm25_retrieve(query=query, documents=chunks, top_k=top_k)#type:ignore
    if method == "dense":
        return client.dense_retrieve(query=query, documents=chunks, vectors=vectors, top_k=top_k)#type:ignore
    if method == "hybrid":
        return client.hybrid_retrieve(query=query, documents=chunks, vectors=vectors, top_k=top_k)#type:ignore
    raise ValueError(f"Phương thức retrieval không hợp lệ: {method}")


def pick_best_retrieval_method(retrieval_summary: dict[str, dict[str, float]]) -> str:
    """Chọn phương thức retrieval tốt nhất từ Bảng 1 (ưu tiên hit_rate -> recall -> precision)."""
    tie_priority = {"hybrid": 2, "dense": 1, "bm25": 0}
    return max(
        retrieval_summary.keys(),
        key=lambda m: (
            retrieval_summary[m]["hit_rate"],
            retrieval_summary[m]["recall"],
            retrieval_summary[m]["precision"],
            tie_priority.get(m, 0),
        ),
    )


def judge_answer_safely(
    gen_client: GenerationClient,
    prediction: str,
    ground_truth: str,
    retrieval_source: str,
) -> dict[str, float | str]:
    """Adapter gọi llm_judge kèm bắt lỗi và chuẩn hóa kiểu trả về."""
    try:
        res = gen_client.llm_judge(
            prediction=prediction,
            ground_truth=ground_truth,
            retrieval_source=retrieval_source,
        )
        faithfulness = max(0.0, min(1.0, float(res.get("faithfulness", 0.0))))
        correctness = max(0.0, min(1.0, float(res.get("correctness", 0.0))))
        reasons = str(res.get("reasons", "")).strip()
        return {
            "faithfulness": faithfulness,
            "correctness": correctness,
            "reasons": reasons,
        }
    except Exception as exc:
        return {
            "faithfulness": 0.0,
            "correctness": 0.0,
            "reasons": f"Lỗi khi gọi LLM Judge: {exc}",
        }


def main() -> None:
    # 1. Đọc bộ dữ liệu test (chuyển đổi QuestionId, TargetDocIds, Answer.Value, Aliases -> EvalSample)
    samples = load_eval_samples(EVAL_DATA_PATH)
    if MAX_SAMPLES is not None:
        samples = samples[:MAX_SAMPLES]
    print(f"[1/4] Đã nạp {len(samples)} câu hỏi từ '{EVAL_DATA_PATH}'.")

    retrieval_client = RetrievalClient()
    gen_client = GenerationClient()

    chunks = load_chunks_with_fallback(CHUNKS_PATH, CORPUS_DIR)
    vectors = load_vectors_with_fallback(
        EMBEDDINGS_PATH, chunks, retrieval_client, batch_size=EMBED_BATCH_SIZE
    )
    print(f"[1/4] Sẵn sàng với {len(chunks)} chunks.\n")

    # 2. Chạy đánh giá 3 phương thức Retrieval (BM25, Dense, Hybrid)
    methods = ("bm25", "dense", "hybrid")
    retrieved_cache: dict[str, dict[str, list[RetrievedChunk]]] = {m: {} for m in methods}
    retrieval_per_question: dict[str, dict[str, dict]] = {s.question_id: {} for s in samples}
    retrieval_summary: dict[str, dict[str, float]] = {}

    print(f"[2/4] Bắt đầu đánh giá Retrieval (top_k={TOP_K})...")
    for method in methods:
        hit_rates: list[float] = []
        precisions: list[float] = []
        recalls: list[float] = []

        for idx, sample in enumerate(samples, start=1):
            try:
                retrieved = retrieve_by_method(
                    client=retrieval_client,
                    method=method,
                    query=sample.question,
                    chunks=chunks,
                    vectors=vectors,
                    top_k=TOP_K,
                )
            except Exception as exc:
                print(f"  [Cảnh báo] Lỗi retrieval ({method}) ở {sample.question_id}: {exc}")
                retrieved = []

            retrieved_cache[method][sample.question_id] = retrieved
            retrieved_doc_ids = [c["doc_id"] for c in retrieved]
            metrics = calc_retrieval_metrics(retrieved_doc_ids, sample.relevant_doc_ids)

            hit_rates.append(float(metrics["hit_rate"]))
            precisions.append(float(metrics["precision"]))
            recalls.append(float(metrics["recall"]))

            retrieval_per_question[sample.question_id][method] = {
                "hit_rate": metrics["hit_rate"],
                "precision": metrics["precision"],
                "recall": metrics["recall"],
                "retrieved_doc_ids": retrieved_doc_ids,
            }

            if idx % 10 == 0 or idx == len(samples):
                print(f"  - {method.upper()}: {idx}/{len(samples)} câu")

        n = len(samples) or 1
        retrieval_summary[method] = {
            "hit_rate": sum(hit_rates) / n,
            "precision": sum(precisions) / n,
            "recall": sum(recalls) / n,
        }

    # Chọn phương thức retrieval tốt nhất
    if RAG_RETRIEVAL_METHOD == "auto":
        rag_method = pick_best_retrieval_method(retrieval_summary)
    else:
        rag_method = RAG_RETRIEVAL_METHOD
    print(f"\n[3/4] Chạy Generation & LLM Judge dùng nguồn Retrieval '{rag_method.upper()}'...")

    # 3. Chạy sinh câu trả lời cho cả 2 chế độ Prompt RAG + chấm Exact Match & LLM Judge
    full_results: list[dict] = []
    rag_totals: dict[str, dict[str, list[float]]] = {
        "naive_rag": {"exact_match": [], "faithfulness": [], "correctness": []},
        "astute_rag": {"exact_match": [], "faithfulness": [], "correctness": []},
    }

    for idx, sample in enumerate(samples, start=1):
        retrieved_chunks = retrieved_cache[rag_method][sample.question_id]
        naive_context = "\n\n".join(c["text"] for c in retrieved_chunks)
        astute_context = [c["text"] for c in retrieved_chunks]
        retrieval_source = "\n\n".join(
            f"[{c['doc_id']}] {c['text']}" for c in retrieved_chunks
        )

        rag_results: dict[str, dict] = {}
        prompt_configs = (
            ("naive_rag", lambda: gen_client.naive_rag_generation(prompt=sample.question, context=naive_context)),
            (
                "astute_rag",
                lambda: gen_client.astute_generation(
                    prompt=sample.question, context=astute_context, t=ASTUTE_ITERATIONS
                ),
            ),
        )

        for mode_key, generate_fn in prompt_configs:
            try:
                raw_answer = generate_fn() or ""
                prediction = extract_answer(raw_answer)
                em_score = calc_exact_match(prediction, sample.ground_truth, sample.aliases)
                judge_res = judge_answer_safely(
                    gen_client=gen_client,
                    prediction=prediction,
                    ground_truth=sample.ground_truth,
                    retrieval_source=retrieval_source,
                )
            except Exception as exc:
                raw_answer = ""
                prediction = ""
                em_score = 0
                judge_res = {
                    "faithfulness": 0.0,
                    "correctness": 0.0,
                    "reasons": f"Lỗi khi gọi Generation ({mode_key}): {exc}",
                }

            rag_results[mode_key] = {
                "raw_answer": raw_answer,
                "prediction": prediction,
                "exact_match": em_score,
                "faithfulness": judge_res["faithfulness"],
                "correctness": judge_res["correctness"],
                "reasons": judge_res["reasons"],
            }
            rag_totals[mode_key]["exact_match"].append(float(em_score))
            rag_totals[mode_key]["faithfulness"].append(float(judge_res["faithfulness"]))
            rag_totals[mode_key]["correctness"].append(float(judge_res["correctness"]))

        full_results.append({
            "question_id": sample.question_id,
            "question": sample.question,
            "ground_truth": sample.ground_truth,
            "aliases": sample.aliases,
            "target_doc_ids": sample.relevant_doc_ids,
            "retrieval_method_for_rag": rag_method,
            "retrieval_metrics_by_method": retrieval_per_question[sample.question_id],
            "retrieved_chunks": [
                {
                    "chunk_id": c["chunk_id"],
                    "doc_id": c["doc_id"],
                    "score": c["score"],
                    "text": c["text"],
                }
                for c in retrieved_chunks
            ],
            "rag_results": rag_results,
        })
        print(f"  - Đã đánh giá {idx}/{len(samples)} câu ({sample.question_id})")

    n = len(samples) or 1
    rag_summary = {
        mode_key: {
            "exact_match": sum(vals["exact_match"]) / n,
            "faithfulness": sum(vals["faithfulness"]) / n,
            "correctness": sum(vals["correctness"]) / n,
        }
        for mode_key, vals in rag_totals.items()
    }

    # 4. Xuất 3 file báo cáo vào outputs/ và in 2 bảng tổng hợp ra console
    print(f"\n[4/4] Đang xuất báo cáo ra thư mục '{OUTPUT_DIR}'...")
    paths, summary_md = export_all_reports(
        output_dir=OUTPUT_DIR,
        retrieval_summary=retrieval_summary,
        rag_summary=rag_summary,
        full_results=full_results,
        top_k=TOP_K,
        rag_retrieval_method=rag_method,
    )

    print("\n" + summary_md)
    print("Đã lưu các file kết quả:")
    for name, file_path in paths.items():
        print(f"  - {name}: {file_path}")


if __name__ == "__main__":
    main()

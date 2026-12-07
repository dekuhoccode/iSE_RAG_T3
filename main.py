import json
import time
from pathlib import Path

import numpy as np

from eval.loader import load_chunks_and_vectors, load_test_samples
from eval.metrics import calc_exact_match, calc_retrieval_metrics, extract_answer
from eval.reporter import export_all_reports
from generation import GenerationClient
from retrieval import RetrievalClient
from schema import Chunk, RetrievedChunk

# ==================== CẤU HÌNH ĐƯỜNG DẪN & THAM SỐ ====================
EVAL_DATA_PATH = "dataset_triviaqa/triviaqa_50_fixed.json"
CORPUS_DIR = "dataset_triviaqa/corpus_50_md"
INDEX_DIR = "storage"
OUTPUT_DIR = "outputs"

TOP_K = 5
RAG_RETRIEVAL_METHOD = "auto"  # "auto" (chọn tốt nhất từ Bảng 1), hoặc "bm25" / "dense" / "hybrid"
ASTUTE_ITERATIONS = 1          # Số vòng lặp t của Astute RAG (t >= 1)
EMBED_BATCH_SIZE = 20          # Số chunk mỗi lần gọi API embed (khi chưa có file embed.npz)
REQUEST_DELAY = 0.0            # Thời gian nghỉ giữa các lần gọi API (giây); đặt >= 5.0 nếu giới hạn < 12 RPM
MAX_SAMPLES = None             # Đặt số nguyên (vd: 5) để chạy thử nhanh; None để chạy toàn bộ
RESUME_FROM_CHECKPOINT = True  # True: tự chạy tiếp từ câu dừng trước đó; False: chạy lại từ đầu
# ========================================================================


def load_jsonl_checkpoint(path: Path) -> list[dict]:
    """Đọc các dòng JSON hợp lệ từ file checkpoint (bỏ qua dòng lỗi nếu bị ngắt giữa chừng)."""
    if not path.is_file():
        return []
    records: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def append_jsonl_checkpoint(path: Path, record: dict) -> None:
    """Ghi nối 1 bản ghi JSON vào file checkpoint và đẩy xuống đĩa ngay lập tức."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        f.flush()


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
        return client.bm25_retrieve(query=query, documents=chunks, top_k=top_k)
    if method == "dense":
        return client.dense_retrieve(query=query, documents=chunks, vectors=vectors, top_k=top_k)
    if method == "hybrid":
        return client.hybrid_retrieve(query=query, documents=chunks, vectors=vectors, top_k=top_k)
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


def format_ground_truth_with_aliases(ground_truth: str, aliases: list[str]) -> str:
    """Gộp ground_truth và toàn bộ aliases thành 1 chuỗi để LLM Judge tự đối chiếu."""
    extra_aliases = [a.strip() for a in aliases if a and a.strip() != ground_truth.strip()]
    if not extra_aliases:
        return ground_truth
    return f"{ground_truth} (Aliases: {', '.join(extra_aliases)})"


def judge_answer_safely(
    question,
    gen_client: GenerationClient,
    prediction: str,
    ground_truth: str,
    retrieval_source: str,
) -> tuple[dict[str, float | str], bool]:
    """Gọi llm_judge kèm bắt lỗi; trả về (kết quả, is_api_error)."""
    try:
        res = gen_client.llm_judge(
            question=question,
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
        }, False
    except Exception as exc:
        return {
            "faithfulness": 0.0,
            "correctness": 0.0,
            "reasons": f"Lỗi khi gọi LLM Judge: {exc}",
        }, True


def main() -> None:
    out_dir = Path(OUTPUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    ckpt_ret_path = out_dir / "checkpoint_retrieval.jsonl"
    ckpt_rag_path = out_dir / "checkpoint_rag.jsonl"

    if not RESUME_FROM_CHECKPOINT:
        ckpt_ret_path.unlink(missing_ok=True)
        ckpt_rag_path.unlink(missing_ok=True)

    # 1. Đọc bộ dữ liệu test và nạp chunks + embeddings từ eval/loader.py
    samples = load_test_samples(EVAL_DATA_PATH, max_samples=MAX_SAMPLES)
    print(f"[1/4] Đã nạp {len(samples)} câu hỏi từ '{EVAL_DATA_PATH}'.")

    retrieval_client = RetrievalClient()
    gen_client = GenerationClient()

    chunks, vectors = load_chunks_and_vectors(
        retrieval_client=retrieval_client,
        index_dir=INDEX_DIR,
        corpus_dir=CORPUS_DIR,
        output_dir=OUTPUT_DIR,
        batch_size=EMBED_BATCH_SIZE,
        request_delay=REQUEST_DELAY,
        resume=RESUME_FROM_CHECKPOINT,
    )
    print(f"[1/4] Sẵn sàng với {len(chunks)} chunks.\n")

    # 2. Chạy đánh giá 3 phương thức Retrieval (BM25, Dense, Hybrid) có checkpoint từng câu
    methods = ("bm25", "dense", "hybrid")
    retrieval_ckpt: dict[tuple[str, str], dict] = {}
    if RESUME_FROM_CHECKPOINT:
        for row in load_jsonl_checkpoint(ckpt_ret_path):
            if row.get("top_k") == TOP_K:
                retrieval_ckpt[(row["method"], row["question_id"])] = row

    retrieved_cache: dict[str, dict[str, list[RetrievedChunk]]] = {m: {} for m in methods}
    retrieval_per_question: dict[str, dict[str, dict]] = {s.question_id: {} for s in samples}
    retrieval_summary: dict[str, dict[str, float]] = {}

    print(f"[2/4] Bắt đầu đánh giá Retrieval (top_k={TOP_K})...")
    for method in methods:
        hit_rates: list[float] = []
        precisions: list[float] = []
        recalls: list[float] = []
        resumed_count = 0

        for idx, sample in enumerate(samples, start=1):
            ckpt_key = (method, sample.question_id)
            if ckpt_key in retrieval_ckpt:
                saved = retrieval_ckpt[ckpt_key]
                retrieved = saved["retrieved_chunks"]
                metrics = saved["metrics"]
                retrieved_doc_ids = saved["retrieved_doc_ids"]
                resumed_count += 1
            else:
                api_failed = False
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
                    api_failed = True

                retrieved_doc_ids = [c["doc_id"] for c in retrieved]
                metrics = calc_retrieval_metrics(retrieved_doc_ids, sample.relevant_doc_ids)

                # Chỉ lưu checkpoint khi không gặp lỗi API để lần sau tự chạy lại câu lỗi
                if not api_failed:
                    append_jsonl_checkpoint(
                        ckpt_ret_path,
                        {
                            "method": method,
                            "question_id": sample.question_id,
                            "top_k": TOP_K,
                            "retrieved_chunks": retrieved,
                            "retrieved_doc_ids": retrieved_doc_ids,
                            "metrics": metrics,
                        },
                    )
                if REQUEST_DELAY > 0 and method in ("dense", "hybrid"):
                    time.sleep(REQUEST_DELAY)

            retrieved_cache[method][sample.question_id] = retrieved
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
                print(f"  - {method.upper()}: {idx}/{len(samples)} câu (từ checkpoint: {resumed_count})")

        n = len(samples) or 1
        retrieval_summary[method] = {
            "hit_rate": sum(hit_rates) / n,
            "precision": sum(precisions) / n,
            "recall": sum(recalls) / n,
        }

    # Chọn phương thức retrieval tốt nhất (hoặc theo cấu hình RAG_RETRIEVAL_METHOD)
    rag_method = (
        pick_best_retrieval_method(retrieval_summary)
        if RAG_RETRIEVAL_METHOD == "auto"
        else RAG_RETRIEVAL_METHOD
    )
    print(f"\n[3/4] Chạy Generation & LLM Judge dùng nguồn Retrieval '{rag_method.upper()}'...")

    # 3. Sinh câu trả lời cho cả 2 chế độ Prompt RAG + chấm Exact Match & LLM Judge (có checkpoint)
    rag_ckpt: dict[str, dict] = {}
    if RESUME_FROM_CHECKPOINT:
        for row in load_jsonl_checkpoint(ckpt_rag_path):
            if (
                row.get("retrieval_method_for_rag") == rag_method
                and row.get("top_k") == TOP_K
                and row.get("astute_iterations") == ASTUTE_ITERATIONS
            ):
                rag_ckpt[row["question_id"]] = row

    full_results: list[dict] = []
    rag_totals: dict[str, dict[str, list[float]]] = {
        "naive_rag": {"exact_match": [], "faithfulness": [], "correctness": []},
        "astute_rag": {"exact_match": [], "faithfulness": [], "correctness": []},
    }

    for idx, sample in enumerate(samples, start=1):
        if sample.question_id in rag_ckpt:
            record = rag_ckpt[sample.question_id]
            # Cập nhật lại retrieval_metrics_by_method mới nhất nếu có thêm phương thức mới
            record["retrieval_metrics_by_method"] = retrieval_per_question[sample.question_id]
            rag_results = record["rag_results"]
            for mode_key in ("naive_rag", "astute_rag"):
                mode_res = rag_results[mode_key]
                rag_totals[mode_key]["exact_match"].append(float(mode_res["exact_match"]))
                rag_totals[mode_key]["faithfulness"].append(float(mode_res["faithfulness"]))
                rag_totals[mode_key]["correctness"].append(float(mode_res["correctness"]))
            full_results.append(record)
            print(f"  - [{idx}/{len(samples)}] {sample.question_id} (đã lấy từ checkpoint)")
            continue

        retrieved_chunks = retrieved_cache[rag_method][sample.question_id]
        naive_context = "\n\n".join(c["text"] for c in retrieved_chunks)
        astute_context = [c["text"] for c in retrieved_chunks]
        retrieval_source = "\n\n".join(
            f"[{c['doc_id']}] {c['text']}" for c in retrieved_chunks
        )
        judge_ground_truth = format_ground_truth_with_aliases(
            sample.ground_truth, sample.aliases
        )

        rag_results: dict[str, dict] = {}
        had_api_error = False
        prompt_configs = (
            (
                "naive_rag",
                lambda: gen_client.naive_rag_generation(
                    prompt=sample.question, context=naive_context
                ),
            ),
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
                if REQUEST_DELAY > 0:
                    time.sleep(REQUEST_DELAY)
                prediction = extract_answer(raw_answer)
                em_score = calc_exact_match(prediction, sample.ground_truth, sample.aliases)
                judge_res, judge_failed = judge_answer_safely(
                    question=sample.question,
                    gen_client=gen_client,
                    prediction=prediction,
                    ground_truth=judge_ground_truth,
                    retrieval_source=retrieval_source,
                )
                if judge_failed:
                    had_api_error = True
                if REQUEST_DELAY > 0:
                    time.sleep(REQUEST_DELAY)
            except Exception as exc:
                had_api_error = True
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

        record = {
            "question_id": sample.question_id,
            "question": sample.question,
            "ground_truth": sample.ground_truth,
            "aliases": sample.aliases,
            "target_doc_ids": sample.relevant_doc_ids,
            "retrieval_method_for_rag": rag_method,
            "top_k": TOP_K,
            "astute_iterations": ASTUTE_ITERATIONS,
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
        }
        full_results.append(record)

        # Chỉ lưu checkpoint khi cả 2 prompt & judge không bị lỗi API
        if not had_api_error:
            append_jsonl_checkpoint(ckpt_rag_path, record)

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

    # 4. Xuất 3 file báo cáo (summary_tables.xlsx, full_results.json, error_analysis.md) và in bảng ra console
    print(f"\n[4/4] Đang xuất báo cáo ra thư mục '{OUTPUT_DIR}'...")
    paths, summary_console = export_all_reports(
        output_dir=OUTPUT_DIR,
        retrieval_summary=retrieval_summary,
        rag_summary=rag_summary,
        full_results=full_results,
        top_k=TOP_K,
        rag_retrieval_method=rag_method,
    )

    print("\n" + summary_console)
    print("Đã lưu các file kết quả:")
    for name, file_path in paths.items():
        print(f"  - {name}: {file_path}")


if __name__ == "__main__":
    main()

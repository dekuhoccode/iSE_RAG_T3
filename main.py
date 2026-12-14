from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from eval.analyze_results import run_offline_analysis
from eval.metrics import calc_exact_match, calc_retrieval_metrics, extract_answer

if TYPE_CHECKING:
    import numpy as np

    from generation import GenerationClient
    from retrieval import RetrievalClient
    from schema import Chunk, RetrievedChunk

DEFAULT_DATASETS = ["nq", "triviaqa", "bioasq", "popqa"]
SUPPORTED_DATASETS = ["nq", "triviaqa", "bioasq", "popqa", "asqa", "rgb"]
RETRIEVERS = ("bm25", "dense", "hybrid")
GENERATION_MODES = ("no_rag", "standard_rag", "answer_refinement", "astute_rag")


def parse_args() -> argparse.Namespace:
    """Đọc tham số dòng lệnh cho pipeline đánh giá đa dataset."""
    parser = argparse.ArgumentParser(
        description="Chạy đánh giá hệ thống RAG trên một hoặc nhiều bộ dữ liệu benchmark."
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=DEFAULT_DATASETS,
        choices=SUPPORTED_DATASETS,
        help="Danh sách dataset cần đánh giá (mặc định: nq triviaqa bioasq popqa).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số câu hỏi mỗi dataset (ví dụ: --limit 2 để chạy smoke test).",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Số lượng chunk truy xuất top-K (mặc định: 5).",
    )
    parser.add_argument(
        "--rag-retriever",
        default="auto",
        choices=["auto", "bm25", "dense", "hybrid"],
        help="Phương pháp retrieval dùng làm ngữ cảnh cho Generation (mặc định: auto).",
    )
    parser.add_argument(
        "--astute-t",
        type=int,
        default=1,
        help="Số vòng lặp hợp nhất t của ASTUTE RAG (mặc định: 1).",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help=(
            "Thư mục lưu fullresult.json, basic_metrics.xlsx, checkpoints hoặc 3 file Excel phân tích "
            "(mặc định: outputs; khi dùng --analyze-only mặc định là thư mục chứa --input-json)."
        ),
    )
    parser.add_argument(
        "--index-root",
        default="storage",
        help="Thư mục gốc chứa index từng dataset nếu đã build sẵn (mặc định: storage).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=20,
        help="Kích thước batch khi gọi API embedding (mặc định: 20).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="Thời gian nghỉ giữa các lần gọi API tính bằng giây (mặc định: 0.0).",
    )
    parser.add_argument(
        "--no-resume",
        action="store_true",
        help="Bỏ qua checkpoint cũ và chạy lại từ đầu.",
    )
    parser.add_argument(
        "--ai-backend",
        default="qwen",
        choices=["vertex", "qwen"],
        help="Backend AI sử dụng cho Generation (mặc định: qwen).",
    )
    parser.add_argument(
        "--judge-backend",
        default="vertex",
        choices=["vertex", "qwen"],
        help="Backend AI sử dụng cho LLM Judge (mặc định: vertex).",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Tên model sinh câu trả lời (mặc định theo GenerationClient hoặc qwen3:8b).",
    )
    parser.add_argument(
        "--judge-model",
        default="gemini-3.8-flash",
        help="Tên model dùng cho LLM Judge (mặc định: gemini-3.8-flash).",
    )
    parser.add_argument(
        "--embedding-model",
        default="gemini-embedding-001",
        help="Tên model embedding cho Dense/Hybrid retrieval (mặc định: gemini-embedding-001).",
    )
    parser.add_argument(
        "--analyze-only",
        action="store_true",
        help="Chỉ chạy phân tích ngoại tuyến từ file fullresult.json để sinh 3 file Excel (không gọi LLM/retrieval).",
    )
    parser.add_argument(
        "--input-json",
        default=None,
        help="Đường dẫn tới file fullresult.json khi chạy --analyze-only (mặc định: <output-dir>/fullresult.json).",
    )
    parser.add_argument(
        "--correct-metric",
        default="em_or_correctness",
        choices=["em", "correctness", "em_or_correctness"],
        help=(
            "Tiêu chí xác định Đúng/Sai khi phân tích ngoại tuyến: 'em_or_correctness' "
            "(mặc định: em == 1 hoặc em == 0 và correctness >= threshold), 'em' hoặc 'correctness'."
        ),
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.8,
        help="Ngưỡng điểm correctness khi phân tích ngoại tuyến (mặc định: 0.8).",
    )
    parser.add_argument(
        "--no-per-dataset-sheets",
        action="store_true",
        help="Không tách thêm sheet theo từng dataset trong astute_error_logs.xlsx.",
    )
    return parser.parse_args()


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


def pick_best_retrieval_method(dataset_retrieval_summary: dict[str, dict[str, float]]) -> str:
    """Chọn phương thức retrieval tốt nhất trên 1 dataset (ưu tiên hit_rate -> recall -> precision)."""
    tie_priority = {"hybrid": 2, "dense": 1, "bm25": 0}
    return max(
        dataset_retrieval_summary.keys(),
        key=lambda m: (
            dataset_retrieval_summary[m]["hit_rate"],
            dataset_retrieval_summary[m]["recall"],
            dataset_retrieval_summary[m]["precision"],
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
    question: str,
    gen_client: GenerationClient,
    prediction: str,
    ground_truth: str,
    retrieval_source: str,
    is_no_rag: bool = False,
) -> tuple[dict[str, float | str | None], bool]:
    """Gọi llm_judge kèm bắt lỗi; gán faithfulness=None với chế độ No RAG."""
    try:
        res = gen_client.llm_judge(
            question=question,
            prediction=prediction,
            ground_truth=ground_truth,
            retrieval_source=retrieval_source,
        )
        faithfulness = (
            None
            if is_no_rag
            else max(0.0, min(1.0, float(res.get("faithfulness", 0.0))))
        )
        correctness = max(0.0, min(1.0, float(res.get("correctness", 0.0))))
        reasons = str(res.get("reasons", "")).strip()
        return {
            "faithfulness": faithfulness,
            "correctness": correctness,
            "reasons": reasons,
        }, False
    except Exception as exc:
        return {
            "faithfulness": None if is_no_rag else 0.0,
            "correctness": 0.0,
            "reasons": f"Lỗi khi gọi LLM Judge: {exc}",
        }, True


def parse_generation_output(raw_result: str | dict) -> tuple[str, dict]:
    """Chuẩn hóa đầu ra từ các hàm sinh câu trả lời và trích các trường trung gian nếu có."""
    if isinstance(raw_result, dict):
        raw_text = str(raw_result.get("raw_output") or raw_result.get("answer") or "")
        answer = extract_answer(str(raw_result.get("answer") or raw_text))
        extras = {
            k: raw_result[k]
            for k in ("internal_passage", "consolidated_context", "confidence", "raw_output")
            if k in raw_result
        }
        if "raw_output" not in extras and raw_text:
            extras["raw_output"] = raw_text
        return answer, extras

    raw_text = str(raw_result or "")
    answer = extract_answer(raw_text)
    return answer, {"raw_output": raw_text}


def create_clients(
    args: argparse.Namespace,
) -> tuple[RetrievalClient, GenerationClient, GenerationClient]:
    """Khởi tạo RetrievalClient, GenerationClient (sinh câu trả lời) và JudgeClient."""
    from ai_client import QwenAIClient, VertexAIClient
    from generation import GenerationClient
    from retrieval import RetrievalClient

    vertex_client = VertexAIClient()
    qwen_client = QwenAIClient() if ("qwen" in (args.ai_backend, args.judge_backend)) else None

    if args.ai_backend == "qwen":
        gen_ai_client = qwen_client
        model_name = args.model or QwenAIClient.DEFAULT_MODEL
    else:
        gen_ai_client = vertex_client
        model_name = args.model or "gemini-3.1-flash-lite"

    if args.judge_backend == "qwen":
        judge_ai_client = qwen_client
        judge_model_name = (
            args.judge_model if args.judge_model != "gemini-3.8-flash" else QwenAIClient.DEFAULT_MODEL
        )
    else:
        judge_ai_client = vertex_client
        judge_model_name = args.judge_model

    retrieval_client = RetrievalClient(
        ai_client=vertex_client,
        embedding_model=args.embedding_model,
    )
    gen_client = GenerationClient(
        ai_client=gen_ai_client,
        model=model_name,
        judge_model=judge_model_name,
    )
    judge_client = GenerationClient(
        ai_client=judge_ai_client,
        model=judge_model_name,
        judge_model=judge_model_name,
    )
    return retrieval_client, gen_client, judge_client


def evaluate_single_dataset(
    dataset_name: str,
    args: argparse.Namespace,
    retrieval_client: RetrievalClient,
    gen_client: GenerationClient,
    judge_client: GenerationClient,
) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, float | None]], str, list[dict]]:
    """Chạy đánh giá độc lập cho 1 dataset (Retrieval + 3 chế độ Generation + Checkpoint)."""
    from eval.loader import get_dataset_config, load_chunks_and_vectors, load_test_samples

    cfg = get_dataset_config(dataset_name)
    resume = not args.no_resume

    ds_ckpt_dir = Path(args.output_dir) / "checkpoints" / dataset_name
    ds_ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_ret_path = ds_ckpt_dir / "checkpoint_retrieval.jsonl"
    ckpt_rag_path = ds_ckpt_dir / "checkpoint_rag.jsonl"

    if not resume:
        ckpt_ret_path.unlink(missing_ok=True)
        ckpt_rag_path.unlink(missing_ok=True)

    print(f"\n==================== DATASET: {cfg['display_name']} ====================")
    samples = load_test_samples(cfg["eval_path"], max_samples=args.limit)
    print(f"[1/3] Đã nạp {len(samples)} câu hỏi từ '{cfg['eval_path']}'.")

    chunks, vectors = load_chunks_and_vectors(
        retrieval_client=retrieval_client,
        index_dir=str(Path(args.index_root) / dataset_name),
        corpus_dir=cfg["corpus_dir"],
        checkpoint_dir=ds_ckpt_dir,
        batch_size=args.batch_size,
        request_delay=args.delay,
        resume=resume,
    )
    print(f"[1/3] Sẵn sàng với {len(chunks)} chunks.")

    # Bước 2: Đánh giá 3 phương pháp Retrieval (BM25, Dense, Hybrid)
    retrieval_ckpt: dict[tuple[str, str], dict] = {}
    if resume:
        for row in load_jsonl_checkpoint(ckpt_ret_path):
            if row.get("top_k") == args.top_k:
                retrieval_ckpt[(row["method"], row["question_id"])] = row

    retrieved_cache: dict[str, dict[str, list[RetrievedChunk]]] = {m: {} for m in RETRIEVERS}
    retrieval_per_question: dict[str, dict[str, dict]] = {s.question_id: {} for s in samples}
    dataset_ret_summary: dict[str, dict[str, float]] = {}

    print(f"[2/3] Đang đánh giá Retrieval (top_k={args.top_k})...")
    for method in RETRIEVERS:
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
                        top_k=args.top_k,
                    )
                except Exception as exc:
                    print(f"  [Cảnh báo] Lỗi retrieval ({method}) ở {sample.question_id}: {exc}")
                    retrieved = []
                    api_failed = True

                retrieved_doc_ids = [c["doc_id"] for c in retrieved]
                metrics = calc_retrieval_metrics(retrieved_doc_ids, sample.relevant_doc_ids)

                if not api_failed:
                    append_jsonl_checkpoint(
                        ckpt_ret_path,
                        {
                            "method": method,
                            "question_id": sample.question_id,
                            "top_k": args.top_k,
                            "retrieved_chunks": retrieved,
                            "retrieved_doc_ids": retrieved_doc_ids,
                            "metrics": metrics,
                        },
                    )
                if args.delay > 0 and method in ("dense", "hybrid"):
                    time.sleep(args.delay)

            retrieved_cache[method][sample.question_id] = retrieved
            hit_rates.append(float(metrics["hit_rate"]))
            precisions.append(float(metrics["precision"]))
            recalls.append(float(metrics["recall"]))

            retrieval_per_question[sample.question_id][method] = {
                "hit": bool(metrics["hit_rate"]),
                "precision": float(metrics["precision"]),
                "recall": float(metrics["recall"]),
                "retrieved_doc_ids": retrieved_doc_ids,
            }

            if idx % 20 == 0 or idx == len(samples):
                print(f"  - {method.upper()}: {idx}/{len(samples)} câu (checkpoint: {resumed_count})")

        n = len(samples) or 1
        dataset_ret_summary[method] = {
            "hit_rate": sum(hit_rates) / n,
            "precision": sum(precisions) / n,
            "recall": sum(recalls) / n,
        }

    rag_method = (
        pick_best_retrieval_method(dataset_ret_summary)
        if args.rag_retriever == "auto"
        else args.rag_retriever
    )
    print(
        f"[3/3] Đang đánh giá Generation (No RAG, Standard RAG, Answer Refinement, ASTUTE RAG) "
        f"với '{rag_method.upper()}'..."
    )

    # Bước 3: Đánh giá 3 chế độ Generation (No RAG, Standard RAG, ASTUTE RAG)
    rag_ckpt: dict[str, dict] = {}
    if resume:
        for row in load_jsonl_checkpoint(ckpt_rag_path):
            if (
                row.get("retrieval", {}).get("retriever_name") == rag_method
                and row.get("top_k") == args.top_k
                and row.get("astute_t") == args.astute_t
                and set(GENERATION_MODES).issubset(row.get("predictions", {}).keys())
            ):
                rag_ckpt[row["question_id"]] = row

    dataset_results: list[dict] = []
    gen_totals: dict[str, dict[str, list[float]]] = {
        mode: {"em": [], "faithfulness": [], "correctness": []}
        for mode in GENERATION_MODES
    }

    for idx, sample in enumerate(samples, start=1):
        if sample.question_id in rag_ckpt:
            record = rag_ckpt[sample.question_id]
            record["retrieval"]["all_methods"] = retrieval_per_question[sample.question_id]
            preds = record["predictions"]
            for mode in GENERATION_MODES:
                m_scores = preds[mode]["metrics"]
                gen_totals[mode]["em"].append(float(m_scores["em"]))
                gen_totals[mode]["correctness"].append(float(m_scores["correctness"]))
                if m_scores["faithfulness"] is not None:
                    gen_totals[mode]["faithfulness"].append(float(m_scores["faithfulness"]))
            dataset_results.append(record)
            print(f"  - [{idx}/{len(samples)}] {sample.question_id} (checkpoint)")
            continue

        retrieved_chunks = retrieved_cache[rag_method][sample.question_id]
        formatted_chunks = [
            {
                "rank": rank,
                "doc_id": c["doc_id"],
                "score": float(c["score"]),
                "contains_answer": bool(
                    calc_exact_match(c["text"], sample.ground_truth, sample.aliases)
                ),
                "text": c["text"],
            }
            for rank, c in enumerate(retrieved_chunks, start=1)
        ]
        has_gold_chunk = any(ch["contains_answer"] for ch in formatted_chunks)
        ret_info = retrieval_per_question[sample.question_id][rag_method]

        standard_context = "\n\n".join(c["text"] for c in retrieved_chunks)
        astute_context = [c["text"] for c in retrieved_chunks]
        retrieval_source = "\n\n".join(
            f"[{c['doc_id']}] {c['text']}" for c in retrieved_chunks
        )
        judge_gt = format_ground_truth_with_aliases(sample.ground_truth, sample.aliases)

        mode_runners = (
            ("no_rag", lambda: gen_client.no_rag_generation(query=sample.question)),
            (
                "standard_rag",
                lambda: gen_client.naive_rag_generation(
                    prompt=sample.question, context=standard_context
                ),
            ),
            (
                "answer_refinement",
                lambda: gen_client.answer_refinement_generation(
                    prompt=sample.question, context=astute_context
                ),
            ),
            (
                "astute_rag",
                lambda: gen_client.astute_generation(
                    prompt=sample.question, context=astute_context, t=args.astute_t
                ),
            ),
        )

        predictions: dict[str, dict] = {}
        had_api_error = False

        for mode_key, run_fn in mode_runners:
            is_no_rag = mode_key == "no_rag"
            try:
                raw_out = run_fn()
                if args.delay > 0:
                    time.sleep(args.delay)

                answer, extras = parse_generation_output(raw_out)
                em_score = calc_exact_match(answer, sample.ground_truth, sample.aliases)
                judge_res, judge_failed = judge_answer_safely(
                    question=sample.question,
                    gen_client=judge_client,
                    prediction=answer,
                    ground_truth=judge_gt,
                    retrieval_source="" if is_no_rag else retrieval_source,
                    is_no_rag=is_no_rag,
                )
                if judge_failed:
                    had_api_error = True
                if args.delay > 0:
                    time.sleep(args.delay)
            except Exception as exc:
                had_api_error = True
                answer = ""
                extras = {"raw_output": ""}
                em_score = 0
                judge_res = {
                    "faithfulness": None if is_no_rag else 0.0,
                    "correctness": 0.0,
                    "reasons": f"Lỗi khi gọi Generation ({mode_key}): {exc}",
                }

            pred_entry: dict = {
                "answer": answer,
                "metrics": {
                    "em": float(em_score),
                    "faithfulness": judge_res["faithfulness"],
                    "correctness": float(judge_res["correctness"]),
                },
                "judge_reasons": judge_res["reasons"],
            }
            if mode_key == "astute_rag":
                # Lưu các trường trung gian nếu hàm Astute RAG trả về (tối thiểu có raw_output)
                pred_entry.update(extras)
            elif "raw_output" in extras:
                pred_entry["raw_output"] = extras["raw_output"]

            predictions[mode_key] = pred_entry
            gen_totals[mode_key]["em"].append(float(em_score))
            gen_totals[mode_key]["correctness"].append(float(judge_res["correctness"]))
            if judge_res["faithfulness"] is not None:
                gen_totals[mode_key]["faithfulness"].append(float(judge_res["faithfulness"]))

        record = {
            "dataset": dataset_name,
            "question_id": sample.question_id,
            "question": sample.question,
            "top_k": args.top_k,
            "astute_t": args.astute_t,
            "ground_truth": {
                "value": sample.ground_truth,
                "aliases": sample.aliases,
                "target_doc_ids": sample.relevant_doc_ids,
            },
            "retrieval": {
                "retriever_name": rag_method,
                "hit": ret_info["hit"],
                "precision": ret_info["precision"],
                "recall": ret_info["recall"],
                "has_gold_chunk": has_gold_chunk,
                "chunks": formatted_chunks,
                "all_methods": retrieval_per_question[sample.question_id],
            },
            "predictions": predictions,
        }
        dataset_results.append(record)

        if not had_api_error:
            append_jsonl_checkpoint(ckpt_rag_path, record)

        print(f"  - [{idx}/{len(samples)}] {sample.question_id} xong")

    n = len(samples) or 1
    dataset_gen_summary: dict[str, dict[str, float | None]] = {}
    for mode in GENERATION_MODES:
        faith_list = gen_totals[mode]["faithfulness"]
        dataset_gen_summary[mode] = {
            "em": sum(gen_totals[mode]["em"]) / n,
            "faithfulness": (sum(faith_list) / len(faith_list)) if faith_list else None,
            "correctness": sum(gen_totals[mode]["correctness"]) / n,
        }

    return dataset_ret_summary, dataset_gen_summary, rag_method, dataset_results


def main() -> None:
    args = parse_args()

    if args.analyze_only:
        input_json = (
            Path(args.input_json)
            if args.input_json
            else Path(args.output_dir or "outputs") / "fullresult.json"
        )
        analysis_output_dir = Path(args.output_dir) if args.output_dir else input_json.parent
        paths, _, summary_text = run_offline_analysis(
            input_json=input_json,
            output_dir=analysis_output_dir,
            correct_metric=args.correct_metric,
            threshold=args.threshold,
            per_dataset_sheets=not args.no_per_dataset_sheets,
        )
        print("\n" + summary_text)
        print("\nĐã xuất 3 file Excel phân tích:")
        for name, path in paths.items():
            print(f"  - {name}: {path}")
        return

    if not args.output_dir:
        args.output_dir = "outputs"

    from eval.reporter import export_evaluation_outputs

    datasets = [ds.strip().lower() for ds in args.datasets]
    retrieval_client, gen_client, judge_client = create_clients(args)

    retrieval_summary: dict[str, dict[str, dict[str, float]]] = {}
    generation_summary: dict[str, dict[str, dict[str, float | None]]] = {}
    rag_selection: dict[str, str] = {}
    all_results: list[dict] = []

    for ds in datasets:
        ds_ret, ds_gen, rag_method, ds_results = evaluate_single_dataset(
            dataset_name=ds,
            args=args,
            retrieval_client=retrieval_client,
            gen_client=gen_client,
            judge_client=judge_client,
        )
        retrieval_summary[ds] = ds_ret
        generation_summary[ds] = ds_gen
        rag_selection[ds] = rag_method
        all_results.extend(ds_results)

    full_result = {
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": gen_client.model,
            "judge_model": gen_client.judge_model,
            "embedding_model": retrieval_client.embedding_model,
            "retrievers": list(RETRIEVERS),
            "top_k": args.top_k,
            "datasets": datasets,
            "limit_per_dataset": args.limit,
            "rag_retriever_selection": rag_selection,
        },
        "retrieval_summary": retrieval_summary,
        "generation_summary": generation_summary,
        "results": all_results,
    }

    paths, console_summary = export_evaluation_outputs(
        output_dir=args.output_dir,
        full_result=full_result,
        datasets=datasets,
        retrieval_summary=retrieval_summary,
        generation_summary=generation_summary,
    )

    print("\n" + console_summary)
    print("\nĐã lưu các file kết quả:")
    for name, path in paths.items():
        print(f"  - {name}: {path}")


if __name__ == "__main__":
    main()

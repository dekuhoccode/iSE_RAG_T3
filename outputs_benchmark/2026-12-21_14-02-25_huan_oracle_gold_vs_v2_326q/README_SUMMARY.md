# Thí nghiệm Oracle Golden-Doc Context vs Dense Top-5 Baseline (Huân — `huan_test`)

> **Nguồn hợp nhất (100% nguyên bản, kiểm chứng SHA-256):** Nhánh `huan_test`, commit `eb4340e1c88f34db6943a4f153e00955d1d3f77f` (tác giả: `dekuhoccode` / Huân, thời điểm commit: `2026-12-21 22:40:50 +07:00`).  
> **Thời điểm hoàn tất batch Judge của thí nghiệm Gold:** `2026-12-21 14:02:25 +07:00` (`2026-12-21T07:02:25Z`).  
> **Phạm vi dữ liệu đối chiếu ghép cặp (Paired Set):** **`N = 326` câu hỏi có `TargetDocIds`** thuộc `wiki18_benchmarks` (`NQ`: 70 · `BioASQ-Short`: 100 · `PopQA`: 65 · `TriviaQA`: 91).  
> **Mô hình Generation:** **Gemini (`gemini-3.1-flash-lite`)** & **Qwen (`qwen3-14b`)** (`temperature = 0.0`) | **LLM Judge:** `gemini-3.8-flash` (`gemini_api` batch, `0` lỗi).  
> **Nguyên tắc tích hợp vào `main`:** Giữ nguyên 100% mã nguồn lõi, dữ liệu (`wiki18_benchmarks/bioasq/` không bị xóa) và 2 thư mục kết quả sẵn có trong `outputs_benchmark/` trên `main`; toàn bộ kết quả & tài liệu tham khảo của Huân được đóng gói đầy đủ, tự chứa tại thư mục này.

---

## 1. Cấu trúc thư mục & Danh mục tệp

* **`README_SUMMARY.md`** *(tệp này)*: Tóm tắt thiết kế, kết quả cốt lõi và chỉ dẫn truy xuất.
* **`01_provenance_and_manifest.json`**: Nhật ký nguồn gốc, metadata commit `eb4340e`, danh sách tệp bỏ qua (`~$*.xlsx`) và **mã băm SHA-256 của toàn bộ 72 tệp** + bản patch mã nguồn.
* **`outputs_wiki18_gold/`** *(32 tệp — Thí nghiệm chính: Oracle Golden-Doc Top-5, 0 distractor, `N = 326`)*:
  * `GOLD_VS_BASELINE_ANALYSIS.md`: Báo cáo phân tích cặp Gold vs v2 (EM & Correctness ≥ 0.8, Noise vs Conflict, dịch chuyển Taxonomy).
  * `basic_metrics_comparison_v2_vs_gold_326q.xlsx`: Bảng tổng hợp EM / Faithfulness / Correctness và chênh lệch `Δ = Gold − v2` (4 sheets).
  * `paired_comparison_gold_vs_v2.xlsx`: Bảng đối chiếu từng câu hỏi + sheet `Noise_vs_Conflict` cho cả Gemini và Qwen (4 sheets).
  * `shared_retrieval_summary.json`: Thống kê chi tiết bộ lọc `TargetDocIds`, `gold_pool_size`, chiến lược cắt Top-5 (`all_gold_fit`, `answer_priority_bm25_top_k`, `bm25_top_k_yesno`) và danh sách 74 câu bị lọc ra.
  * `gemini_batch/` & `qwen/`: Đầy đủ `fullresult.json`, `gold_*_basic_metrics.xlsx`, `unjudged_results.jsonl`, dấu vết `batch_work/`, và thư mục phân tích lỗi riêng theo `correctness/` (`≥ 0.8`) & `em/` (`conflict_analysis.xlsx`, `error_taxonomy.xlsx`, `astute_error_logs.xlsx`).
  * `judge_batch/`: Input/output & trạng thái batch Judge (`wave_gold_judge_gemini`, `wave_gold_judge_qwen`).
* **`outputs_wiki18_v2/`** *(35 tệp — Baseline Dense Top-5 `N = 400` của Huân, là nguồn tái sử dụng trực tiếp của `outputs_wiki18_gold/`)*:
  * Tái sử dụng 100% đầu ra + điểm Judge của `no_rag` và `astute_rag.internal_passage` (`P_GEN`) sang `outputs_wiki18_gold/` (**0/326** sai khác parity).
  * Đầy đủ `gemini_batch/`, `qwen/`, `judge_batch/`, `shared_retrieval_summary.json`, và các bộ Excel phân tích `correctness/` & `em/`.
* **`references/`** *(Tài liệu & mã nguồn tham khảo trích từ `huan_test @ eb4340e`)*:
  * `astute_error_analysis_15_cases_err01_02_03.md`: Phân tích nguyên văn 15 câu lỗi `ERR_01 / ERR_02 / ERR_03` trên kết quả Gemini 19/12 (`output 19 12 2026/gemini/fullresult.json`).
  * `scripts/run_wiki18_gold_experiment.py`: Script chạy pipeline thí nghiệm Oracle Golden-Doc Top-5.
  * `scripts/compare_gold_vs_baseline.py`: Script sinh `GOLD_VS_BASELINE_ANALYSIS.md` và `paired_comparison_gold_vs_v2.xlsx`.
  * `scripts/export_basic_metrics_gold_vs_v2.py`: Script sinh `basic_metrics_comparison_v2_vs_gold_326q.xlsx`.
  * `scripts/test_gold_experiment.py`: Unit test kiểm chứng toàn vẹn `TargetDocIds`, 0 distractor và parity tái sử dụng.
  * `huan_test_code_changes.patch`: Diff đầy đủ (`79eabd1..eb4340e`) các chỉnh sửa phụ trợ của Huân trên `ai_client/`, `generation/`, `retrieval/`, `run_wiki18_batch.py`, `run_wiki18_pipeline.py`, `main.py`, `main_parallel.py` (lưu tham khảo để không ghi đè mã nguồn nhánh `main`).

---

## 2. Tóm tắt kết quả cốt lõi (`N = 326`, Micro-Avg)

### 2.1 So sánh Metrics cơ bản (`v2 Dense Top-5` → `Gold Oracle Top-5`)

| Nhánh | Chế độ | v2 EM | Gold EM | Δ EM | v2 Corr | Gold Corr | Δ Corr | Gold Faith |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gemini** (`gemini-3.1-flash-lite`) | No RAG *(reused)* | 0.7239 | 0.7239 | `0.0000` | 0.8255 | 0.8255 | `0.0000` | N/A |
| | Standard RAG | 0.6871 | **0.7730** | `+0.0859` | 0.7666 | **0.8321** | `+0.0655` | 0.9980 |
| | ASTUTE RAG | 0.8282 | **0.8405** | `+0.0123` | 0.9146 | **0.9305** | `+0.0160` | 0.8213 |
| **Qwen** (`qwen3-14b`) | No RAG *(reused)* | 0.4939 | 0.4939 | `0.0000` | 0.5816 | 0.5816 | `0.0000` | N/A |
| | Standard RAG | 0.7423 | **0.8558** | `+0.1135` | 0.8166 | **0.9046** | `+0.0880` | 0.9868 |
| | ASTUTE RAG | 0.7209 | **0.7515** | `+0.0307` | 0.8457 | **0.8586** | `+0.0129` | 0.8425 |

### 2.2 Ma trận xung đột `No RAG` vs `Standard RAG (Gold)` (`Correctness ≥ 0.8`, `N = 326`)

| Nhánh | Both Correct | Only RAG Correct | Only NoRAG Correct | Both Incorrect | Tổng bất đồng (`Only_RAG + Only_NoRAG`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Gemini (Gold)** | 220 (67.5%) | 47 (14.4%) | 44 (13.5%) | 15 (4.6%) | **91 / 326 (27.9%)** |
| **Qwen (Gold)** | 169 (51.8%) | 123 (37.7%) | 16 (4.9%) | 18 (5.5%) | **139 / 326 (42.6%)** |

* **Chẩn đoán chính (`Noise_vs_Conflict`, `Correctness ≥ 0.8`):**
  * Loại bỏ distractor sửa được **37/81 (45.7%)** lỗi `Std v2` ở Gemini và **40/64 (62.5%)** ở Qwen; phần còn lại vẫn sai ngay trên Gold.
  * `Parametric_Bias_Matches_Wrong_NoRAG` cực thấp (**2** câu ở Gemini, **2** câu ở Qwen). Phần lớn nhóm `Only_NoRAG_Correct` đến từ **Over-Abstention (`"I don't know"`)** do strict grounding + golden chunk thiếu mệnh đề đầy đủ hoặc cắt Top-5 bằng BM25 trên `BioASQ-Short` (`35/44` câu ở Gemini, `11/16` câu ở Qwen).

---

## 3. Lưu ý phân biệt với 2 thư mục 400q có sẵn trên `main`

Hai thư mục khác trong `outputs_benchmark/` (`2026-12-20_23-14-44_qwen3-14b_400q_temp0` và `2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged`) là đợt chạy chuẩn 400 câu của Cường (Vertex AI Batch + Qwen self-hosted trên `output 20 12 2026/shared_retrieval_400q`).  
Thư mục này lưu riêng cặp chạy độc lập của Huân (`outputs_wiki18_v2` + `outputs_wiki18_gold`, chạy qua `gemini_api` batch `temp=0.0` và `qwen3-14b`) để giữ **100% tính nhất quán ghép cặp (`no_rag` parity = 0 sai khác)** giữa Gold và baseline v2 của chính thí nghiệm đó.

---

## 4. Lệnh chạy lại script đối chiếu từ nhánh `main` (không cần sửa mã nguồn `main`)

```powershell
# Đặt PYTHONPATH về thư mục gốc repo để import được module eval/ của nhánh main
$env:PYTHONPATH = "."

# Tái tạo báo cáo Markdown + Excel paired comparison
python outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/references/scripts/compare_gold_vs_baseline.py `
  --v2-gemini outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_v2/gemini_batch/fullresult.json `
  --gold-gemini outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_gold/gemini_batch/fullresult.json `
  --v2-qwen outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_v2/qwen/fullresult.json `
  --gold-qwen outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_gold/qwen/fullresult.json `
  --out-excel outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_gold/paired_comparison_gold_vs_v2.xlsx `
  --out-md outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_gold/GOLD_VS_BASELINE_ANALYSIS.md

# Tái tạo bảng basic_metrics_comparison_v2_vs_gold_326q.xlsx
python outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/references/scripts/export_basic_metrics_gold_vs_v2.py `
  --v2-gemini outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_v2/gemini_batch/fullresult.json `
  --gold-gemini outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_gold/gemini_batch/fullresult.json `
  --v2-qwen outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_v2/qwen/fullresult.json `
  --gold-qwen outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_gold/qwen/fullresult.json `
  --output outputs_benchmark/2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q/outputs_wiki18_gold/basic_metrics_comparison_v2_vs_gold_326q.xlsx
```

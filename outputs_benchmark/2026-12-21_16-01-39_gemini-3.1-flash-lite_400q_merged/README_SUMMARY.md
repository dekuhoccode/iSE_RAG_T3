# Báo cáo Benchmark RAG — `gemini-3.1-flash-lite` (400 câu ghép chuẩn mới nhất: `NQ + TriviaQA + BioASQ-Short + PopQA`)

> **Thời điểm ghép & lập báo cáo:** `2026-12-21 16:01:39` (từ 2 lượt chạy Vertex AI Batch đã chấm điểm chuẩn, không sinh/chấm lại)  
> **Nguồn dữ liệu ghép (100% bất biến từ kết quả gốc):**  
> - **300 câu (`nq`, `triviaqa`, `popqa`):** `output 19 12 2026/gemini/fullresult.json` (`Wave 1`: `5184363213780680704`, `Wave 2`: `6166710882500870144`, `Judge Wave 3`: `397247916118376448`)  
> - **100 câu mới (`bioasq_short`, thay `bioasq` cũ):** `output 20 12 2026/runs/gemini_bioasq_short_dense_100q/fullresult.json` (`Wave 1`: `9192971502419443712`, `Wave 2`: `5024890047288049664`, `Judge Wave 3`: `269088840784805888`)  
> **Mô hình Generation:** `gemini-3.1-flash-lite` (`vertex_gcs`, `astute_t=1`; bước `ar_*` & `astute_*` chạy `temperature=0.0`, `no_rag` & `standard_rag` dùng default Vertex; `maxOutputTokens=2048` cho `ASTUTE_P_ANS` trên `bioasq_short`, `1024` cho phần còn lại — `2,400/2,400` calls dừng `STOP`, `0` cắt cụt)  
> **Chế độ đánh giá:** `no_rag, standard_rag, answer_refinement, astute_rag` (đầy đủ 4 chế độ)  
> **Retrieval dùng chung:** `output 20 12 2026/shared_retrieval_400q` (`method=dense`, `top_k=5`, title-aware) | Parity với `qwen3:14b` 400q: **`400/400` (`exact_match`)**  
> **LLM Judge:** `batch` (`gemini-3.8-flash`, thành công **`1,600/1,600`**, `0` lỗi)

---

## 1. Tổng hợp kết quả Overall (400 câu)

| Chế độ Generation | Exact Match | Correctness (Avg) | Correctness ≥ 0.8 | Faithfulness | Tỷ lệ IDK (Abstention) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.668` | `0.761` | `74.5%` | `N/A` | `0.0%` |
| **Standard RAG** | `0.618` | `0.691` | `68.5%` | **`0.982`** | `21.8%` |
| **Answer Refinement** | `0.738` | `0.829` | `81.0%` | `0.777` | `0.0%` |
| **ASTUTE RAG** | **`0.788`** | **`0.849`** | **`82.8%`** | `0.736` | `0.0%` |

- **Độ tăng trưởng của `ASTUTE RAG`:** `+0.170` EM / `+0.158` Correctness (`+14.3%` Corr ≥ 0.8) so với **Standard RAG**; `+0.120` EM / `+0.088` Correctness so với **No RAG**; `+0.050` EM / `+0.020` Correctness so với **Answer Refinement**.
- **Tác động thay `BioASQ cũ → BioASQ-Short`:** EM tổng thể của `ASTUTE RAG` tăng từ `0.603 → 0.788` (`+0.185`), Correctness tăng `0.838 → 0.849` (`+0.011`); `ERR_05_Format_Mismatch` giảm từ `98` xuống còn `31` câu.

## 2. Chi tiết theo từng Dataset

| Dataset | N | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **NQ** | 100 | No RAG | `0.610` | `0.742` | `71.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.450` | `0.577` | `56.0%` | `0.969` | `27.0%` |
|  |  | Answer Refinement | `0.650` | `0.805` | `77.0%` | `0.646` | `0.0%` |
|  |  | **ASTUTE RAG** | **`0.730`** | **`0.827`** | **`80.0%`** | `0.582` | `0.0%` |
| **TriviaQA** | 100 | No RAG | `0.910` | `0.934` | `93.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.710` | `0.746` | `75.0%` | `0.975` | `19.0%` |
|  |  | Answer Refinement | `0.890` | `0.930` | `93.0%` | `0.880` | `0.0%` |
|  |  | **ASTUTE RAG** | **`0.930`** | **`0.939`** | **`93.0%`** | `0.834` | `0.0%` |
| **BioASQ-Short** | 100 | No RAG | `0.610` | `0.777` | `75.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.760` | `0.886` | `88.0%` | `0.999` | `8.0%` |
|  |  | **Answer Refinement** | **`0.780`** | **`0.943`** | **`92.0%`** | `0.949` | `0.0%` |
|  |  | ASTUTE RAG | `0.750` | `0.906` | `87.0%` | `0.838` | `0.0%` |
| **PopQA** | 100 | No RAG | `0.540` | `0.592` | `59.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.550` | `0.554` | `55.0%` | `0.987` | `33.0%` |
|  |  | Answer Refinement | `0.630` | `0.638` | `62.0%` | `0.634` | `0.0%` |
|  |  | **ASTUTE RAG** | **`0.740`** | **`0.723`** | **`71.0%`** | `0.693` | `0.0%` |

### Tách riêng `BioASQ-Short` (`Factoid` vs `Yes/No`)

| Nhóm | N | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **Factoid** | 60 | No RAG | `0.517` | `0.772` | `73.3%` | `N/A` | `0.0%` |
|  |  | **Standard RAG** | **`0.833`** | **`0.978`** | **`98.3%`** | **`1.000`** | `1.7%` |
|  |  | Answer Refinement | `0.800` | `0.967` | `95.0%` | `0.969` | `0.0%` |
|  |  | ASTUTE RAG | `0.767` | `0.955` | `91.7%` | `0.868` | `0.0%` |
| **Yes/No** | 40 | No RAG | `0.750` | `0.785` | `77.5%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.650` | `0.748` | `72.5%` | `0.996` | `17.5%` |
|  |  | **Answer Refinement** | **`0.750`** | **`0.908`** | **`87.5%`** | `0.919` | `0.0%` |
|  |  | ASTUTE RAG | `0.725` | `0.833` | `80.0%` | `0.791` | `0.0%` |

## 3. So sánh trực tiếp Gemini (`gemini-3.1-flash-lite`) vs `qwen3:14b` trên cùng 400 câu

| Chế độ | Gemini EM | `qwen3:14b` EM | Δ EM (G−Q) | Gemini Corr | `qwen3:14b` Corr | Δ Corr (G−Q) | Gemini Faith | `qwen3:14b` Faith |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.668` | `0.445` | **`+0.223`** | `0.761` | `0.524` | **`+0.238`** | `N/A` | `N/A` |
| **Standard RAG** | `0.618` | `0.600` | `+0.018` | `0.691` | `0.676` | `+0.014` | `0.982` | `0.953` |
| **ASTUTE RAG** | **`0.788`** | `0.633` | **`+0.155`** | **`0.849`** | `0.726` | **`+0.123`** | `0.736` | `0.791` |
| *Answer Refinement* | *`0.738`* | *`N/A`* | *—* | *`0.829`* | *`N/A`* | *—* | *`0.777`* | *`N/A`* |

*(Đối đầu từng câu ASTUTE `Corr ≥ 0.8`: Cùng đúng `269/400` · Chỉ Gemini đúng **`62/400`** · Chỉ Qwen3-14B đúng `13/400` · Cùng sai `56/400`.)*

## 4. Kiểm toán Tuân thủ Prompt, Định dạng & Token Usage (Vertex Batch)

| Chế độ | Có `<ANSWER>` | Lặp >1 thẻ | Cắt cụt (`MAX_TOKENS`) | Có `<think>` | TB từ đáp án | TB Prompt / Comp / Total Tokens |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `399/400` | `0` | `0` | `0` | `4.85` | `43.7 / 18.0 / 61.7` |
| **Standard RAG** | `400/400` | `0` | `0` | `0` | `5.93` | `805.0 / 14.3 / 819.3` |
| **Answer Refinement** | `400/400` | `0` | `0` | `0` | `19.21` | `1012.4 / 134.1 / 1146.5` |
| **ASTUTE RAG** | `400/400` | `0` | `0` | `0` | `32.98` | `1252.0 / 569.3 / 1821.2` |

- **Standard RAG (Grounding & IDK):** IDK/Từ chối = `87/400` (`21.8%`) | Trung thực (`Faith ≥ 0.8`) = `304` (`76.0%`) | Một phần (`0.5–0.8`) = `5` (`1.3%`) | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) = `3` (`0.8%`) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) = `1` (`0.3%`).
- **ASTUTE RAG (`P_GEN` + `P_ANS`):** `P_GEN` lọc IDK = `16/400` (`4.0%`, TB non-IDK = `789.5` ký tự, cắt cụt = `0`, lọt meta-refusal = `2` câu PopQA lượt 19/12, `0` câu trên BioASQ-Short 20/12) | `P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3 → <ANSWER>` = **`400/400` (`100.0%`)** | Ghi rõ `Confidence` = **`400/400`** | Bỏ qua bước = `0` | Cắt cụt = `0`.

## 5. Phân tích Xung đột Tri thức & Lỗi MECE (`Correctness ≥ 0.8`)

| Nhóm xung đột (No RAG vs Standard RAG) | Số câu | Tỷ trọng | ASTUTE Đúng | ASTUTE Sai | AR Đúng |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `Both_Correct` | `231` | `57.8%` | `225` (`97.4%`) | `6` (`2.6%`) | `227` (`98.3%`) |
| `Only_RAG_Correct` | `43` | `10.8%` | `33` (`76.7%`) | `10` (`23.3%`) | `30` (`69.8%`) |
| `Only_NoRAG_Correct` | `67` | `16.8%` | `65` (`97.0%`) | `2` (`3.0%`) | `59` (`88.1%`) |
| `Both_Incorrect` | `59` | `14.8%` | `8` (`13.6%`) | `51` (`86.4%`) | `8` (`13.6%`) |
| **TOTAL** | **`400`** | **`100.0%`** | **`331` (`82.8%`)** | **`69` (`17.3%`)** | **`324` (`81.0%`)** |

- **Cán cân chuyển đổi so với Standard RAG (`Corr ≥ 0.8`):** Giữ đúng `258` · **Sửa đúng `+73`** · Làm hỏng `-16` · Vẫn sai `53` → **Lãi ròng `+57` câu** (tỷ lệ sửa/hỏng **`4.56 : 1`**).
- **Phân loại 69 lỗi ngữ nghĩa (`Corr < 0.8`):** `ERR_04_Dual_Knowledge_Gap` = **`36` (`52.2%`)** · `ERR_03_Hallucination_Overrides_RAG` = **`16` (`23.2%`, trong đó 10 câu ở BioASQ-Short)** · `ERR_01_Gold_Present_Reasoning_Fail` = **`15` (`21.7%`)** · `ERR_02_Noise_Overrides_Memory` = **`2` (`2.9%`)**.

---

## 6. Danh mục tệp đầu ra trong thư mục này

- `README_SUMMARY.md`: Báo cáo tóm tắt toàn bộ đợt đánh giá Gemini 400q (tương đồng cấu trúc bản `qwen3-14b`).
- `BAO_CAO_PHAN_TICH_CHI_TIET_GEMINI_400Q.md`: **Tài liệu phân tích chuyên sâu hoàn chỉnh** (12 mục: nguồn gốc ghép & kiểm chứng parity, phân tích 4 dataset & `BioASQ-Short` Factoid/YesNo, đối chiếu trực diện với `qwen3:14b`, cơ chế gold-chunk, kiểm toán tuân thủ prompt & token, ma trận xung đột, phân loại lỗi MECE, case studies thực tế và khuyến nghị kỹ thuật).
- `01_run_config_and_prompts.json`: Toàn bộ cấu hình, nguồn ghép & SHA-256, 6 Vertex Batch Job IDs, nguyên văn prompt của cả 2 đợt (19/12 & 20/12), parity check `400/400`.
- `02_metrics_summary.xlsx`: Bảng Excel tổng hợp 6 sheets (`Overview_Summary`, `Retrieval_Comparison`, `BioASQ_Short_Breakdown`, `Vs_Qwen3_14B_400q`, `Prompt_Compliance_Audit`, `Conflict_And_Error_Summary`).
- `03_per_question_table.xlsx`: Bảng phẳng 400 dòng (1 dòng/câu hỏi, 4 chế độ + token + nhãn xung đột & mã lỗi) có AutoFilter.
- `fullresult.json` & `basic_metrics.xlsx`: Định dạng chuẩn tương thích 100% với bộ công cụ `eval/` hiện có.
- `traces/`: Metadata retrieval dùng chung (`reused_retrieval_summary.json`), bản kê nguồn ghép (`merge_provenance_manifest.json`), và toàn bộ 2,400 dấu vết lời gọi Vertex AI Batch (`merged_generation_calls.jsonl`).
- `analysis/`: Bộ phân tích lỗi chuyên sâu `conflict_analysis.xlsx`, `error_taxonomy.xlsx`, `astute_error_logs.xlsx` (tách riêng `by_correctness_0.8/` và `by_exact_match/`) cùng hồ sơ chunks câu sai từng dataset (`wrong_chunks/wrong_chunks_{nq,triviaqa,bioasq_short,popqa}_corr08.md`).

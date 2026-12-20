# Báo cáo Benchmark RAG — `qwen3:14b` (400 câu, `temp=0.0`)

> **Thời điểm chạy:** `2026-12-21 00:50:50` → `2026-12-21 00:58:08` (Tổng thời gian: `7.3` phút)  
> **Mô hình Generation:** `qwen3:14b` (yêu cầu: `qwen3-14b`, concurrency=`12`, `temperature=0.0`)  
> **Chế độ đánh giá:** `no_rag, standard_rag, astute_rag` (1 bộ prompt cố định từ `generation/generation_client.py`, khớp bản Gemini; Standard RAG yêu cầu `'I don't know'` khi thiếu ngữ cảnh)  
> **Retrieval tái sử dụng:** `output 20 12 2026\shared_retrieval_400q` (`method=dense`, `top_k=5`) | Parity với Gemini 400q: `400/400` (`exact_match`)  
> **LLM Judge:** `batch` (`gemini-3.8-flash`, thành công `1200/1200`)

---

## 1. Tổng hợp kết quả Overall

| Chế độ Generation | Exact Match | Correctness (Avg) | Correctness ≥ 0.8 | Faithfulness | Tỷ lệ IDK (Abstention) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.445` | `0.523` | `50.7%` | `N/A` | `0.0%` |
| **Standard RAG** | `0.600` | `0.676` | `65.8%` | `0.953` | `19.5%` |
| **ASTUTE RAG** | `0.632` | `0.726` | `70.5%` | `0.791` | `6.2%` |

## 2. Chi tiết theo từng Dataset

| Dataset | N | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **NQ** | 100 | No RAG | `0.340` | `0.494` | `46.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.440` | `0.571` | `55.0%` | `0.894` | `21.0%` |
|  |  | ASTUTE RAG | `0.540` | `0.629` | `60.0%` | `0.682` | `10.0%` |
| **TriviaQA** | 100 | No RAG | `0.660` | `0.683` | `67.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.740` | `0.785` | `77.0%` | `0.968` | `15.0%` |
|  |  | ASTUTE RAG | `0.830` | `0.824` | `80.0%` | `0.804` | `1.0%` |
| **BioASQ-Short** | 100 | No RAG | `0.490` | `0.594` | `59.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.740` | `0.858` | `83.0%` | `0.990` | `7.0%` |
|  |  | ASTUTE RAG | `0.600` | `0.888` | `87.0%` | `0.872` | `0.0%` |
| **PopQA** | 100 | No RAG | `0.290` | `0.323` | `31.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.480` | `0.492` | `48.0%` | `0.960` | `35.0%` |
|  |  | ASTUTE RAG | `0.560` | `0.562` | `55.0%` | `0.808` | `14.0%` |

### Tách riêng `BioASQ-Short` (`Factoid` vs `Yes/No`)

| Nhóm | N | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **Factoid** | 60 | No RAG | `0.367` | `0.510` | `50.0%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.783` | `0.945` | `91.7%` | `0.992` | `0.0%` |
|  |  | ASTUTE RAG | `0.750` | `0.925` | `90.0%` | `0.914` | `0.0%` |
| **Yes/No** | 40 | No RAG | `0.675` | `0.720` | `72.5%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.675` | `0.728` | `70.0%` | `0.988` | `17.5%` |
|  |  | ASTUTE RAG | `0.375` | `0.834` | `82.5%` | `0.809` | `0.0%` |

## 3. So sánh trực tiếp `qwen3:14b` vs Gemini (`gemini-3.1-flash-lite`) trên cùng 400 câu

| Chế độ | `qwen3:14b` EM | Gemini EM | Δ EM | `qwen3:14b` Corr | Gemini Corr | Δ Corr | `qwen3:14b` Faith | Gemini Faith |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.445` | `0.667` | `-0.222` | `0.523` | `0.761` | `-0.238` | `N/A` | `N/A` |
| **Standard RAG** | `0.600` | `0.618` | `-0.018` | `0.676` | `0.691` | `-0.014` | `0.953` | `0.982` |
| **ASTUTE RAG** | `0.632` | `0.787` | `-0.155` | `0.726` | `0.849` | `-0.123` | `0.791` | `0.736` |

## 4. Kiểm toán Tuân thủ Prompt, Định dạng & Hiệu năng

| Chế độ | Có `<ANSWER>` | Lặp >1 thẻ | Cắt cụt (`length`) | Có `<think>` | Có `reasoning_content` | TB từ đáp án | TB Latency (s) | TB Prompt / Comp Tokens |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `399/400` | `0` | `0` | `0` | `0` | `6.57` | `4.56s` | `61.6 / 18.1` |
| **Standard RAG** | `400/400` | `0` | `0` | `0` | `0` | `5.37` | `4.99s` | `854.1 / 16.9` |
| **ASTUTE RAG** | `400/400` | `0` | `0` | `0` | `0` | `15.39` | `155.4s` | `1310.7 / 706.8` |

- **Standard RAG (Grounding & IDK):** IDK/Từ chối = `78/400` (`19.5%`) | Trung thực (`Faith ≥ 0.8`) = `298` | Một phần (`0.5–0.8`) = `9` | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) = `3` | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) = `12`.
- **ASTUTE RAG (`P_GEN` + `P_ANS`):** `P_GEN` lọc IDK = `99/400` (`24.8%`, TB non-IDK = `846.4` ký tự, cắt cụt = `0`) | `P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3 → <ANSWER>` = **`400/400` (`100.0%`)** | Bỏ qua bước chỉ xuất `<ANSWER>` = `0` | Cắt cụt = `0`.

## 5. Phân tích Xung đột Tri thức (`Correctness ≥ 0.8`)

| Nhóm xung đột (No RAG vs Standard RAG) | Số câu | Tỷ trọng | ASTUTE Đúng | ASTUTE Sai |
| :--- | :---: | :---: | :---: | :---: |
| Both_Correct | `162` | `40.5%` | `156` (`96.3%`) | `6` (`3.7%`) |
| Only_RAG_Correct | `101` | `25.2%` | `81` (`80.2%`) | `20` (`19.8%`) |
| Only_NoRAG_Correct | `41` | `10.2%` | `28` (`68.3%`) | `13` (`31.7%`) |
| Both_Incorrect | `96` | `24.0%` | `17` (`17.7%`) | `79` (`82.3%`) |
| TOTAL | `400` | `100.0%` | `282` (`70.5%`) | `118` (`29.5%`) |

---

## 6. Danh mục tệp đầu ra trong thư mục này

- `README_SUMMARY.md`: Báo cáo tóm tắt toàn bộ đợt chạy.
- `01_run_config_and_prompts.json`: Toàn bộ cấu hình, tham số `temp=0`, nguyên văn prompt + SHA-256, parity check.
- `02_metrics_summary.xlsx`: Bảng Excel tổng hợp 5 sheets (`Overview_Summary`, `Retrieval_Comparison`, `Vs_Gemini_400q`, `Prompt_Compliance_Audit`, `BioASQ_Short_Breakdown`).
- `03_per_question_table.xlsx`: Bảng phẳng 1 dòng/câu hỏi có bộ lọc AutoFilter.
- `fullresult.json` & `basic_metrics.xlsx`: Định dạng chuẩn tương thích 100% với bộ công cụ `eval/` hiện có.
- `traces/`: Dấu vết chi tiết từng lời gọi LLM (`generation_calls.jsonl`), log sự kiện (`run_events.log`), checkpoint (`generation_checkpoint.jsonl`), dữ liệu Judge (`judge_batch/`).
- `analysis/`: Bộ phân tích lỗi chuyên sâu `conflict_analysis.xlsx`, `error_taxonomy.xlsx`, `astute_error_logs.xlsx` (tách riêng `by_correctness_0.8/` và `by_exact_match/`).

# Phân tích Paired Comparison: Oracle Golden Context vs Dense Top-5 (v2)

Tất cả phép so sánh được tính trên **cùng một tập 326 câu hỏi có `TargetDocIds`** (`nq`: 70, `bioasq_short`: 100, `popqa`: 65, `triviaqa`: 91). 
`no_rag` và `astute_rag.internal_passage` (`astute_gen`) được tái sử dụng 100% từ `outputs_wiki18_v2` để khóa cố định kiến thức nội tại. Đã bỏ `answer_refinement`.

## Nhánh GEMINI (`gemini-3.1-flash-lite` | Judge: `gemini-3.8-flash` | N=326)
- **Kiểm tra khớp `no_rag` (parity check)**: `0` sai khác / 326 câu.

### 1. Bảng tổng hợp Paired Metrics

| Dataset | N | v2 Prec | NoRAG EM | Std v2 EM | Std Gold EM | ΔNoise Std EM | Std v2 Corr | Std Gold Corr | ΔNoise Std Corr | Std v2 Faith | Std Gold Faith | AST v2 EM | AST Gold EM | ΔNoise AST EM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **NQ** | 70 | 0.3257 | 0.7000 | 0.5429 | 0.6571 | **+0.1143** | 0.6629 | 0.7471 | **+0.0843** | 0.9929 | 1.0000 | 0.7714 | 0.7571 | **-0.0143** |
| **BioASQ-Short** | 100 | 0.8820 | 0.6200 | 0.7500 | 0.7600 | **+0.0100** | 0.8750 | 0.8495 | **-0.0255** | 0.9960 | 0.9955 | 0.7600 | 0.7400 | **-0.0200** |
| **PopQA** | 65 | 0.3200 | 0.6462 | 0.7538 | 0.9077 | **+0.1538** | 0.7646 | 0.9446 | **+0.1800** | 1.0000 | 1.0000 | 0.8615 | 0.9385 | **+0.0769** |
| **TriviaQA** | 91 | 0.5560 | 0.9121 | 0.6813 | 0.7802 | **+0.0989** | 0.7286 | 0.7978 | **+0.0692** | 0.9846 | 0.9978 | 0.9231 | 0.9451 | **+0.0220** |
| **Macro-Avg (4 ds)** | 326 | 0.5209 | 0.7196 | 0.6820 | 0.7763 | **+0.0943** | 0.7578 | 0.8348 | **+0.0770** | 0.9934 | 0.9983 | 0.8290 | 0.8452 | **+0.0162** |
| **Micro-Avg (326q)** | 326 | 0.5595 | 0.7239 | 0.6871 | 0.7730 | **+0.0859** | 0.7666 | 0.8321 | **+0.0655** | 0.9929 | 0.9980 | 0.8282 | 0.8405 | **+0.0123** |

### 2. Chẩn đoán Nhiễu truy xuất vs Xung đột tri thức — `Exact Match (EM)`
- **Standard RAG sai ở v2 (Dense Top-5)**: `102/326`
  - **Sửa đúng nhờ thay bằng Golden Context** (*nhiễu/miss truy xuất thuần*): **`38 (37.3%)`**
  - **Vẫn sai ngay cả khi 100% context là Golden Doc**: **`64 (62.7%)`**
- **Regression (`Broken_by_Gold`)**: `10` câu
- **Khi `No RAG` SAI (90 câu)**: `Std Gold` ghi đè thành công `56 (62.2%)`.
  - `Format_Mismatch`: 14 (15.6%)
  - `Abstention_IDK`: 13 (14.4%)
  - `Extraction_Or_Reasoning_Fail`: 5 (5.6%)
  - `Parametric_Bias_Matches_Wrong_NoRAG`: 2 (2.2%)
- **Khi `No RAG` ĐÚNG (236 câu)**: `Std Gold` giữ đúng `196 (83.1%)`.
  - `Abstention_IDK_When_NoRAG_Right`: 31 (13.1%)
  - `Misread_Gold_Broke_NoRAG`: 6 (2.5%)
  - `Format_Mismatch`: 3 (1.3%)

| Nhóm chất lượng retrieval v2 (em) | N | Std v2 OK | Std Gold OK | Fixed_by_Gold | Broken_by_Gold |
|---|---:|---:|---:|---:|---:|
| `v2_miss (hit=False)` | 14 | 1 | 8 | 7 | 0 |
| `v2_noisy (hit=True, prec<1)` | 220 | 159 | 177 | 23 | 5 |
| `v2_clean (prec==1.0)` | 92 | 64 | 67 | 8 | 5 |

### 2. Chẩn đoán Nhiễu truy xuất vs Xung đột tri thức — `Judge Correctness ≥ 0.8`
- **Standard RAG sai ở v2 (Dense Top-5)**: `81/326`
  - **Sửa đúng nhờ thay bằng Golden Context** (*nhiễu/miss truy xuất thuần*): **`37 (45.7%)`**
  - **Vẫn sai ngay cả khi 100% context là Golden Doc**: **`44 (54.3%)`**
- **Regression (`Broken_by_Gold`)**: `15` câu
- **Khi `No RAG` SAI (62 câu)**: `Std Gold` ghi đè thành công `47 (75.8%)`.
  - `Abstention_IDK`: 9 (14.5%)
  - `Extraction_Or_Reasoning_Fail`: 4 (6.5%)
  - `Parametric_Bias_Matches_Wrong_NoRAG`: 2 (3.2%)
- **Khi `No RAG` ĐÚNG (264 câu)**: `Std Gold` giữ đúng `220 (83.3%)`.
  - `Abstention_IDK_When_NoRAG_Right`: 35 (13.3%)
  - `Misread_Gold_Broke_NoRAG`: 9 (3.4%)

| Nhóm chất lượng retrieval v2 (correctness) | N | Std v2 OK | Std Gold OK | Fixed_by_Gold | Broken_by_Gold |
|---|---:|---:|---:|---:|---:|
| `v2_miss (hit=False)` | 14 | 3 | 11 | 8 | 0 |
| `v2_noisy (hit=True, prec<1)` | 220 | 167 | 183 | 24 | 8 |
| `v2_clean (prec==1.0)` | 92 | 75 | 73 | 5 | 7 |

### 3. Dịch chuyển phân loại lỗi ASTUTE RAG (EM, 326 câu)

| Mã lỗi | v2 (Dense Top-5) | Gold (Oracle Top-5) | Chênh lệch |
|---|---:|---:|---:|
| `ERR_05_Format_Mismatch` | 31 | 34 | +3 |
| `ERR_02_Noise_Overrides_Memory` | 3 | 1 | -2 |
| `ERR_03_Hallucination_Overrides_RAG` | 9 | 8 | -1 |
| `ERR_01_Gold_Present_Reasoning_Fail` | 6 | 9 | +3 |
| `ERR_04_Dual_Knowledge_Gap` | 7 | 0 | -7 |
| `Correct` | 270 | 274 | +4 |

## Nhánh QWEN (`qwen3-14b` | Judge: `gemini-3.8-flash` | N=326)
- **Kiểm tra khớp `no_rag` (parity check)**: `0` sai khác / 326 câu.

### 1. Bảng tổng hợp Paired Metrics

| Dataset | N | v2 Prec | NoRAG EM | Std v2 EM | Std Gold EM | ΔNoise Std EM | Std v2 Corr | Std Gold Corr | ΔNoise Std Corr | Std v2 Faith | Std Gold Faith | AST v2 EM | AST Gold EM | ΔNoise AST EM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **NQ** | 70 | 0.3257 | 0.4286 | 0.6857 | 0.7714 | **+0.0857** | 0.7943 | 0.8443 | **+0.0500** | 0.9386 | 0.9757 | 0.7143 | 0.7286 | **+0.0143** |
| **BioASQ-Short** | 100 | 0.8820 | 0.4800 | 0.7500 | 0.8100 | **+0.0600** | 0.8540 | 0.8840 | **+0.0300** | 0.9815 | 0.9890 | 0.5800 | 0.6300 | **+0.0500** |
| **PopQA** | 65 | 0.3200 | 0.3385 | 0.7231 | 0.9692 | **+0.2462** | 0.7385 | 0.9800 | **+0.2415** | 0.9615 | 1.0000 | 0.7385 | 0.8154 | **+0.0769** |
| **TriviaQA** | 91 | 0.5560 | 0.6703 | 0.7912 | 0.8901 | **+0.0989** | 0.8484 | 0.9198 | **+0.0714** | 0.9736 | 0.9835 | 0.8681 | 0.8571 | **-0.0110** |
| **Macro-Avg (4 ds)** | 326 | 0.5209 | 0.4793 | 0.7375 | 0.8602 | **+0.1227** | 0.8088 | 0.9070 | **+0.0982** | 0.9638 | 0.9871 | 0.7252 | 0.7578 | **+0.0326** |
| **Micro-Avg (326q)** | 326 | 0.5595 | 0.4939 | 0.7423 | 0.8558 | **+0.1135** | 0.8166 | 0.9046 | **+0.0880** | 0.9661 | 0.9868 | 0.7209 | 0.7515 | **+0.0307** |

### 2. Chẩn đoán Nhiễu truy xuất vs Xung đột tri thức — `Exact Match (EM)`
- **Standard RAG sai ở v2 (Dense Top-5)**: `84/326`
  - **Sửa đúng nhờ thay bằng Golden Context** (*nhiễu/miss truy xuất thuần*): **`46 (54.8%)`**
  - **Vẫn sai ngay cả khi 100% context là Golden Doc**: **`38 (45.2%)`**
- **Regression (`Broken_by_Gold`)**: `9` câu
- **Khi `No RAG` SAI (165 câu)**: `Std Gold` ghi đè thành công `130 (78.8%)`.
  - `Format_Mismatch`: 15 (9.1%)
  - `Abstention_IDK`: 12 (7.3%)
  - `Extraction_Or_Reasoning_Fail`: 5 (3.0%)
  - `Parametric_Bias_Matches_Wrong_NoRAG`: 2 (1.2%)
  - `Parametric_Conflict_Low_Faithfulness`: 1 (0.6%)
- **Khi `No RAG` ĐÚNG (161 câu)**: `Std Gold` giữ đúng `149 (92.5%)`.
  - `Abstention_IDK_When_NoRAG_Right`: 7 (4.3%)
  - `Misread_Gold_Broke_NoRAG`: 5 (3.1%)

| Nhóm chất lượng retrieval v2 (em) | N | Std v2 OK | Std Gold OK | Fixed_by_Gold | Broken_by_Gold |
|---|---:|---:|---:|---:|---:|
| `v2_miss (hit=False)` | 14 | 4 | 13 | 9 | 0 |
| `v2_noisy (hit=True, prec<1)` | 220 | 166 | 190 | 30 | 6 |
| `v2_clean (prec==1.0)` | 92 | 72 | 76 | 7 | 3 |

### 2. Chẩn đoán Nhiễu truy xuất vs Xung đột tri thức — `Judge Correctness ≥ 0.8`
- **Standard RAG sai ở v2 (Dense Top-5)**: `64/326`
  - **Sửa đúng nhờ thay bằng Golden Context** (*nhiễu/miss truy xuất thuần*): **`40 (62.5%)`**
  - **Vẫn sai ngay cả khi 100% context là Golden Doc**: **`24 (37.5%)`**
- **Regression (`Broken_by_Gold`)**: `10` câu
- **Khi `No RAG` SAI (141 câu)**: `Std Gold` ghi đè thành công `123 (87.2%)`.
  - `Abstention_IDK`: 8 (5.7%)
  - `Extraction_Or_Reasoning_Fail`: 8 (5.7%)
  - `Parametric_Bias_Matches_Wrong_NoRAG`: 2 (1.4%)
- **Khi `No RAG` ĐÚNG (185 câu)**: `Std Gold` giữ đúng `169 (91.4%)`.
  - `Abstention_IDK_When_NoRAG_Right`: 11 (5.9%)
  - `Misread_Gold_Broke_NoRAG`: 4 (2.2%)
  - `Low_Faithfulness_Broke_NoRAG`: 1 (0.5%)

| Nhóm chất lượng retrieval v2 (correctness) | N | Std v2 OK | Std Gold OK | Fixed_by_Gold | Broken_by_Gold |
|---|---:|---:|---:|---:|---:|
| `v2_miss (hit=False)` | 14 | 7 | 14 | 7 | 0 |
| `v2_noisy (hit=True, prec<1)` | 220 | 174 | 196 | 29 | 7 |
| `v2_clean (prec==1.0)` | 92 | 81 | 82 | 4 | 3 |

### 3. Dịch chuyển phân loại lỗi ASTUTE RAG (EM, 326 câu)

| Mã lỗi | v2 (Dense Top-5) | Gold (Oracle Top-5) | Chênh lệch |
|---|---:|---:|---:|
| `ERR_05_Format_Mismatch` | 42 | 35 | -7 |
| `ERR_02_Noise_Overrides_Memory` | 1 | 1 | +0 |
| `ERR_03_Hallucination_Overrides_RAG` | 19 | 34 | +15 |
| `ERR_01_Gold_Present_Reasoning_Fail` | 20 | 11 | -9 |
| `ERR_04_Dual_Knowledge_Gap` | 9 | 0 | -9 |
| `Correct` | 235 | 245 | +10 |

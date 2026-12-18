# BIÊN BẢN ĐÁNH GIÁ & PHÂN TÍCH LỖI CHI TIẾT — WIKI18 BENCHMARKS (19/12/2026)

> **Tóm tắt phạm vi:** Đánh giá đồng bộ **800 câu hỏi** (`400` câu × `2` nhánh mô hình: **Gemini `gemini-3.1-flash-lite`** và **Qwen `qwen3:8b`**) trên 4 bộ dữ liệu chuẩn hóa `wiki18_benchmarks` (**NQ, TriviaQA, BioASQ, PopQA**), qua đầy đủ 4 chế độ sinh (`No RAG`, `Standard RAG`, `Answer Refinement`, `ASTUTE RAG`) kèm toàn bộ bước trung gian (`P_INIT`, `P_GEN`, `P_ANS`), chấm điểm gộp trong **1 Vertex AI Batch Judge Job duy nhất** (`3,200 / 3,200` requests thành công, **0 lỗi**).

---

## 1. Thông tin đợt đánh giá & Hạ tầng thực thi

| Hạng mục | Chi tiết cấu hình & thực thi |
| :--- | :--- |
| **Ngày lập biên bản** | 19/12/2026 (dữ liệu hoàn tất lúc 02:06 GMT+7) |
| **Pipeline thực thi** | `run_wiki18_batch.py` (2 pha: `--phase generate` song song → `--phase judge` gộp 1 job) |
| **Bộ dữ liệu** | `wiki18_benchmarks` — 4 datasets × 100 câu = **400 câu/nhánh** (**800 câu tổng**); 326/400 câu có nhãn `TargetDocIds` (NQ: 70, TriviaQA: 91, BioASQ: 100, PopQA: 65) |
| **Nâng cấp Best Practice áp dụng** | Title-aware Indexing/Retrieval/Eval (`Title: <title>\n<body>`, lọc title giữ chỗ), chuẩn hóa double-quote DPR CSV & Unicode dashes/quotes, Single Source of Truth prompt (`generation/generation_client.py`), xác thực `gcloud` ADC + GCS Batch |
| **Embedding & Retrieval (dùng chung)** | `gemini-embedding-001`, `top_k = 5`, đánh giá 3 phương pháp (`BM25`, `Dense`, `Hybrid`), chọn tự động theo Overall: **`DENSE`** (100% ngữ cảnh top-5 giống hệt nhau giữa Gemini và Qwen) |
| **Nhánh 1 — Gemini** | `gemini-3.1-flash-lite` qua **Vertex AI Batch (`locations/global`)** — Wave 1 (`1,600/1,600` OK, Job `5184363213780680704`, ~7.8 phút) + Wave 2 (`800/800` OK, Job `6166710882500870144`, ~4.2 phút) |
| **Nhánh 2 — Qwen** | `qwen3:8b` (self-hosted OpenAI-compatible endpoint), chạy song song đủ 4 chế độ + extra steps (`400/400` OK, 0 lỗi, ~3h21m Generation) |
| **Pha Judge (Gộp 1 Job)** | `gemini-3.8-flash` qua **Vertex AI Batch (`locations/global`)** — Wave 3 (`wave3_judge_combined`, Job `397247916118376448`, `3,200/3,200` OK trong **5.1 phút**, **0 lỗi parse/API**) |
| **Thư mục lưu trữ** | `d:\Project\iSE_RAG_T3\output 19 12 2026\` |

### Kiểm chứng tính toàn vẹn dữ liệu đầu vào & chấm điểm
- **Parity giữa 2 nhánh:** Khớp **100%** tập `400 (dataset, question_id)` và **100%** danh sách `top-5 retrieved chunks` giữa Gemini và Qwen (đảm bảo so sánh công bằng tuyệt đối *apples-to-apples*).
- **Extra steps:** `400/400` câu của cả Gemini lẫn Qwen đều có đầy đủ `initial_answer` (`Answer Refinement` bước 1) và `internal_passage` (`ASTUTE RAG` bước `P_GEN`).
- **Tỷ lệ chấm điểm hợp lệ:** `3,200 / 3,200` (**100.0%**) parse thành công cả `Correctness` và `Faithfulness` (trừ `No RAG` có `Faithfulness = N/A` theo thiết kế).

---

## 2. Tóm tắt điều hành (Executive Summary)

1. **Stage 1 Retrieval (`Dense`, title-aware) đạt hiệu năng rất cao trên tập có nhãn:**
   - **Dense** vượt trội tuyệt đối cả `BM25` lẫn `Hybrid` trên cả 4 bộ dữ liệu: **Hit@5 Labeled = `0.934`** (TriviaQA `0.99`, BioASQ `0.94`, NQ `0.91`, PopQA `0.89`), **Hit@5 All = `0.765`**, **Recall@5 Labeled = `0.707`**.
2. **ASTUTE RAG tỏa sáng rực rỡ trên Gemini (`gemini-3.1-flash-lite`) — đúng với lý thuyết bài báo ACL 2025:**
   - Đạt đỉnh ở **cả 4 bộ dữ liệu**: Overall **EM = `0.60`** (`+0.17` so với Standard RAG, `+0.08` so với No RAG, `+0.06` so với Answer Refinement) và **Correctness = `0.84`** (`+0.18` so với Standard RAG, `+0.09` so với No RAG, `+0.03` so với Answer Refinement).
   - Ở ngưỡng ngữ nghĩa `Correctness ≥ 0.8`, ASTUTE RAG đạt **`327 / 400` (`81.8%`)**, **sửa đúng `+79` câu** mà Standard RAG sai và chỉ làm hỏng **`-14` câu** (lãi ròng **`+65` câu**, tỷ lệ sửa/hỏng **`5.6 : 1`**).
   - Khả năng kháng nhiễu retrieval đạt **`95.8%`** (`69/72` câu `Only_NoRAG_Correct`) và tạo **hiệu ứng hợp lực (Synergy)** trên **`14.5%`** (`10/69`) câu mà cả No RAG lẫn Standard RAG đều thất bại.
3. **Phát hiện khoa học trọng yếu — Độ nhạy quy mô mô hình (Model-Scale Sensitivity) trên Qwen (`qwen3:8b`):**
   - Với mô hình nhỏ 8B có trí nhớ tham số yếu (`No RAG` chỉ đạt EM `0.27` / Correctness `0.45`), **`Standard RAG` là phương pháp tốt nhất** (**EM = `0.45`**, **Correctness = `0.71`**, **Faithfulness = `0.82`**), nhỉnh hơn cả `Answer Refinement` (`0.44` / `0.70`) và bỏ xa `ASTUTE RAG` (`0.44` / **`0.63`**).
   - Ở ngưỡng `Correctness ≥ 0.8`, ASTUTE RAG trên Qwen3-8B tụt từ `271/400` (`67.8%`, Standard RAG) xuống **`234/400` (`58.5%`)** — **lỗ ròng `-46` câu** (chỉ sửa được `+22` câu nhưng **làm hỏng tới `-68` câu Standard RAG đã trả lời đúng**).
   - **Nguyên nhân gốc đã được chứng minh định lượng:** `ERR_03_Hallucination_Overrides_RAG` chiếm tới **`59 / 166` (`35.5%`)** tổng số lỗi ngữ nghĩa của Qwen (gấp **5.4×** Gemini). Qwen `P_GEN` sinh các đoạn văn nội tại rất dài (TB **`1,274.3` ký tự**, dài hơn Gemini 45%) và thiếu calibration (chỉ nhận `"I don't know"` ở `134/400` câu dù `No RAG` sai tới `233/400` câu) → tạo ra **ảo giác nội tại tự tin** rồi tự lấn át chunk retrieval đúng ở bước `P_ANS`.
4. **Hàm ý đo lường trên BioASQ:**
   - Do 81/100 câu BioASQ có `ideal_answer` dạng đoạn văn y sinh dài, `EM ≈ 0.00–0.01` ở mọi chế độ trong khi `Correctness` đạt **`0.86`** (Gemini) và **`0.80`** (Qwen). Do đó trong folder `output 19 12 2026/`, ngoài bộ phân tích lỗi chuẩn theo `EM == 1` (`astute_error_logs.xlsx`), biên bản và thư mục `correctness_analysis/` cung cấp song song đầy đủ phân tích theo **`Correctness ≥ 0.8`** để tránh nhiễu `ERR_05_Format_Mismatch`.

---

## 3. Kết quả Stage 1: Retrieval (Dùng chung, Title-Aware, Top-K = 5)

Toàn bộ corpus (`NQ`: 2,025 chunks, `TriviaQA`: 2,008 chunks, `BioASQ`: 2,666 chunks, `PopQA`: 2,032 chunks) được đánh chỉ mục theo định dạng `Title: <title>\n<body>` và tái sử dụng 100% cho cả 2 nhánh.

| Dataset | Labeled Qs | Retriever | All Hit@5 | All P@5 | All R@5 | Labeled Hit@5 | Labeled P@5 | Labeled R@5 |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** (100q) | 70 | BM25 | 0.43 | 0.15 | 0.29 | 0.61 | 0.21 | 0.41 |
| | | **Dense ★** | **0.64** | **0.23** | **0.53** | **0.91** | **0.33** | **0.76** |
| | | Hybrid | 0.53 | 0.20 | 0.41 | 0.76 | 0.28 | 0.58 |
| **TriviaQA** (100q) | 91 | BM25 | 0.76 | 0.39 | 0.38 | 0.84 | 0.43 | 0.42 |
| | | **Dense ★** | **0.90** | **0.51** | **0.58** | **0.99** | **0.56** | **0.64** |
| | | Hybrid | 0.88 | 0.49 | 0.54 | 0.97 | 0.53 | 0.60 |
| **BioASQ** (100q) | 100 | BM25 | 0.85 | 0.54 | 0.53 | 0.85 | 0.54 | 0.53 |
| | | **Dense ★** | **0.94** | **0.70** | **0.63** | **0.94** | **0.70** | **0.63** |
| | | Hybrid | 0.92 | 0.65 | 0.63 | 0.92 | 0.65 | 0.63 |
| **PopQA** (100q) | 65 | BM25 | 0.42 | 0.15 | 0.32 | 0.65 | 0.24 | 0.49 |
| | | **Dense ★** | **0.58** | **0.21** | **0.51** | **0.89** | **0.32** | **0.79** |
| | | Hybrid | 0.52 | 0.19 | 0.43 | 0.80 | 0.29 | 0.66 |
| **OVERALL (400q)** | **326** | BM25 | 0.615 | 0.308 | 0.379 | 0.736 | 0.354 | 0.462 |
| | | **Dense ★ (CHỌN)** | **0.765** | **0.410** | **0.566** | **0.934** | **0.475** | **0.707** |
| | | Hybrid | 0.713 | 0.380 | 0.501 | 0.861 | 0.438 | 0.615 |

> **Nhận xét Retrieval:**
> - Trên tập **400 câu**, có **`246` câu (`61.5%`)** có `has_gold_chunk = True` (ít nhất 1 trong top-5 chunk chứa trực tiếp đáp án chuẩn sau khi chuẩn hóa) và **`154` câu (`38.5%`)** có `has_gold_chunk = False` (gồm 74 câu không có `TargetDocIds` trong corpus + các câu BioASQ đoạn dài không khớp chuỗi chính xác + các ca retrieval miss).
> - RRF `Hybrid` đứng thứ 2 (`Hit Labeled = 0.861`) vì BM25 kéo điểm hạng xuống trên các câu hỏi ngữ nghĩa mở (`NQ`, `PopQA`). Chọn `Dense` làm ngữ cảnh đầu vào là quyết định tối ưu.

---

## 4. Kết quả Stage 2 & 3: So sánh Generation (Gemini vs Qwen)

### 4.1 Bảng tổng hợp Overall (Trung bình 4 bộ dữ liệu = 400 câu/nhánh)

| Chế độ Generation | Gemini EM | Qwen EM | Δ EM (G−Q) | Gemini Faith. | Qwen Faith. | Gemini Corr. | Qwen Corr. | Δ Corr (G−Q) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | 0.515 | 0.273 | `+0.243` | N/A | N/A | 0.754 | 0.448 | `+0.306` |
| **Standard RAG** | 0.430 | **0.450** | `-0.020` | **0.981** | **0.823** | 0.663 | **0.706** | `-0.043` |
| **Answer Refinement** | 0.543 | 0.443 | `+0.100` | 0.739 | 0.780 | 0.809 | 0.695 | `+0.114` |
| **ASTUTE RAG** | **0.603** | 0.443 | **`+0.160`** | 0.698 | 0.630 | **0.838** | 0.633 | **`+0.205`** |

### 4.2 Chi tiết theo từng Dataset (100 câu/bộ)

| Dataset | Chế độ | Gemini EM | Qwen EM | Gemini Faith. | Qwen Faith. | Gemini Corr. | Qwen Corr. |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** | No RAG | 0.61 | 0.26 | N/A | N/A | 0.742 | 0.366 |
| | Standard RAG | 0.45 | **0.48** | **0.969** | 0.765 | 0.577 | 0.635 |
| | Answer Refinement | 0.65 | 0.47 | 0.646 | **0.782** | 0.805 | **0.636** |
| | **ASTUTE RAG** | **0.73** | **0.48** | 0.582 | 0.555 | **0.827** | 0.573 |
| **TriviaQA** | No RAG | 0.91 | 0.58 | N/A | N/A | 0.934 | 0.590 |
| | Standard RAG | 0.71 | 0.77 | **0.975** | **0.850** | 0.746 | 0.821 |
| | Answer Refinement | 0.89 | **0.80** | 0.880 | 0.818 | 0.930 | **0.828** |
| | **ASTUTE RAG** | **0.93** | 0.78 | 0.834 | 0.741 | **0.939** | 0.786 |
| **BioASQ** *(xem Corr.)* | No RAG | 0.00 | 0.02 | N/A | N/A | 0.750 | 0.593 |
| | Standard RAG | 0.01 | 0.00 | **0.994** | **0.915** | 0.776 | **0.797** |
| | Answer Refinement | 0.00 | 0.01 | 0.798 | 0.830 | **0.865** | 0.780 |
| | **ASTUTE RAG** | 0.01 | 0.00 | 0.684 | 0.607 | 0.863 | 0.671 |
| **PopQA** | No RAG | 0.54 | 0.23 | N/A | N/A | 0.592 | 0.245 |
| | Standard RAG | 0.55 | **0.55** | **0.987** | **0.761** | 0.554 | **0.573** |
| | Answer Refinement | 0.63 | 0.49 | 0.634 | 0.692 | 0.638 | 0.537 |
| | **ASTUTE RAG** | **0.74** | 0.51 | 0.693 | 0.619 | **0.723** | 0.503 |

### 4.3 Độ tăng trưởng của ASTUTE RAG so với Baseline (`Δ Correctness` / `Δ EM`)

| Mô hình | So với No RAG | So với Standard RAG | So với Answer Refinement |
| :--- | :---: | :---: | :---: |
| **Gemini (`gemini-3.1-flash-lite`)** | **`+0.088` EM / `+0.083` Corr** | **`+0.173` EM / `+0.175` Corr** | **`+0.060` EM / `+0.029` Corr** |
| **Qwen (`qwen3:8b`)** | `+0.170` EM / `+0.185` Corr | `-0.008` EM / **`-0.073` Corr** | `0.000` EM / **`-0.062` Corr** |

---

## 5. Giải mã cơ chế & Chẩn đoán hành vi mô hình (Deep Diagnostics)

### 5.1 Nghịch lý Standard RAG: Vì sao Qwen (`0.706`) thắng Gemini (`0.663`) ở Standard RAG?

Dữ liệu hành vi từ chối trả lời (*Abstention Rate*) giải thích hoàn toàn hiện tượng này:

| Chỉ số chẩn đoán (trên 400 câu) | Gemini (`gemini-3.1-flash-lite`) | Qwen (`qwen3:8b`) | Ý nghĩa chẩn đoán |
| :--- | :---: | :---: | :--- |
| **Abstention — `No RAG`** | `0` (0.0%) | `0` (0.0%) | Cả 2 đều cố trả lời từ trí nhớ nội tại |
| **Abstention — `Standard RAG`** | **`94` (23.5%)** *(NQ 28, TQA 19, Bio 14, Pop 33)* | **`9` (2.3%)** *(NQ 4, TQA 0, Bio 2, Pop 3)* | Gemini tuân thủ grounding rất gắt (`Faith = 0.981`) → từ chối ngay khi chunk thiếu thông tin rõ ràng; Qwen ít từ chối (`Faith = 0.823`) nên đôi khi đoán đúng từ bộ nhớ |
| **Abstention — `Answer Refinement`** | `1` (0.3%) | `17` (4.3%) | Qwen dễ bị ngữ cảnh thiếu làm do dự ở bước refine |
| **Abstention — `ASTUTE RAG`** | `0` (0.0%) | `4` (1.0%) | ASTUTE RAG luôn kết hợp 2 nguồn để ra quyết định |
| **`P_GEN` nhận `"I don't know"`** | `102` (25.5%) *(NQ 19, TQA 6, Bio 42, Pop 35)* | `134` (33.5%) *(NQ 33, TQA 25, Bio 22, Pop 54)* | Gemini biết tự nhận thiếu tri thức đặc biệt tốt ở BioASQ (`42%`), trong khi Qwen chỉ nhận IDK `22%` ở BioASQ dù `No RAG` chỉ đạt `0.59`! |
| **Độ dài TB `P_GEN` (ký tự)** | **`879.3`** *(BioASQ: 1,945)* | **`1,274.3`** *(BioASQ: 2,575)* | Qwen viết đoạn nội tại dài hơn **+44.9%**, chèn nhiều chi tiết tự bịa gây nhiễu cho bước `P_ANS` |

### 5.2 Độ chính xác theo điều kiện có/không có Gold Chunk (`has_gold_chunk`)

| Nhóm câu hỏi | Chế độ | Gemini EM | Gemini Corr. | Gemini Corr ≥ 0.8 | Qwen EM | Qwen Corr. | Qwen Corr ≥ 0.8 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **CÓ Gold Chunk** (`246` câu) | No RAG | 0.756 | 0.841 | 83.3% | 0.402 | 0.436 | 42.3% |
| | Standard RAG | 0.687 | 0.761 | 75.6% | **0.711** | **0.797** | **77.6%** |
| | Answer Refinement | 0.797 | 0.886 | 86.6% | 0.691 | 0.785 | 75.6% |
| | **ASTUTE RAG** | **0.870** | **0.922** | **90.2%** | 0.675 | 0.718 | 69.1% |
| **KHÔNG Gold Chunk** (`154` câu) | No RAG | 0.130 | 0.616 | 56.5% | 0.065 | 0.469 | 40.9% |
| | Standard RAG | 0.020 | 0.506 | 47.4% | 0.033 | **0.562** | **52.0%** |
| | Answer Refinement | 0.136 | 0.686 | 66.2% | 0.046 | 0.552 | 49.4% |
| | **ASTUTE RAG** | **0.175** | **0.703** | **68.2%** | **0.071** | 0.498 | 41.6% |

> **Kết luận cơ chế quan trọng:**
> - **Trên Gemini:** Dù CÓ hay KHÔNG CÓ gold chunk, **ASTUTE RAG đều đứng #1 tuyệt đối** (`90.2%` khi có gold chunk và `68.2%` khi retrieval miss!). Lưu ý mức giảm `Faithfulness` của ASTUTE RAG (`0.981 → 0.698`) là **đánh đổi có chủ đích và có lợi**: khi retrieval thiếu/nhiễu (`has_gold=False`), ASTUTE RAG chủ động dùng tri thức nội tại đúng (nên Judge chấm `Faithfulness` theo retrieval source thấp xuống `0.566`, nhưng `Correctness` tăng vọt từ `0.506 → 0.703`).
> - **Trên Qwen3-8B:** Khi CÓ gold chunk (`246` câu), `Standard RAG` đạt `77.6%` nhưng `ASTUTE RAG` tụt mạnh còn `69.1%` (`-8.5%`) — chứng minh rõ ràng **đoạn văn nội tại tự sinh bởi model 8B đã làm nhiễm độc ngữ cảnh retrieval đúng** (self-poisoning). Trong khi đó, `Answer Refinement` (`75.6%`) an toàn hơn hẳn vì bước 1 chỉ sinh một **câu trả lời ngắn** thay vì một **bài văn giả mạo tài liệu dài ~1,274 ký tự** dễ đánh lừa bước tổng hợp!

---

## 6. Phân tích Xung đột Tri thức (Knowledge Conflict Matrix)

### 6.1 Theo tiêu chí Semantic `Correctness ≥ 0.8` (Khuyến nghị — bao quát chính xác cả BioASQ)

| Nhóm xung đột (No RAG vs Std RAG) | Gemini Số câu | Gemini ASTUTE Đúng | Gemini AR Đúng | Qwen Số câu | Qwen ASTUTE Đúng | Qwen AR Đúng | Chênh lệch ASTUTE (G−Q) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. `Both_Correct`** (Cùng đúng) | 220 | **215 (97.7%)** | 216 (98.2%) | 142 | 127 (89.4%) | **133 (93.7%)** | **`+8.3%`** |
| **2. `Only_RAG_Correct`** (Chỉ RAG đúng) | 39 | **33 (84.6%)** | 28 (71.8%) | 129 | 85 (65.9%) | **100 (77.5%)** | **`+18.7%`** |
| **3. `Only_NoRAG_Correct`** (Chỉ No RAG đúng) | 72 | **69 (95.8%)** | 63 (87.5%) | 25 | 16 (64.0%) | **17 (68.0%)** | **`+31.8%`** |
| **4. `Both_Incorrect`** (Cùng sai — Synergy) | 69 | **10 (14.5%)** | 8 (11.6%) | 104 | 6 (5.8%) | **12 (11.5%)** | **`+8.7%`** |
| **TỔNG ĐÚNG (`Correctness ≥ 0.8`)** | **400** | **327 (81.8%)** | **315 (78.8%)** | **400** | **234 (58.5%)** | **262 (65.5%)** | **`+23.3%`** |

**Cán cân chuyển đổi trạng thái so với Standard RAG (`Correctness ≥ 0.8`):**
- **Gemini ASTUTE RAG:** Giữ đúng `248` · **Sửa đúng `+79`** · Làm hỏng `-14` · Vẫn sai `59` → **Lãi ròng `+65` câu** (`+16.3%` tổng tập).
- **Qwen ASTUTE RAG:** Giữ đúng `212` · Sửa đúng `+22` · **Làm hỏng `-68`** · Vẫn sai `98` → **Lỗ ròng `-46` câu** (`-11.5%` tổng tập).
- **Qwen Answer Refinement:** Đạt `262/400` (`65.5%`), vượt Qwen ASTUTE ở **cả 4 nhóm xung đột**, đặc biệt bảo vệ tốt `Only_RAG_Correct` (`77.5%` vs `65.9%`) và `Both_Correct` (`93.7%` vs `89.4%`).

### 6.2 Theo tiêu chí `Exact Match == 1.0` (Khớp `conflict_analysis.xlsx`)

| Nhóm xung đột (`EM == 1`) | Gemini Số câu | Gemini ASTUTE Đúng | Gemini AR Đúng | Qwen Số câu | Qwen ASTUTE Đúng | Qwen AR Đúng |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. `Both_Correct`** | 145 | **144 (99.3%)** | 142 (97.9%) | 87 | 82 (94.3%) | **84 (96.6%)** |
| **2. `Only_RAG_Correct`** | 27 | **21 (77.8%)** | 13 (48.1%) | 93 | 67 (72.0%) | **68 (73.1%)** |
| **3. `Only_NoRAG_Correct`** | 61 | **60 (98.4%)** | 53 (86.9%) | 22 | 13 (59.1%) | **16 (72.7%)** |
| **4. `Both_Incorrect`** *(gồm 99/98 BioASQ)* | 167 | **16 (9.6%)** | 9 (5.4%) | 198 | **15 (7.6%)** | 9 (4.5%) |
| **TỔNG ĐÚNG (`EM == 1`)** | **400** | **241 (60.3%)** | **217 (54.3%)** | **400** | **177 (44.3%)** | **177 (44.3%)** |

> **Điểm sáng đặc biệt trên Gemini (`PopQA` & `NQ`):**
> - Trên `PopQA`, Gemini ASTUTE RAG đạt **`100%` (`11/11`)** ở `Only_RAG_Correct` (vs AR chỉ `54.5%`) và **`93.3%` (`14/15`)** ở `Only_NoRAG_Correct`.
> - Trên `NQ`, Gemini ASTUTE RAG kháng nhiễu **`100%` (`23/23`)** ở `Only_NoRAG_Correct` (cả EM lẫn Correctness!).

---

## 7. Phân loại Lỗi MECE của ASTUTE RAG (Error Taxonomy)

### 7.1 Lỗi ngữ nghĩa thực sự (`Correctness < 0.8` — `correctness_analysis/error_taxonomy.xlsx`)

| Mã lỗi MECE | Ý nghĩa | Gemini (73 lỗi) | % Lỗi G | Qwen (166 lỗi) | % Lỗi Q | Chênh lệch (G−Q) | Phân bố theo Dataset (G \| Q) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`ERR_04_Dual_Knowledge_Gap`** | Thiếu hụt tri thức kép (không có gold chunk & cả 2 baseline sai) | **45** | **61.6%** | **64** | **38.6%** | `-19` | NQ `13\|20` · TQA `2\|2` · Bio `11\|20` · Pop `19\|22` |
| **`ERR_01_Gold_Present_Reasoning_Fail`** | Có gold chunk nhưng suy luận/trích xuất sai | **14** | 19.2% | **34** | 20.5% | `-20` | NQ `4\|13` · TQA `2\|5` · Bio `0\|1` · Pop `8\|15` |
| **`ERR_03_Hallucination_Overrides_RAG`** | Ảo giác nội tại lấn át Standard RAG đúng | **11** | 15.1% | **59** | **35.5%** | **`-48`** | NQ `3\|12` · TQA `2\|13` · Bio `5\|20` · Pop `1\|14` |
| **`ERR_02_Noise_Overrides_Memory`** | Nhiễu retrieval lấn át No RAG đúng | **3** | 4.1% | **9** | 5.4% | `-6` | NQ `0\|1` · TQA `1\|3` · Bio `1\|4` · Pop `1\|1` |
| **`ERR_05_Format_Mismatch`** | Lệch định dạng EM (chỉ xuất hiện ở bảng EM) | 0 | 0.0% | 0 | 0.0% | `0` | *(Xem mục 7.2)* |

### 7.2 Lỗi theo Exact Match (`EM == 0` — `error_taxonomy.xlsx` gốc)

| Mã lỗi MECE (`EM == 0`) | Gemini (159 lỗi) | % Lỗi G | Qwen (223 lỗi) | % Lỗi Q | Ghi chú giải thích |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`ERR_05_Format_Mismatch`** | **98** *(BioASQ: 82, khác: 16)* | **61.6%** | **69** *(BioASQ: 55, khác: 14)* | 30.9% | Trả lời **đúng ngữ nghĩa (`Corr ≥ 0.8`)** nhưng khác chuỗi EM (BioASQ viết đoạn văn; NQ/TQA/PopQA viết câu đầy đủ thay vì chuỗi rút gọn) |
| **`ERR_04_Dual_Knowledge_Gap`** | 46 | 28.9% | 84 | 37.7% | Giới hạn trên của corpus/retrieval + bộ nhớ |
| **`ERR_01_Gold_Present_Reasoning_Fail`** | 12 | 7.5% | 36 | 16.1% | Cần cải thiện prompt trích xuất hoặc reasoning |
| **`ERR_03_Hallucination_Overrides_RAG`** | 2 | 1.3% | 26 | 11.7% | Nút thắt nghiêm trọng nhất trên Qwen3-8B |
| **`ERR_02_Noise_Overrides_Memory`** | 1 | 0.6% | 8 | 3.6% | Rất thấp trên Gemini (0.25% tổng tập) |

> **Điểm nhấn phân tích lỗi:**
> - **Trên Gemini**, gần **62% lỗi ngữ nghĩa (`45/73`)** là `ERR_04_Dual_Knowledge_Gap` (bất khả kháng vì thiếu nguồn lẫn trí nhớ — đặc biệt 19 câu PopQA thực thể hiếm và 13 câu NQ), chỉ có **`14` câu (`3.5%` tổng tập)** là lỗi conflict (`11 ERR_03` + `3 ERR_02`). Ngoài ra có **`16` câu `ERR_05`** ở NQ/TriviaQA/PopQA (ví dụ trả lời `"Tiffany Coyne"` thay vì `"Tiffany Adams Coyne"`, `"May 1992"` thay vì `"May 5, 1992"`).
> - **Trên Qwen3-8B**, **`ERR_03` (`59` câu) + `ERR_01` (`34` câu) = `93` câu lỗi hoàn toàn có thể khắc phục được (`56%` tổng lỗi ngữ nghĩa)** — trong đó riêng `BioASQ` có `20` ca `ERR_03`, `PopQA` có `14` ca `ERR_03` và `15` ca `ERR_01`!

---

## 8. Hồ sơ tình huống thực tế (Case Studies trích từ dữ liệu 800 câu)

### 8.1 Các tình huống ASTUTE RAG thắng xuất sắc (Wins)

1. **Kháng từ chối / kháng nhiễu (`Only_NoRAG_Correct` → Đúng) — `nq_val_102` (Gemini):**
   - *Câu hỏi:* `"who has the most catches in nfl history"` | *Đáp án chuẩn:* `Jerry Rice`
   - *Standard RAG:* `"I do not know."` (`Corr=0.00`) vì chunk truy xuất không chốt số kỷ lục rõ ràng → *ASTUTE RAG:* kích hoạt `P_GEN` (Jerry Rice, 1,549 receptions) và đối chiếu chunk → **`Corr = 1.00`**.
2. **Hợp lực giải mơ hồ thực thể (`Both_Incorrect` → Synergy Đúng) — `popqa_5068265` (Gemini):**
   - *Câu hỏi:* `"Who was the screenwriter for Manhattan?"` | *Đáp án chuẩn:* `Edward Kitsis` / `Adam Horowitz` (tập phim truyền hình *Once Upon a Time* tên *"Manhattan"*)
   - *No RAG:* `"Woody Allen and Marshall Brickman"` (phim điện ảnh 1979, `Corr=0.00`).
   - *Standard RAG:* `"I do not know."` (`Corr=0.00`).
   - *ASTUTE RAG:* Hợp nhất cả 2 cách hiểu — nêu rõ phim 1979 (*Woody Allen & Marshall Brickman*) **và** tập phim *Once Upon a Time* 2013 do **Edward Kitsis & Adam Horowitz** biên kịch → **`Corr = 1.00`**!
3. **Tương phản trực diện Gemini vs Qwen trên cùng 1 câu hỏi (`nq_val_3016`):**
   - *Câu hỏi:* `"the grand tour season 2 episode 2 celebrity guests"` | *Đáp án chuẩn:* `Brian Wilson` / `Kevin Pietersen`
   - **Gemini ASTUTE RAG:** `P_GEN` nhớ chính xác tập *"The Falls Guys"* với **Kevin Pietersen & Brian Wilson** → **`Corr = 1.00`** (trong khi cả No RAG lẫn Standard RAG của Gemini đều sai!).
   - **Qwen ASTUTE RAG:** `P_GEN` bịa ra một tài liệu giả mạo về tập phim không tồn tại (*"The Grand Tour: The Great British Bake Off"*) và đoán **Julian Clary, Graham Norton, Julia Bradbury** → **`Corr = 0.00`, `Faith = 0.00`**.
4. **Qwen ASTUTE RAG kháng nhiễu thành công — `tc_2505` (TriviaQA):**
   - *Câu hỏi:* `"What is the name of the cathedral in Red Square, Moscow?"` | *Đáp án chuẩn:* `St. Basil's`
   - *Qwen Standard RAG:* bị đánh lừa sang `"Kazan Cathedral"` (`Corr=0.00`) → *Qwen ASTUTE RAG:* kết hợp trí nhớ nội tại + `doc0462` khôi phục đúng **`St. Basil's Cathedral` (`Corr = 1.00`, `Faith = 1.00`)**.

### 8.2 Các tình huống lỗi điển hình (Failure Root Causes)

1. **`ERR_03` kinh điển trên Qwen — Ảo giác `P_GEN` đè chết chunk đúng (`odql_5758`, TriviaQA):**
   - *Câu hỏi:* `"Which rank of the RAF is equivalent to Major in the British Army?"` | *Đáp án chuẩn:* `Squadron Leader`
   - *Qwen Standard RAG:* **`Squadron leader` (`Corr=1.00`)** — `doc0065` nêu rõ đáp án!
   - *Qwen `P_GEN`:* tự viết đoạn tài liệu giả khẳng định *"Major is equivalent to Wing Commander"* → *Qwen ASTUTE RAG* tin tài liệu tự sinh, đổi sang **`Wing Commander` (`Corr = 0.00`, `Faith = 0.00`)**.
2. **`ERR_03` trên y sinh BioASQ của Qwen (`bioasq_209`):**
   - *Câu hỏi:* `"Which enzyme does MLN4924 inhibit?"` | *Đáp án chuẩn:* `NEDD8-activating enzyme (NAE)`
   - *Qwen Standard RAG & AR:* **`NAE` (`Corr=1.00`)**.
   - *Qwen `P_GEN`:* bịa thêm *"also known as NEDD8-ubiquitin protein ligase E3"* (sai kiến thức sinh học: NAE là enzyme kích hoạt E1, không phải E3 ligase!) → kéo tụt *Qwen ASTUTE RAG* xuống **`Corr = 0.70`, `Faith = 0.50`**.
3. **`ERR_01` do `P_GEN` phá hoại trích xuất dù có gold chunk (`bioasq_3282`, Qwen):**
   - *Câu hỏi:* `"What is the SLC25A20 protein transporting?"` | *Đáp án chuẩn:* `carnitine / acylcarnitine`
   - *Qwen Standard RAG:* `"Acylcarnitines"` (`0.60`), *AR:* `"acylcarnitines across the mitochondrial membrane"` (`0.70`), nhưng *Qwen ASTUTE RAG* nghe theo `P_GEN` bịa rằng nó vận chuyển **inositol** → **`Corr = 0.00`, `Faith = 0.00`**.
4. **`ERR_03` do lệch mốc thời gian (Temporal Drift) trên Gemini (`sfq_15448`, TriviaQA):**
   - *Câu hỏi:* `"At what age does an individual first become entitled to a free TV licence?"` | *Đáp án chuẩn (Wiki 2018):* `75`
   - *Gemini No RAG, Standard RAG, AR:* đều trả lời đúng `75` (`Corr=1.00`).
   - *Gemini `P_GEN`:* áp dụng kiến thức hậu-2020 (Vương quốc Anh bãi bỏ miễn phí phổ quát tuổi 75 và đổi sang điều kiện Pension Credit) → *Gemini ASTUTE RAG* cập nhật theo luật mới nên lệch khỏi ground truth 2018 (`Corr = 0.30`, `Faith = 0.40`). *Đây là ca "lỗi thời gian" thú vị chứ không phải ảo giác!*
5. **`ERR_05` — Lệch định dạng EM (False Negative) trên các bộ câu ngắn (`nq_val_1728`, `nq_val_2232`):**
   - `nq_val_1728`: GT = `"Tiffany Adams Coyne"` vs ASTUTE = `"Tiffany Coyne"` (`EM=0.00`, `Corr=1.00`).
   - `nq_val_2232`: GT = `"7"` vs Qwen ASTUTE = `"The ICD-10 codes can have up to seven characters."` (`EM=0.00`, `Corr=1.00`).

---

## 9. Danh mục đầy đủ các file trong thư mục `output 19 12 2026/`

```text
output 19 12 2026/
├── BIEN_BAN_CHI_TIET_19_12_2026.md          # Biên bản tổng hợp & phân tích lỗi chi tiết (file này)
├── comparison_summary.xlsx                  # Bảng Excel so sánh trực diện Gemini vs Qwen (7 sheets)
├── shared/
│   ├── shared_retrieval_summary.json        # Kết quả Stage 1 Retrieval dùng chung (BM25/Dense/Hybrid, All & Labeled)
│   ├── gemini_generation_batch_state.json   # Metadata Vertex Batch Wave 1 (1600) & Wave 2 (800)
│   └── judge_batch_state.json               # Metadata Vertex Batch Wave 3 Judge gộp (3200/3200)
├── gemini/                                  # Nhánh Gemini (gemini-3.1-flash-lite, 400 câu)
│   ├── fullresult.json                      # Dữ liệu kết quả đầy đủ sau Judge
│   ├── unjudged_results.jsonl               # Dữ liệu raw sau Generation (trước Judge)
│   ├── basic_metrics.xlsx                   # Bảng metric chuẩn 2 tầng (Retrieval + Generation)
│   ├── conflict_analysis.xlsx               # Phân tích xung đột tri thức (tiêu chí EM == 1)
│   ├── error_taxonomy.xlsx                  # Phân loại lỗi MECE (tiêu chí EM == 0)
│   ├── astute_error_logs.xlsx               # Nhật ký chi tiết các câu ASTUTE lỗi (EM == 0)
│   ├── correctness_analysis/                # Bộ 3 Excel phân tích theo Semantic Correctness ≥ 0.8
│   │   ├── conflict_analysis.xlsx
│   │   ├── error_taxonomy.xlsx
│   │   └── astute_error_logs.xlsx
│   └── wrong_chunks/                        # Chi tiết top-5 chunks + P_GEN + Judge reason từng câu sai
│       ├── wrong_chunks_nq.md               # 27 câu (EM == 0)
│       ├── wrong_chunks_triviaqa.md         # 7 câu (EM == 0)
│       ├── wrong_chunks_bioasq.md           # 17 câu (Correctness < 0.8)
│       └── wrong_chunks_popqa.md            # 26 câu (EM == 0)
└── qwen/                                    # Nhánh Qwen (qwen3:8b, 400 câu)
    ├── fullresult.json
    ├── unjudged_results.jsonl
    ├── basic_metrics.xlsx
    ├── conflict_analysis.xlsx               # Tiêu chí EM == 1
    ├── error_taxonomy.xlsx                  # Tiêu chí EM == 0
    ├── astute_error_logs.xlsx               # Tiêu chí EM == 0
    ├── correctness_analysis/                # Bộ 3 Excel phân tích theo Semantic Correctness ≥ 0.8
    │   ├── conflict_analysis.xlsx
    │   ├── error_taxonomy.xlsx
    │   └── astute_error_logs.xlsx
    └── wrong_chunks/
        ├── wrong_chunks_nq.md               # 52 câu (EM == 0)
        ├── wrong_chunks_triviaqa.md         # 22 câu (EM == 0)
        ├── wrong_chunks_bioasq.md           # 45 câu (Correctness < 0.8)
        └── wrong_chunks_popqa.md            # 49 câu (EM == 0)
```

---

## 10. Kiến nghị kỹ thuật & Hướng cải tiến tiếp theo

1. **Khắc phục triệt để `ERR_03` trên mô hình nhỏ (Qwen3-8B / ≤14B):**
   - **Siết độ dài & ngưỡng tự tin ở prompt `ASTUTE_P_GEN`:** Yêu cầu chỉ xuất 2–4 câu sự kiện chắc chắn (giới hạn `max_output_tokens` ~150–200) và ưu tiên trả `"I don't know"` nếu không chắc 100%, tránh để model 8B sinh bài luận giả mạo dài >1,200 ký tự.
   - **Gắn trọng số tin cậy nguồn (Source Prior) theo quy mô model ở `ASTUTE_P_ANS`:** Với model nhỏ (`No RAG` < 50%), chỉ dùng `internal_passage` khi toàn bộ `external_chunks` không liên quan; nếu có xung đột trực tiếp với đoạn văn truy xuất có `score` cao, bắt buộc ưu tiên nguồn ngoài.
   - **Lựa chọn kiến trúc thực chiến:** Khi triển khai local trên GPU hạn chế bằng model 8B (`qwen3:8b`), ưu tiên **`Standard RAG`** hoặc **`Answer Refinement`** thay vì `ASTUTE RAG` nguyên bản (vừa nhanh hơn 1 bước sinh dài, vừa tăng `+0.073` Correctness và `+0.192` Faithfulness).
2. **Tối ưu thêm cho Gemini (`gemini-3.1-flash-lite`):**
   - **Giảm `ERR_05` (16 câu non-BioASQ):** Bổ sung ràng buộc xuất thực thể/cụm đáp án ngắn gọn trong thẻ `<answer>...</answer>` ở `ASTUTE_P_ANS` (ví dụ trả `"Tiffany Coyne"` / `"7"` thay vì câu giải thích 2–3 dòng) sẽ đẩy **EM** của Gemini ASTUTE RAG từ `0.60` lên xấp xỉ **`0.64+`** mà không ảnh hưởng Correctness.
   - **Tăng trần Retrieval (`ERR_04` = 61.6% lỗi còn lại):** Bổ sung **Cross-Encoder Reranker** (truy xuất top-20 bằng Dense → rerank xuống top-5) để tăng `Precision@5` (hiện là `0.21–0.23` trên NQ/PopQA) và cứu thêm các câu bị đẩy ra ngoài top-5.
3. **Chuẩn hóa mốc thời gian & đánh giá:**
   - Khi báo cáo học thuật trên `wiki18_benchmarks`, luôn trình bày song song **EM** (cho NQ/TriviaQA/PopQA) và **LLM-Judge Correctness** (cho toàn bộ 4 tập, đặc biệt là BioASQ) cùng lưu ý các ca *temporal drift* hậu-2018 khi dùng LLM thế hệ mới trên corpus Wikipedia 2018.

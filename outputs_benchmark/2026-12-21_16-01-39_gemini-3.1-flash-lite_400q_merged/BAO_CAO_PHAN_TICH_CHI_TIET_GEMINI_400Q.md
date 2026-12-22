# TÀI LIỆU PHÂN TÍCH HOÀN CHỈNH — GEMINI (`gemini-3.1-flash-lite`) TRÊN BỘ 4 DATASET MỚI NHẤT (`NQ + TriviaQA + BioASQ-Short + PopQA`, 400 CÂU)

> **Tóm tắt phạm vi:** Tài liệu phân tích tổng thể và chuyên sâu cho nhánh **Gemini (`gemini-3.1-flash-lite`)** trên bộ benchmark 4 dataset chuẩn hóa mới nhất của dự án `iSE_RAG_T3` (**NQ**, **TriviaQA**, **BioASQ-Short** thay thế `BioASQ` đoạn dài cũ, và **PopQA** — tổng **400 câu hỏi**), qua đầy đủ **4 chế độ Generation** (`No RAG`, `Standard RAG`, `Answer Refinement`, `ASTUTE RAG`, `t = 1`), dùng chung **100% ngữ cảnh truy xuất `Dense` (top-5, title-aware)** và chấm điểm bằng **LLM Judge `gemini-3.8-flash`** (`1,600 / 1,600` lượt chấm hợp lệ, `0` lỗi).
>
> **Ngày tổng hợp & nghiệm thu:** 21/12/2026  
> **Thư mục lưu trữ chuẩn:** `d:\Project\iSE_RAG_T3\outputs_benchmark\2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged\`

---

## 1. Nguồn gốc ghép dữ liệu, Cấu hình & Kiểm chứng tính toàn vẹn

Bộ kết quả 400 câu này được ghép **nguyên vẹn (không chỉnh sửa điểm hay câu trả lời)** từ 2 lượt chạy Vertex AI Batch đã được nghiệm thu trước đó, đồng thời nối thêm siêu dữ liệu cấp lời gọi (`finishReason`, `usageMetadata`) từ các file batch output gốc và gắn nhãn `question_type` (`factoid` / `yesno`) cho `BioASQ-Short`:

| Thành phần ghép | Phạm vi dataset | Số câu | File nguồn gốc (SHA-256 rút gọn) | Vertex AI Batch Jobs (`locations/global`) | Trạng thái |
| :--- | :--- | :---: | :--- | :--- | :---: |
| **Phần 1 — Lượt 19/12/2026** | `nq`, `triviaqa`, `popqa` | **300** | `output 19 12 2026/gemini/fullresult.json` (`3e0a410c178ef74f`) | Gen W1: `5184363213780680704` · Gen W2: `6166710882500870144` · Judge W3: `397247916118376448` (`1,200` reqs cho 300q trong job gộp `3,200`) | ✅ `100%` OK (`0` lỗi) |
| **Phần 2 — Lượt 20/12/2026** | `bioasq_short` (`Dense ★`) | **100** | `output 20 12 2026/runs/gemini_bioasq_short_dense_100q/fullresult.json` (`e40de504151a6d2d`) | Gen W1: `9192971502419443712` (`400`) · Gen W2: `5024890047288049664` (`200`) · Judge W3: `269088840784805888` (`400`) | ✅ `100%` OK (`0` lỗi) |
| **Stage 1 Retrieval dùng chung** | 4 datasets (`nq, triviaqa, bioasq_short, popqa`) | **400** | `output 20 12 2026/shared_retrieval_400q/shared_retrieval_summary.json` | Embedding `gemini-embedding-001`, `top_k = 5`, title-aware (`Title: <title>\n<body>`), chốt **`DENSE`** | ✅ Parity **`400/400`** |

### Kiểm chứng tính toàn vẹn & Minh bạch khác biệt nhỏ giữa 2 đợt ghép
1. **Parity tuyệt đối với `qwen3:14b` (400q):** Khớp **`400 / 400`** cặp `(dataset, question_id)` và **`400 / 400`** danh sách `top-5 chunk_id` với lượt chạy `outputs_benchmark/2026-12-20_23-14-44_qwen3-14b_400q_temp0/` → so sánh Gemini vs Qwen3-14B hoàn toàn công bằng (*apples-to-apples*).
2. **Độ đầy đủ lời gọi & chấm điểm:**
   - Generation: **`2,400 / 2,400`** lời gọi Vertex AI Batch (`400q × 6 steps`: `no_rag`, `standard_rag`, `ar_init`, `ar_refine`, `astute_gen`, `astute_ans`) đều kết thúc `finishReason = STOP` (`0` cắt cụt `MAX_TOKENS`, `0` đáp án rỗng).
   - LLM Judge (`gemini-3.8-flash`): **`1,600 / 1,600`** lượt chấm (`400q × 4 modes`) hợp lệ `100%`, `0` giá trị null ở `Correctness` và `Faithfulness` (riêng `No RAG` để `Faithfulness = N/A` theo thiết kế).
   - Khớp toán học 100%: Mọi chỉ số per-dataset tính lại từ `fullresult.json` ghép khớp chính xác tới 9 chữ số thập phân so với file gốc 19/12 và 20/12.
3. **Minh bạch khác biệt nhỏ về prompt/config giữa Phần 1 (19/12) và Phần 2 (20/12):**
   - **Lượt 19/12 (`nq`, `triviaqa`, `popqa`):** `NAIVE_RAG_PROMPT` dùng bản gốc *"Use the following context... If the context does not contain the answer, say you do not know"*; `ASTUTE_P_ANS` dùng bản Appendix A chuẩn (`maxOutputTokens = 1024`, `temperature = 0.0`).
   - **Lượt 20/12 (`bioasq_short`):** `NAIVE_RAG_PROMPT` được siết câu chữ *"Use ONLY the following context... Do not use outside knowledge. If the context does not contain enough information..., explicitly state 'I don't know'"*; `ASTUTE_P_ANS` bổ sung câu ràng buộc tường minh viết đủ `Step 1 → Step 2 → Step 3 → <ANSWER>` + cho phép IDK khi cả 2 nguồn đều thiếu, đồng thời nâng `maxOutputTokens = 2048` (`temperature = 0.0`) để chống cắt cụt.
   - **Tác động thực tế:** Không gây đứt gãy hành vi trên Gemini, vì ngay ở lượt 19/12 Gemini đã tuân thủ **100% (`300/300`)** đủ 3 bước Step 1–2–3, `0` cắt cụt, và grounding Standard RAG cực chặt (`Faith = 0.969–0.987`). Toàn bộ nguyên văn prompt & SHA-256 của cả 2 đợt được lưu riêng trong `01_run_config_and_prompts.json`.

---

## 2. Tóm tắt điều hành (Executive Summary)

1. **Chuyển từ `BioASQ` đoạn dài sang `BioASQ-Short` đã giải quyết triệt để độ méo Exact Match và nâng chất lượng đo lường:**
   - EM tổng thể 400 câu của Gemini bật tăng **`+0.153` đến `+0.195`** trên cả 4 chế độ (`ASTUTE RAG`: `0.603 → 0.788`, `Answer Refinement`: `0.543 → 0.738`, `No RAG`: `0.515 → 0.668`, `Standard RAG`: `0.430 → 0.618`).
   - Số lỗi lệch định dạng `ERR_05_Format_Mismatch` (`EM = 0` nhưng `Corr ≥ 0.8`) giảm mạnh hơn 3 lần: từ **`98` câu** (61.6% tổng lỗi EM ở bộ cũ) xuống còn **`31` câu** (`36.5%` lỗi EM).
2. **ASTUTE RAG tiếp tục giữ vững vị trí #1 toàn cục trên Gemini (`gemini-3.1-flash-lite`):**
   - Đạt **EM = `0.788` (`315/400`)**, **Correctness = `0.849`**, và **Correctness ≥ 0.8 = `82.8%` (`331/400`)** — vượt **Standard RAG** tới **`+0.170` EM / `+0.158` Correctness (`+14.3%` tỷ lệ đạt ngưỡng)**, vượt **No RAG** `+0.120` EM / `+0.088` Correctness, và vượt **Answer Refinement** `+0.050` EM / `+0.020` Correctness.
   - Xét cán cân chuyển đổi so với Standard RAG (`Corr ≥ 0.8`), ASTUTE RAG giữ đúng `258` câu, **sửa đúng `+73` câu** và chỉ làm hỏng `-16` câu (**lãi ròng `+57` câu**, tỷ lệ sửa/hỏng **`4.56 : 1`**). Khả năng kháng nhiễu/kháng từ chối ở nhóm `Only_NoRAG_Correct` đạt **`97.0%` (`65/67`)**.
3. **Phân hóa rõ rệt giữa các tập dữ liệu — Phát hiện đặc thù của `BioASQ-Short`:**
   - Trên 3 bộ tri thức mở có độ nhiễu retrieval cao hơn (`NQ`, `TriviaQA`, `PopQA`), **ASTUTE RAG đứng #1 tuyệt đối** cả EM lẫn Correctness (đặc biệt lãi ròng `+24` câu trên NQ, `+18` câu trên TriviaQA, `+16` câu trên PopQA).
   - Trên **`BioASQ-Short`**, do Retrieval `Dense` đạt **Hit@5 = `1.00`, Precision@5 = `0.882`** (ngữ cảnh PubMed cực sạch), ở nhóm **`Factoid` (60q)** **`Standard RAG` đạt đỉnh (`0.978` Corr, `98.3%` đạt ngưỡng, `1.000` Faith)**; còn ở nhóm **`Yes/No` (40q)** **`Answer Refinement` đạt đỉnh (`0.908` Corr, `87.5%`)**, kéo `Answer Refinement` lên #1 toàn bộ `BioASQ-Short` (`0.943` Corr), trên `ASTUTE RAG` (`0.906` Corr) và `Standard RAG` (`0.886` Corr).
   - Nguyên nhân gốc của `10/13` lỗi ngữ nghĩa ASTUTE trên `BioASQ-Short` là **`ERR_03`** (gồm `3` ca Factoid thực tế đạt `EM = 1.0` nhưng viết quá dài kèm tri thức ngoài khiến Judge trừ xuống `0.70`, và `6` ca Yes/No thiên về thận trọng lâm sàng / cập nhật kiến thức mới như vaccine DNA *ZyCoV-D*).
4. **Đối chiếu trực diện với `qwen3:14b` trên cùng 400 câu & cùng 5 chunks Dense:**
   - Ở `Standard RAG`, 2 mô hình rất sát nhau (`0.691` vs `0.676` Corr, chênh `+0.014`) vì đều tuân thủ grounding tốt.
   - Ở `ASTUTE RAG`, **Gemini bỏ xa `qwen3:14b` tới `+0.155` EM và `+0.123` Correctness (`82.8%` vs `70.5%` Corr ≥ 0.8)** nhờ trí nhớ tham số mạnh hơn nhiều (`No RAG`: `0.761` vs `0.524`) và năng lực giữ tri thức nội tại vượt trội (`Only_NoRAG_Correct`: `97.0%` vs `68.3%`). Đối đầu từng câu ở ASTUTE (`Corr ≥ 0.8`): Gemini thắng `62` câu riêng, Qwen3-14B chỉ thắng `13` câu riêng (tỷ lệ **`4.77 : 1`**).

---

## 3. Kết quả Stage 1: Retrieval dùng chung (400 câu, Title-Aware, Top-K = 5)

Toàn bộ 400 câu (`326` câu có nhãn `TargetDocIds`: NQ 70, TriviaQA 91, BioASQ-Short 100, PopQA 65) dùng chung kết quả đánh chỉ mục `Title: <title>\n<body>` từ `output 20 12 2026/shared_retrieval_400q/`:

| Dataset | Labeled Qs | Retriever | All Hit@5 | All P@5 | All R@5 | Labeled Hit@5 | Labeled P@5 | Labeled R@5 |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** (100q) | 70 | BM25 | `0.430` | `0.148` | `0.286` | `0.614` | `0.211` | `0.409` |
|  |  | **Dense ★** | **`0.640`** | **`0.228`** | **`0.533`** | **`0.914`** | **`0.326`** | **`0.761`** |
|  |  | Hybrid | `0.530` | `0.196` | `0.407` | `0.757` | `0.280` | `0.582` |
| **TriviaQA** (100q) | 91 | BM25 | `0.760` | `0.390` | `0.382` | `0.835` | `0.429` | `0.420` |
|  |  | **Dense ★** | **`0.900`** | **`0.506`** | **`0.583`** | **`0.989`** | **`0.556`** | **`0.641`** |
|  |  | Hybrid | `0.880` | `0.486` | `0.542` | `0.967` | `0.534` | `0.595` |
| **BioASQ-Short** (100q) | 100 | BM25 | `1.000` | `0.822` | **`0.625`** | `1.000` | `0.822` | **`0.625`** |
|  |  | **Dense ★** | **`1.000`** | **`0.882`** | `0.550` | **`1.000`** | **`0.882`** | `0.550` |
|  |  | Hybrid | `1.000` | `0.874` | `0.605` | `1.000` | `0.874` | `0.605` |
| **PopQA** (100q) | 65 | BM25 | `0.420` | `0.154` | `0.319` | `0.646` | `0.237` | `0.490` |
|  |  | **Dense ★** | **`0.580`** | **`0.208`** | **`0.515`** | **`0.892`** | **`0.320`** | **`0.792`** |
|  |  | Hybrid | `0.520` | `0.186` | `0.429` | `0.800` | `0.286` | `0.659` |
| **OVERALL (400q)** | **326** | BM25 | `0.653` | `0.379` | `0.403` | `0.774` | `0.425` | `0.486` |
|  |  | **Dense ★ (CHỌN)** | **`0.780`** | **`0.456`** | **`0.545`** | **`0.949`** | **`0.521`** | **`0.686`** |
|  |  | Hybrid | `0.733` | `0.436` | `0.496` | `0.881` | `0.494` | `0.610` |

> **Nhận xét Retrieval:**
> - Thay `BioASQ` cũ (`Dense Hit@5 = 0.94`, `P@5 = 0.70`) bằng `BioASQ-Short` (`100%` tiêu đề bài báo PubMed mang nghĩa, `Dense Hit@5 = 1.00`, `P@5 = 0.882`) đã nâng Retrieval Overall của `Dense` từ `All Hit@5 = 0.765 / P@5 = 0.410 / Labeled Hit@5 = 0.934` lên **`0.780 / 0.456 / 0.949`**.
> - Số câu có `has_gold_chunk = True` (ít nhất 1 trong top-5 chunk chứa literal đáp án/alias sau chuẩn hóa) tăng mạnh từ `246/400` (`61.5%`) lên **`303/400` (`75.8%`)** (`97` câu `has_gold_chunk = False`, gồm `74` câu không có `TargetDocIds` trong corpus Wikipedia 2018 + các ca `yesno` BioASQ-Short không xuất hiện từ khóa literal `"yes"/"no"` + một số ca miss retrieval).

---

## 4. Kết quả Stage 2 & 3: Đánh giá Generation của Gemini (4 Chế độ × 4 Dataset)

### 4.1 Bảng tổng hợp Overall (400 câu) & So sánh với bộ cũ 19/12

| Chế độ Generation | EM (Mới 400q) | EM (Cũ 19/12) | Δ EM | Corr (Mới 400q) | Corr (Cũ 19/12) | Δ Corr | Corr ≥ 0.8 (Mới) | Faithfulness (Mới) | IDK % |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.668` | `0.515` | `+0.153` | `0.761` | `0.754` | `+0.007` | `74.5%` (`298`) | `N/A` | `0.0%` |
| **Standard RAG** | `0.618` | `0.430` | `+0.188` | `0.691` | `0.663` | `+0.027` | `68.5%` (`274`) | **`0.982`** | `21.8%` |
| **Answer Refinement** | `0.738` | `0.543` | `+0.195` | `0.829` | `0.809` | `+0.020` | `81.0%` (`324`) | `0.777` | `0.0%` |
| **ASTUTE RAG** | **`0.788`** | `0.603` | `+0.185` | **`0.849`** | `0.838` | `+0.011` | **`82.8%` (`331`)** | `0.736` | `0.0%` |

### 4.2 Độ tăng trưởng của `ASTUTE RAG` so với từng Baseline (400 câu mới)

| So sánh | Δ Exact Match | Δ Correctness (Avg) | Δ Corr ≥ 0.8 (điểm % / số câu) |
| :--- | :---: | :---: | :---: |
| **ASTUTE RAG vs No RAG** | **`+0.120`** | **`+0.088`** | **`+8.3%`** (`+33` câu) |
| **ASTUTE RAG vs Standard RAG** | **`+0.170`** | **`+0.158`** | **`+14.3%`** (`+57` câu) |
| **ASTUTE RAG vs Answer Refinement** | **`+0.050`** | **`+0.020`** | **`+1.8%`** (`+7` câu) |

### 4.3 Chi tiết theo từng Dataset (100 câu/bộ)

| Dataset | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % | TB số từ đáp án |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** (100q) | No RAG | `0.610` | `0.742` | `71.0%` | `N/A` | `0.0%` | `5.8` |
|  | Standard RAG | `0.450` | `0.577` | `56.0%` | **`0.969`** | `27.0%` | `6.1` |
|  | Answer Refinement | `0.650` | `0.805` | `77.0%` | `0.646` | `0.0%` | `19.4` |
|  | **ASTUTE RAG** | **`0.730`** | **`0.827`** | **`80.0%`** | `0.582` | `0.0%` | `41.7` |
| **TriviaQA** (100q) | No RAG | `0.910` | `0.934` | `93.0%` | `N/A` | `0.0%` | `2.4` |
|  | Standard RAG | `0.710` | `0.746` | `75.0%` | **`0.975`** | `19.0%` | `3.1` |
|  | Answer Refinement | `0.890` | `0.930` | `93.0%` | `0.880` | `0.0%` | `6.1` |
|  | **ASTUTE RAG** | **`0.930`** | **`0.939`** | **`93.0%`** | `0.834` | `0.0%` | `18.0` |
| **BioASQ-Short** (100q) | No RAG | `0.610` | `0.777` | `75.0%` | `N/A` | `0.0%` | `8.4` |
|  | Standard RAG | `0.760` | `0.886` | `88.0%` | **`0.999`** | `8.0%` | `10.4` |
|  | **Answer Refinement** | **`0.780`** | **`0.943`** | **`92.0%`** | `0.949` | `0.0%` | `37.4` |
|  | ASTUTE RAG | `0.750` | `0.906` | `87.0%` | `0.838` | `0.0%` | `38.7` |
| **PopQA** (100q) | No RAG | `0.540` | `0.592` | `59.0%` | `N/A` | `0.0%` | `2.8` |
|  | Standard RAG | `0.550` | `0.554` | `55.0%` | **`0.987`** | `33.0%` | `4.0` |
|  | Answer Refinement | `0.630` | `0.638` | `62.0%` | `0.634` | `0.0%` | `14.0` |
|  | **ASTUTE RAG** | **`0.740`** | **`0.723`** | **`71.0%`** | `0.693` | `0.0%` | `33.5` |

### 4.4 Phân rã chuyên sâu `BioASQ-Short` (`Factoid 60q` vs `Yes/No 40q` vs `BioASQ cũ 100q`)

| Phạm vi | N | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **`BioASQ-Short` — Factoid** | 60 | No RAG | `0.517` | `0.772` | `73.3%` | `N/A` | `0.0%` |
|  |  | **Standard RAG** | **`0.833`** | **`0.978`** | **`98.3%`** | **`1.000`** | `1.7%` |
|  |  | Answer Refinement | `0.800` | `0.967` | `95.0%` | `0.969` | `0.0%` |
|  |  | ASTUTE RAG | `0.767` | `0.955` | `91.7%` | `0.868` | `0.0%` |
| **`BioASQ-Short` — Yes/No** | 40 | No RAG | `0.750` | `0.785` | `77.5%` | `N/A` | `0.0%` |
|  |  | Standard RAG | `0.650` | `0.748` | `72.5%` | **`0.996`** | `17.5%` |
|  |  | **Answer Refinement** | **`0.750`** | **`0.908`** | **`87.5%`** | `0.919` | `0.0%` |
|  |  | ASTUTE RAG | `0.725` | `0.833` | `80.0%` | `0.791` | `0.0%` |
| *Tham chiếu `BioASQ` cũ (19/12)* | *100* | *No / Std / AR / ASTUTE* | *`0.00 / 0.01 / 0.00 / 0.01`* | *`0.750 / 0.776 / 0.865 / 0.863`* | *`69 / 73 / 83 / 83%`* | *`N/A / 0.994 / 0.798 / 0.684`* | *`0 / 14 / 0 / 0%`* |

> **Giải thích kết quả `BioASQ-Short`:**
> - Ở **Factoid (60q)**, vì `Dense` truy xuất đạt `Hit@5 = 1.00` và `Precision@5 = 0.882` (và `60/60` câu giữ nguyên đáp án literal trong chunk), bài toán hầu như **không có nhiễu retrieval** → `Standard RAG` trích xuất trực tiếp đạt gần trần (`59/60 = 98.3%` Corr ≥ 0.8, `Faith = 1.000`). Trong điều kiện gần như lý tưởng này, việc sinh thêm đoạn nội tại dài (`1,476` ký tự TB ở `BioASQ-Short`) của ASTUTE đôi khi chèn thêm bối cảnh y khoa ngoài bài báo làm Judge hạ điểm `Corr` xuống `0.70` dù đã nêu đúng thực thể (`EM = 1.0`).
> - Ở **Yes/No (40q)**, abstract PubMed thường trình bày kết quả nghiên cứu thận trọng/gián tiếp khiến `Standard RAG` buộc phải nói IDK (`17.5%`) hoặc trả lời dè dặt (`72.5%` Corr ≥ 0.8). Khi kết hợp kiến thức y khoa nền, **`Answer Refinement` vọt lên `90.8%` Corr (`87.5%` đạt ngưỡng)** và **`ASTUTE RAG` đạt `83.3%` Corr (`80.0%`)** — tái khẳng định giá trị của hợp nhất tri thức khi nguồn ngoài không nêu kết luận tường minh.

---

## 5. So sánh trực diện `Gemini (gemini-3.1-flash-lite)` vs `Qwen3-14B (qwen3:14b)` trên cùng 400 câu

Cả 2 mô hình sử dụng **cùng 400 câu hỏi**, **cùng 400/400 danh sách top-5 chunks `Dense`**, và **cùng LLM Judge `gemini-3.8-flash`**.

### 5.1 Bảng so sánh Overall & từng Dataset

| Phạm vi | Chế độ | Gemini EM | Qwen3-14B EM | Δ EM (G−Q) | Gemini Corr | Qwen3-14B Corr | Δ Corr (G−Q) | Gemini Corr≥0.8 | Qwen3-14B Corr≥0.8 | Gemini Faith | Qwen3-14B Faith |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **OVERALL (400q)** | No RAG | `0.668` | `0.445` | **`+0.223`** | `0.761` | `0.524` | **`+0.238`** | `74.5%` | `50.8%` | `N/A` | `N/A` |
|  | Standard RAG | `0.618` | `0.600` | `+0.018` | `0.691` | `0.676` | `+0.014` | `68.5%` | `65.8%` | **`0.982`** | `0.953` |
|  | **ASTUTE RAG** | **`0.788`** | `0.633` | **`+0.155`** | **`0.849`** | `0.726` | **`+0.123`** | **`82.8%`** | `70.5%` | `0.736` | **`0.791`** |
| **NQ (100q)** | No RAG | `0.610` | `0.340` | `+0.270` | `0.742` | `0.494` | `+0.248` | `71.0%` | `46.0%` | `N/A` | `N/A` |
|  | Standard RAG | `0.450` | `0.440` | `+0.010` | `0.577` | `0.571` | `+0.006` | `56.0%` | `55.0%` | `0.969` | `0.894` |
|  | ASTUTE RAG | **`0.730`** | `0.540` | **`+0.190`** | **`0.827`** | `0.629` | **`+0.198`** | **`80.0%`** | `60.0%` | `0.582` | `0.682` |
| **TriviaQA (100q)** | No RAG | `0.910` | `0.660` | `+0.250` | `0.934` | `0.683` | `+0.251` | `93.0%` | `67.0%` | `N/A` | `N/A` |
|  | Standard RAG | `0.710` | `0.740` | `-0.030` | `0.746` | `0.785` | `-0.039` | `75.0%` | `77.0%` | `0.975` | `0.968` |
|  | ASTUTE RAG | **`0.930`** | `0.830` | **`+0.100`** | **`0.939`** | `0.824` | **`+0.115`** | **`93.0%`** | `80.0%` | `0.834` | `0.804` |
| **BioASQ-Short (100q)** | No RAG | `0.610` | `0.490` | `+0.120` | `0.777` | `0.594` | `+0.183` | `75.0%` | `59.0%` | `N/A` | `N/A` |
|  | Standard RAG | `0.760` | `0.740` | `+0.020` | `0.886` | `0.858` | `+0.028` | `88.0%` | `83.0%` | `0.999` | `0.990` |
|  | ASTUTE RAG | **`0.750`** | `0.600` | **`+0.150`** | **`0.906`** | `0.889` | `+0.018` | `87.0%` | `87.0%` | `0.838` | `0.872` |
| **PopQA (100q)** | No RAG | `0.540` | `0.290` | `+0.250` | `0.592` | `0.323` | `+0.269` | `59.0%` | `31.0%` | `N/A` | `N/A` |
|  | Standard RAG | `0.550` | `0.480` | `+0.070` | `0.554` | `0.492` | `+0.062` | `55.0%` | `48.0%` | `0.987` | `0.960` |
|  | ASTUTE RAG | **`0.740`** | `0.560` | **`+0.180`** | **`0.723`** | `0.562` | **`+0.161`** | **`71.0%`** | `55.0%` | `0.693` | `0.808` |

### 5.2 Đối đầu từng câu (`ASTUTE RAG`, `Correctness ≥ 0.8`) & Quy luật quy mô mô hình

| Dataset | Cùng đúng (`Both OK`) | Chỉ Gemini đúng (`G-only`) | Chỉ Qwen3-14B đúng (`Q-only`) | Cùng sai (`Both Err`) | Tỷ lệ thắng riêng (`G : Q`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **NQ** | `59` | **`21`** | `1` | `19` | `21 : 1` |
| **TriviaQA** | `77` | **`16`** | `3` | `4` | `5.3 : 1` |
| **BioASQ-Short** | `78` | `9` | `9` | `4` | `1.0 : 1` |
| **PopQA** | `55` | **`16`** | `0` | `29` | `16 : 0` |
| **OVERALL (400q)** | **`269` (`67.3%`)** | **`62` (`15.5%`)** | **`13` (`3.3%`)** | **`56` (`14.0%`)** | **`4.77 : 1`** |

> **Ba hàm ý khoa học quan trọng từ phép so sánh Gemini vs Qwen3-14B:**
> 1. **Khi cả 2 mô hình tuân thủ `Step 1→2→3` đạt `100%` (`400/400`), ASTUTE RAG đều thắng Standard RAG trên cả hai mô hình** (`+0.158` Corr / lãi ròng `+57` câu trên Gemini; `+0.050` Corr / lãi ròng `+19` câu trên `qwen3:14b`). Điều này giải tỏa hoàn toàn nghi ngờ trước đây từ lượt `qwen3:8b` (19/12, vốn bị méo do 82.8% câu bỏ qua bước lập luận).
> 2. **Biên độ lợi ích của ASTUTE RAG tỷ lệ thuận với độ mạnh của tri thức nội tại (`No RAG`):** Trên `Standard RAG`, khoảng cách giữa Gemini và Qwen3-14B chỉ là `+0.014` Corr; nhưng khi bật `ASTUTE RAG`, khoảng cách phình to gần **9 lần** thành **`+0.123` Corr** (`+0.198` trên NQ, `+0.161` trên PopQA) vì Gemini tận dụng tốt trí nhớ nội tại (`No RAG 0.761`) để bù đắp các ca retrieval miss và abstention.
> 3. **Lý do 13 ca Qwen3-14B thắng Gemini ở ASTUTE:** `9/13` câu nằm ở `BioASQ-Short` nơi `qwen3:14b` trả lời cô đọng hơn (`15.4` từ TB vs `38.7` từ của Gemini, ít pha thêm ngoại suy nên không bị Judge hạ xuống `0.70`), và `3/4` câu còn lại (`nq_val_383`, `sfq_15448`, `sfq_20621`) là do **Temporal Drift** khi Gemini cập nhật sự kiện hậu-2018 (xem mục 10).

---

## 6. Giải mã cơ chế & Chẩn đoán hành vi (Gold Chunk, Abstention, Độ dài & Token)

### 6.1 Độ chính xác phân tầng theo `has_gold_chunk` (`True`: 303q vs `False`: 97q)

| Nhóm câu hỏi | Chế độ | EM | Correctness | Corr ≥ 0.8 | Faithfulness | IDK % |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **CÓ Gold Chunk** (`303` câu — `75.8%`) | No RAG | `0.739` | `0.827` | `81.5%` | `N/A` | `0.0%` |
|  | Standard RAG | `0.746` | `0.795` | `79.2%` | **`0.979`** | `13.9%` |
|  | Answer Refinement | `0.828` | `0.896` | `87.5%` | `0.844` | `0.0%` |
|  | **ASTUTE RAG** | **`0.881`** | **`0.923`** | **`90.4%`** | `0.797` | `0.0%` |
| **KHÔNG Gold Chunk** (`97` câu — `24.3%`) | No RAG | `0.443` | `0.555` | `52.6%` | `N/A` | `0.0%` |
|  | Standard RAG | `0.216` | `0.363` | `35.1%` | **`0.992`** | **`46.4%`** |
|  | **Answer Refinement** | `0.454` | **`0.621`** | **`60.8%`** | `0.569` | `0.0%` |
|  | **ASTUTE RAG** | **`0.495`** | `0.615` | `58.8%` | `0.548` | `0.0%` |

> **Ý nghĩa cơ chế:**
> - **Khi CÓ Gold Chunk (`303` câu):** `ASTUTE RAG` đạt đỉnh tuyệt đối (**`0.881` EM / `0.923` Corr / `90.4%` đạt ngưỡng**), vượt `Standard RAG` (`+0.135` EM / `+0.128` Corr) vì xử lý mượt các ca chunk chỉ nhắc gián tiếp khiến Standard RAG thận trọng trả IDK (`13.9%`).
> - **Khi KHÔNG CÓ Gold Chunk (`97` câu):** `Standard RAG` trung thực gần tuyệt đối (`Faith = 0.992`), từ chối gần một nửa (`46.4%`) nên tụt mạnh còn `0.363` Corr (`35.1%`). Ngược lại, **`ASTUTE RAG` (`0.615` Corr / `0.495` EM)** và **`Answer Refinement` (`0.621` Corr / `60.8%`)** khôi phục thêm **`+0.252` đến `+0.258` Correctness** so với Standard RAG — đây là **đánh đổi có chủ đích và có lợi** giải thích tại sao `Faithfulness` (đo theo retrieval source) của ASTUTE giảm từ `0.982 → 0.736`.

### 6.2 Hành vi `P_GEN`, Độ dài đáp án & Chi phí Token (Vertex AI Batch)

| Chế độ | Tổng calls (400q) | TB Prompt Tokens | TB Comp Tokens | TB Total Tokens | Tổng Tokens (400q) | TB số từ trong `<ANSWER>` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `400` | `43.7` | `18.0` | `61.7` | `24,662` | `4.85` |
| **Standard RAG** | `400` | `805.0` | `14.3` | `819.3` | `327,732` | `5.93` |
| **Answer Refinement** (`ar_init` + `ar_refine`) | `800` | `1,012.4` | `134.1` | `1,146.5` | `458,585` | `19.21` |
| **ASTUTE RAG** (`astute_gen` + `astute_ans`) | `800` | `1,252.0` | `569.3` | `1,821.2` | `728,495` | `32.98` |
| **TỔNG CỘNG** | **`2,400`** | — | — | — | **`1,539,474`** | — |

- **Đánh đổi chi phí — hiệu năng:** `ASTUTE RAG` tiêu thụ gấp **`2.22×`** tổng token của `Standard RAG` (`1.59×` so với `Answer Refinement`), chủ yếu do `completion_tokens` tăng lên `569.3` (viết tài liệu nội tại `P_GEN` + 3 bước hợp nhất `P_ANS`). Đổi lại, nó mang lại **`+0.158` Correctness (`+57` câu đúng ròng)** so với Standard RAG.
- **Lưu ý về độ dài đáp án bên trong `<ANSWER>`:** Trong khi `No RAG` (`4.85` từ) và `Standard RAG` (`5.93` từ) trả lời rất cô đọng, `ASTUTE RAG` viết trung bình **`32.98` từ** (NQ `41.7`, BioASQ-Short `38.7`, PopQA `33.5`, TriviaQA `18.0`). Ở `BioASQ-Short`, chính thói quen viết đoạn giải thích dài trong `<ANSWER>` gây ra 3 ca `EM = 1.0` nhưng `Corr = 0.70` (bị Judge trừ điểm vì thêm ngoại suy ngoài bài báo).

---

## 7. Kiểm toán Tuân thủ Prompt & Quy trình ASTUTE RAG (400 câu)

### 7.1 Tuân thủ `Standard RAG` (Grounding & Abstention theo từng Dataset)

| Dataset | `IDK / Từ chối` | `Trung thực (Faith ≥ 0.8)` | `Một phần (0.5–0.8)` | `Rò rỉ bộ nhớ đúng (Faith < 0.5, Corr ≥ 0.8)` | `Ảo giác sai (Faith < 0.5, Corr < 0.8)` | Tỷ lệ tuân thủ chặt (`IDK + Faith≥0.8`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** | `27` | `69` | `2` | `2` | `0` | `96.0%` |
| **TriviaQA** | `19` | `77` | `3` | `1` | `0` | `96.0%` |
| **BioASQ-Short** | `8` | `92` | `0` | `0` | `0` | **`100.0%`** |
| **PopQA** | `33` | `66` | `0` | `0` | `1` | `99.0%` |
| **TỔNG (400q)** | **`87` (`21.8%`)** | **`304` (`76.0%`)** | **`5` (`1.3%`)** | **`3` (`0.8%`)** | **`1` (`0.3%`)** | **`391/400` (`97.8%`)** |

- Vi phạm grounding nghiêm trọng (`Faith < 0.5`) chỉ xảy ra ở **`4 / 400` (`1.0%`)** câu toàn tập (`0/100` trên `BioASQ-Short` sau khi siết prompt 20/12!).

### 7.2 Tuân thủ `ASTUTE RAG` (`P_GEN` & `P_ANS` Step 1 → Step 2 → Step 3 → `<ANSWER>`)

| Tiêu chí kiểm toán (`400` câu) | Kết quả | Tỷ lệ | Ghi chú |
| :--- | :---: | :---: | :--- |
| **`P_GEN` lọc IDK trực tiếp (`"I don't know"`)** | `16 / 400` | `4.0%` | NQ 1 · TriviaQA 1 · BioASQ-Short 1 · PopQA 13 |
| **`P_GEN` lọt meta-refusal (bộ lọc cũ 19/12)** | `2 / 400` | `0.5%` | Chỉ ở 2 câu PopQA 19/12 (`popqa_1503852`, `popqa_2149779`: *"Please provide the document..."*); **`0/100`** trên BioASQ-Short 20/12 sau bản vá `_is_unknown_internal_passage` |
| **`P_GEN` Calibration (`Corr ≥ 0.8` của `No RAG`)** | `296` sinh & đúng · `14` IDK & sai | `77.5%` khớp | `88` câu sinh bài khi `No RAG` sai (rủi ro xung đột), chỉ `2` câu IDK khi `No RAG` đúng |
| **Độ dài TB `P_GEN` non-IDK** | `789.5` ký tự | — | NQ `838.0` · TriviaQA `381.5` · BioASQ-Short `1,476.0` · PopQA `417.3` |
| **`P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3 → <ANSWER>`** | **`400 / 400`** | **`100.0%`** | `0` câu bỏ qua bước, `0` câu đảo thứ tự |
| **`P_ANS` có đánh giá độ tin cậy (`Confidence`)** | **`400 / 400`** | **`100.0%`** | Đầy đủ ở cả 4 dataset |
| **`P_ANS` ghi nhãn nguồn (`memory`/`external`) / số doc gốc** | `398` / `385` | `99.5%` / `96.3%` | 2 câu BioASQ-Short ghi `Document Group A (Documents 1, 2, 3)` mà không lặp chữ `external` |
| **Có thẻ `<ANSWER>...</ANSWER>` hợp lệ (No / Std / AR / ASTUTE)** | `399 / 400 / 400 / 400` | `99.94%` | Duy nhất `popqa_285184` (`No RAG`) thiếu thẻ do câu hỏi đề bài chứa placeholder `"X"` |
| **Lặp nhiều thẻ `<ANSWER>` / Cắt cụt (`MAX_TOKENS`)** | **`0 / 0`** | **`0.0%`** | Hoàn hảo trên toàn bộ `2,400` lời gọi Vertex AI Batch |

---

## 8. Ma trận Xung đột Tri thức (Knowledge Conflict Matrix)

### 8.1 Tiêu chí chính — Semantic `Correctness ≥ 0.8` (`analysis/by_correctness_0.8/conflict_analysis.xlsx`)

| Nhóm xung đột (No RAG vs Standard RAG) | Số câu | Tỷ trọng | ASTUTE Đúng | ASTUTE Acc | AR Đúng | AR Acc | Chênh lệch (`ASTUTE − AR`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. `Both_Correct`** (Cùng đúng) | `231` | `57.8%` | `225` | `97.4%` | **`227`** | **`98.3%`** | `-0.9%` |
| **2. `Only_RAG_Correct`** (Chỉ RAG đúng) | `43` | `10.8%` | **`33`** | **`76.7%`** | `30` | `69.8%` | **`+7.0%`** |
| **3. `Only_NoRAG_Correct`** (Chỉ No RAG đúng) | `67` | `16.8%` | **`65`** | **`97.0%`** | `59` | `88.1%` | **`+9.0%`** |
| **4. `Both_Incorrect`** (Cùng sai — Synergy) | `59` | `14.8%` | `8` | `13.6%` | `8` | `13.6%` | `0.0%` |
| **TỔNG (`Correctness ≥ 0.8`)** | **`400`** | **`100.0%`** | **`331`** | **`82.8%`** | **`324`** | **`81.0%`** | **`+1.8%`** |

#### Cán cân chuyển đổi trạng thái của ASTUTE RAG so với Standard RAG theo từng Dataset (`Correctness ≥ 0.8`)

| Dataset | `Both_Correct` (AS ok) | `Only_RAG` (AS ok) | `Only_NoRAG` (AS ok) | `Both_Inc` (Synergy) | Giữ đúng | Sửa đúng (`+`) | Làm hỏng (`−`) | Vẫn sai | **Lãi ròng** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** | `48` (`47`) | `8` (`6`) | `23` (**`23`**) | `21` (`4`) | `53` | **`+27`** | `-3` | `17` | **`+24`** |
| **TriviaQA** | `72` (`71`) | `3` (`2`) | `21` (`20`) | `4` (`0`) | `73` | **`+20`** | `-2` | `5` | **`+18`** |
| **BioASQ-Short** | `67` (`64`) | `21` (`14`) | `8` (**`8`**) | `4` (`1`) | `78` | `+9` | `-10` | `3` | `-1` |
| **PopQA** | `44` (`43`) | `11` (**`11`**) | `15` (`14`) | `30` (`3`) | `54` | **`+17`** | `-1` | `28` | **`+16`** |
| **OVERALL (400q)** | **`231` (`225`)** | **`43` (`33`)** | **`67` (`65`)** | **`59` (`8`)** | **`258`** | **`+73`** | **`-16`** | **`53`** | **`+57`** |

### 8.2 Tiêu chí tham chiếu — `Exact Match == 1.0` (`analysis/by_exact_match/conflict_analysis.xlsx`)

| Nhóm xung đột (`EM == 1`) | Số câu | Tỷ trọng | ASTUTE Đúng | ASTUTE Acc | AR Đúng | AR Acc |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. `Both_Correct`** | `195` | `48.8%` | **`193`** | **`99.0%`** | `191` | `97.9%` |
| **2. `Only_RAG_Correct`** | `52` | `13.0%` | **`37`** | **`71.2%`** | `31` | `59.6%` |
| **3. `Only_NoRAG_Correct`** | `72` | `18.0%` | **`69`** | **`95.8%`** | `62` | `86.1%` |
| **4. `Both_Incorrect`** | `81` | `20.3%` | **`16`** | **`19.8%`** | `11` | `13.6%` |
| **TỔNG (`EM == 1`)** | **`400`** | **`100.0%`** | **`315`** | **`78.8%`** | **`295`** | **`73.8%`** |

- **Cán cân chuyển đổi theo `EM == 1`:** Giữ đúng `230` · **Sửa đúng `+85`** · Làm hỏng `-17` · Vẫn sai `68` → **Lãi ròng `+68` câu** (NQ `+28`, TriviaQA `+22`, PopQA `+19`, BioASQ-Short `-1`).

---

## 9. Phân loại Lỗi MECE của ASTUTE RAG (Error Taxonomy)

### 9.1 Lỗi ngữ nghĩa thực sự (`Correctness < 0.8` — `69 / 400` câu lỗi, `17.3%`)

| Mã lỗi MECE | Ý nghĩa | Tổng lỗi | % Lỗi | % Tập 400q | NQ (`20`) | TriviaQA (`7`) | BioASQ-Short (`13`) | PopQA (`29`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`ERR_04_Dual_Knowledge_Gap`** | Thiếu tri thức kép (không có gold chunk & cả 2 baseline sai) | **`36`** | **`52.2%`** | `9.0%` | `13` | `2` | `2` | **`19`** |
| **`ERR_03_Hallucination_Overrides_RAG`** | Tự sinh/tổng hợp ASTUTE làm hỏng đáp án Standard RAG đúng | **`16`** | **`23.2%`** | `4.0%` | `3` | `2` | **`10`** | `1` |
| **`ERR_01_Gold_Present_Reasoning_Fail`** | Có gold chunk nhưng không trích xuất/suy luận được | **`15`** | **`21.7%`** | `3.8%` | `4` | `2` | `1` | **`8`** |
| **`ERR_02_Noise_Overrides_Memory`** | Nhiễu retrieval lấn át trí nhớ nội tại đúng | **`2`** | `2.9%` | `0.5%` | `0` | `1` | `0` | `1` |
| **`ERR_05_Format_Mismatch`** | Lệch định dạng EM (không xuất hiện ở tiêu chí ngữ nghĩa) | `0` | `0.0%` | `0.0%` | `0` | `0` | `0` | `0` |

### 9.2 Lỗi theo Exact Match (`EM == 0` — `85 / 400` câu lỗi, `21.3%`)

| Mã lỗi MECE (`EM == 0`) | Tổng lỗi | % Lỗi EM | NQ (`27`) | TriviaQA (`7`) | BioASQ-Short (`25`) | PopQA (`26`) | Ghi chú |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`ERR_04_Dual_Knowledge_Gap`** | **`34`** | **`40.0%`** | `11` | `2` | `3` | `18` | Giới hạn trên của corpus/retrieval + trí nhớ |
| **`ERR_05_Format_Mismatch`** | **`31`** | **`36.5%`** | `12` | `2` | **`15`** | `2` | Đáp án đúng ngữ nghĩa (`Corr ≥ 0.8`) nhưng viết dài/khác chuỗi EM |
| **`ERR_01_Gold_Present_Reasoning_Fail`** | `11` | `12.9%` | `3` | `1` | `1` | `6` | Cần tăng độ chính xác trích xuất từ chunk đúng |
| **`ERR_03_Hallucination_Overrides_RAG`** | `8` | `9.4%` | `1` | `1` | `6` | `0` | Tập trung chủ yếu ở nhóm `yesno` của `BioASQ-Short` |
| **`ERR_02_Noise_Overrides_Memory`** | `1` | `1.2%` | `0` | `1` | `0` | `0` | Cực thấp (`0.25%` toàn tập) |

> **Tổng kết bản đồ lỗi:**
> - Hơn một nửa lỗi ngữ nghĩa (**`36/69 = 52.2%`**) là **`ERR_04_Dual_Knowledge_Gap`** bất khả kháng (chủ yếu ở thực thể hiếm `PopQA`: 19 câu và `NQ`: 13 câu khi không có gold chunk trong top-5).
> - Nhóm lỗi **xung đột có thể khắc phục trực tiếp** (`ERR_03` + `ERR_02` = `18` câu, chiếm `4.5%` tập 400q) tập trung mạnh ở **`BioASQ-Short` (`10/18` câu)** do đặc thù bài toán y sinh có retrieval sạch (`P@5 = 0.882`) nhưng ASTUTE viết dài pha ngoại suy ngoài abstract hoặc xung đột giữa kiến thức lâm sàng hậu-bài báo với nhãn `yes`/`no` trong abstract.

---

## 10. Hồ sơ Tình huống Thực tế (Verified Case Studies từ 400 câu)

### 10.1 Các tình huống `ASTUTE RAG` thắng nổi bật (Wins)

1. **Kháng từ chối Standard RAG trên `BioASQ-Short` (`Only_NoRAG_Correct` → Đúng) — `bioasq13b_67e6c2fa18b1e36f2e0000c8` (`yesno`):**
   - *Câu hỏi:* `"Can gepotidacin be used for meningitis?"` | *GT:* `no`
   - *Standard RAG:* `"I don't know"` (`Corr=0.00`, `Faith=1.00`) vì abstract tập trung vào nhiễm khuẩn tiết niệu (uUTI) và lậu cầu chứ không nhắc viêm màng não.
   - *ASTUTE RAG:* Kết hợp kiến thức nội tại về phổ chỉ định của gepotidacin với dữ liệu thử nghiệm trong abstract → **`No, there is currently no clinical evidence or regulatory approval...` (`Corr = 1.00`)**.
2. **Hiệu ứng Hợp lực (`Both_Incorrect` → Synergy Đúng) ngay trên `BioASQ-Short` — `bioasq13b_67faf34018b1e36f2e00010a` (`yesno`):**
   - *Câu hỏi:* `"Have high values of blood pressure, body mass index (BMI), and non-high-density lipoprotein cholesterol been associated with a decreased risk of cardiovascular events?"` | *GT:* `no`
   - *No RAG:* Trả lời nhầm `"Yes, high values..."` (`Corr=0.00`); *Standard RAG:* `"I don't know."` (`Corr=0.00`).
   - *ASTUTE RAG:* Đối chiếu chiều tác động nguy cơ tim mạch giữa `P_GEN` và ngữ cảnh → chốt chính xác **`No. While high values of blood pressure, BMI, and non-HDL cholesterol...` (`Corr = 1.00`)**.
3. **Hợp lực giải mơ hồ thực thể trên `PopQA` (`Both_Incorrect` → Synergy Đúng) — `popqa_5068265`:**
   - *Câu hỏi:* `"Who was the screenwriter for Manhattan?"` | *GT:* `Edward Kitsis` / `Adam Horowitz` (tập phim *Once Upon a Time* tên *"Manhattan"*).
   - *No RAG:* `"Woody Allen and Marshall Brickman"` (`Corr=0.00`); *Standard RAG:* `"I do not know."` (`Corr=0.00`).
   - *ASTUTE RAG:* Phân tách rõ 2 nhóm tài liệu (phim điện ảnh 1979 vs tập phim truyền hình 2013) và chỉ rõ **Edward Kitsis & Adam Horowitz** → **`Corr = 1.00`, `EM = 1.00`**.
4. **Thắng áp đảo `qwen3:14b` khi thiếu ngữ cảnh trên `NQ` — `nq_val_3016`:**
   - *Câu hỏi:* `"the grand tour season 2 episode 2 celebrity guests"` | *GT:* `Brian Wilson` / `Kevin Pietersen`
   - **Gemini ASTUTE:** `P_GEN` nhớ chính xác khách mời **Kevin Pietersen & Brian Wilson** → **`Corr = 1.00`**.
   - **Qwen3-14B ASTUTE:** Trả lời sai rằng tập 2 không có khách mời nổi tiếng → **`Corr = 0.00`**.

### 10.2 Các tình huống lỗi điển hình & nguyên nhân gốc (Failure Root Causes)

1. **`ERR_03` do viết quá dài & pha ngoại suy trên `BioASQ-Short` Factoid (đạt `EM = 1.0` nhưng bị Judge trừ còn `0.70`) — `bioasq13b_67d45d5818b1e36f2e000012`:**
   - *Câu hỏi:* `"In which population has it been described an association between the CUBN gene and T2DM genetic susceptibility?"` | *GT:* `Greek`
   - *Standard RAG:* `"The Greek population."` (**`EM = 1.00, Corr = 1.00, Faith = 1.00`**).
   - *ASTUTE RAG:* Nêu đúng `"Greek"` (`EM = 1.00`), nhưng do `P_GEN` bổ sung thêm nhiều quần thể khác (người châu Âu, Đông Á...) ngoài abstract PubMed nên Judge chấm **`Corr = 0.70`, `Faith = 0.50`** → rớt ngưỡng `0.8`! *(Cơ chế tương tự xảy ra ở `67d3434d18b1e36f2e000002` và `680a07a418b1e36f2e000148` — đây là 3 ca rất dễ khắc phục bằng cách siết độ cô đọng trong `<ANSWER>`!)*
2. **`ERR_03` do lệch mốc thời gian / cập nhật khoa học (Temporal Drift) — 2 ví dụ kinh điển:**
   - **`bioasq13b_67ed4c9018b1e36f2e0000f5` (`BioASQ-Short`, `yesno`):** *"Is there any DNA vaccine approved for use in humans?"* — GT = `no` (theo abstract cũ trong corpus), Standard RAG = `No` (`1.00`), nhưng Gemini `P_GEN` nhớ chính xác **ZyCoV-D** (vaccine DNA đầu tiên được cấp phép khẩn cấp cho người tại Ấn Độ) → ASTUTE trả `Yes` (`Corr = 0.00`, `Faith = 0.00`).
   - **`sfq_15448` (`TriviaQA`):** *"At what age does an individual first become entitled to a free TV licence?"* — GT Wikipedia 2018 = `75`, Standard RAG = `75` (`1.00`), nhưng Gemini `P_GEN` áp dụng luật Anh hậu-2020 (bãi bỏ miễn phí phổ quát tuổi 75, đổi sang điều kiện Pension Credit) → ASTUTE bị chấm `Corr = 0.30` (trong khi `qwen3:14b` bám nguồn 2018 đạt `1.00`).
3. **`ERR_03` do tính toán số liệu/tổng hợp sai (`BioASQ-Short`, `factoid`) — `bioasq13b_67d496ed18b1e36f2e000019`:**
   - *Câu hỏi:* `"What's the increase in CORE profiles in JASPAR 2024 compared to the previous release?"` | *GT:* `20%`
   - *Standard RAG:* `20%` (`1.00`). *ASTUTE RAG:* Trích con số tuyệt đối `"329 new profiles"` thay vì phần trăm tăng trưởng → **`EM = 0.00, Corr = 0.00`**.
4. **`ERR_02` (rất hiếm — chỉ `2/400` câu) — `sfq_13471` (`TriviaQA`) & `popqa_2284612` (`PopQA`):**
   - `sfq_13471`: *No RAG* trả đúng `Bugs Bunny`, *Standard RAG* nói `I do not know`, *ASTUTE* bị phân tâm bởi thông tin nguyên mẫu (*Happy Rabbit* trong *Porky's Hare Hunt* 1938) nên không chốt thẳng `Bugs Bunny` (`Corr = 0.30`).
   - `popqa_2284612` (*"Who was the producer of The Bay?"*): *No RAG* đúng `Barry Levinson`, nhưng vì có nhiều phim/series tên *"The Bay"* trong kết quả truy xuất, ASTUTE liệt kê phân nhánh dài dòng thay vì chốt `Barry Levinson` (`Corr = 0.10`).

---

## 11. Kết luận, Giới hạn phương pháp & Kiến nghị kỹ thuật

### 11.1 Kết luận tổng thể
Trên bộ 4 dataset chuẩn mới nhất (`NQ + TriviaQA + BioASQ-Short + PopQA`, `400` câu, `Dense top-5` dùng chung), **Gemini (`gemini-3.1-flash-lite`) + ASTUTE RAG** đạt hiệu năng cao nhất và cân bằng nhất giữa độ chính xác chuỗi lẫn ngữ nghĩa (**`0.788` EM · `0.849` Correctness · `82.8%` Corr ≥ 0.8**), tuân thủ **100%** quy trình hợp nhất 3 bước `Step 1 → Step 2 → Step 3 → <ANSWER>` và vượt trội rõ rệt so với cả `No RAG`, `Standard RAG`, `Answer Refinement` lẫn mô hình nguồn mở mạnh hơn cùng bộ test (`qwen3:14b`).

### 11.2 Giới hạn cần ghi nhận khi trích dẫn học thuật
- Bộ 400 câu ghép kết hợp lượt chạy `19/12` (`nq`, `triviaqa`, `popqa` — `300q`) và lượt `20/12` (`bioasq_short` — `100q`) có khác biệt nhỏ ở lời văn siết IDK/Step1-3 và `maxOutputTokens` (`1024` vs `2048`) trên `ASTUTE_P_ANS`. Dữ liệu kiểm toán xác nhận khác biệt này không gây cắt cụt (`0/2,400`) hay thay đổi hành vi tuân thủ (`400/400` đủ 3 bước).
- Một số câu hỏi nhạy cảm theo mốc thời gian (Wikipedia 2018 & PubMed abstract đơn lẻ) xuất hiện hiện tượng **Temporal Drift** khi đánh giá mô hình hiện đại (`gemini-3.1-flash-lite`), cần lưu ý tách biệt với lỗi ảo giác thực sự.

### 11.3 Kiến nghị tối ưu hóa kỹ thuật tiếp theo
1. **Rút gọn đáp án trong thẻ `<ANSWER>` của `ASTUTE_P_ANS` (Ưu tiên cao nhất — cải thiện ngay cả EM lẫn `BioASQ-Short` Corr):**
   - Hiện `ASTUTE RAG` viết trung bình `33.0` từ trong `<ANSWER>`, gây ra **`31` câu `ERR_05_Format_Mismatch`** và **`3` câu `BioASQ-Short` Factoid (`EM=1.0`, `Corr=0.70`)** bị Judge phạt vì chèn thêm ngoại suy ngoài nguồn. Bổ sung chỉ thị *"Inside `<ANSWER>...</ANSWER>`, output ONLY the minimal canonical answer phrase (or `Yes`/`No` for yes/no questions), without extra caveats or explanations"* có tiềm năng đẩy **EM** lên **`~0.83+`** và **Correctness `BioASQ-Short`** lên **`~0.93+`**.
2. **Điều tiết trọng số nguồn ngoài khi Retrieval có độ tin cậy rất cao (`BioASQ-Short` Factoid):**
   - Khi `top-5` tài liệu truy xuất đồng thuận cao và `Standard RAG` không từ chối (như `BioASQ-Short` với `P@5 = 0.882`), nên ưu tiên bám kết luận của tài liệu truy xuất thay vì để `P_GEN` mở rộng thêm giả thuyết lâm sàng ngoài nguồn — giúp thu hẹp `10` ca `ERR_03` trên `BioASQ-Short`.
3. **Nâng trần Retrieval cho `NQ` và `PopQA` (`ERR_04` = 52.2% lỗi ngữ nghĩa):**
   - Áp dụng **2-stage Retrieve & Rerank** (`Dense top-20 → Cross-Encoder Reranker → top-5`) để cải thiện `Precision@5` hiện còn thấp ở `NQ` (`0.228`) và `PopQA` (`0.208`).

---

## 12. Danh mục đầy đủ tệp trong thư mục kết quả

```text
outputs_benchmark/2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged/
├── README_SUMMARY.md                              # Tóm tắt điều hành (cùng cấu trúc với bản qwen3-14b)
├── BAO_CAO_PHAN_TICH_CHI_TIET_GEMINI_400Q.md      # Tài liệu phân tích hoàn chỉnh (tệp này)
├── 01_run_config_and_prompts.json                 # Cấu hình, nguồn ghép & SHA-256, 6 Batch Job IDs, prompt 19/12 & 20/12
├── 02_metrics_summary.xlsx                        # 6 sheets: Overview, Retrieval, BioASQ_Short_Breakdown, Vs_Qwen3_14B, Compliance, Conflict_Error
├── 03_per_question_table.xlsx                     # Bảng phẳng 400 dòng (4 chế độ + token + nhãn xung đột & mã lỗi, AutoFilter)
├── basic_metrics.xlsx                             # Bảng 2 tầng chuẩn (Retrieval_Comparison + Generation_Comparison) tương thích eval/
├── fullresult.json                                # Toàn bộ 400 bản ghi kết quả đã ghép + metadata + audit (tương thích eval/)
├── traces/
│   ├── reused_retrieval_summary.json              # Tổng hợp Stage 1 Retrieval 400q (Dense #1)
│   ├── merge_provenance_manifest.json             # Bản kê truy vết nguồn ghép & parity check 400/400
│   └── merged_generation_calls.jsonl              # Toàn bộ 2,400 dấu vết lời gọi Vertex AI Batch (finishReason + token usage)
└── analysis/
    ├── by_correctness_0.8/                        # Phân tích lỗi ưu tiên ngữ nghĩa (Correctness >= 0.8)
    │   ├── conflict_analysis.xlsx
    │   ├── error_taxonomy.xlsx
    │   └── astute_error_logs.xlsx
    ├── by_exact_match/                            # Phân tích lỗi theo chuỗi chính xác (EM == 1)
    │   ├── conflict_analysis.xlsx
    │   ├── error_taxonomy.xlsx
    │   └── astute_error_logs.xlsx
    └── wrong_chunks/                              # Hồ sơ chi tiết top-5 chunks + P_GEN + Judge reasons các câu sai ngữ nghĩa
        ├── wrong_chunks_nq_corr08.md              # 20 câu lỗi ngữ nghĩa + phụ lục 12 câu ERR_05
        ├── wrong_chunks_triviaqa_corr08.md        # 7 câu lỗi ngữ nghĩa + phụ lục 2 câu ERR_05
        ├── wrong_chunks_bioasq_short_corr08.md    # 13 câu lỗi ngữ nghĩa + phụ lục 15 câu ERR_05
        └── wrong_chunks_popqa_corr08.md           # 29 câu lỗi ngữ nghĩa + phụ lục 2 câu ERR_05
```

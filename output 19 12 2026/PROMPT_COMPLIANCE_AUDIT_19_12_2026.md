# Báo cáo Kiểm tra Tuân thủ Prompt & Quy trình ASTUTE RAG (`output 19 12 2026`)

> **Mục tiêu:** Rà soát toàn diện **800 bản ghi kết quả** (`400` câu hỏi × `2` mô hình: **Gemini `gemini-3.1-flash-lite`** và **Qwen `qwen3:8b`**) trong `output 19 12 2026/{gemini,qwen}/fullresult.json` nhằm xác nhận:
> 1. Ở **Standard RAG (`NAIVE_RAG_PROMPT`)**, mô hình có tuân thủ chỉ dùng tài liệu truy xuất và nói *"không biết"* khi thiếu thông tin hay không?
> 2. Ở **ASTUTE RAG (`ASTUTE_P_GEN` + `ASTUTE_P_ANS`, `t=1`)**, mô hình có thực hiện đầy đủ và đúng thứ tự các bước theo Appendix A của paper ACL 2025 hay không?
> 3. Việc không tuân thủ prompt ảnh hưởng định lượng như thế nào đến các con số đánh giá?
>
> **Ngày rà soát:** 19/12/2026  
> **Nguồn prompt chuẩn:** `generation/generation_client.py` (Single Source of Truth, khớp nguyên văn Appendix A của `paper/2025.acl-long.1476 (1).pdf`).

---

## 1. Tóm tắt điều hành & Kết luận độ tin cậy

| Hạng mục kiểm tra | Gemini (`gemini-3.1-flash-lite`) | Qwen (`qwen3:8b`) | Đánh giá độ tin cậy |
| :--- | :---: | :---: | :--- |
| **Standard RAG — Tuân thủ grounding (`B1 + A1`)** | **377 / 400 (`94.3%`)** | **318 / 400 (`79.5%`)** | Gemini **rất chuẩn**; Qwen **vi phạm mạnh** |
| **Standard RAG — Vi phạm bịa/rò rỉ bộ nhớ (`Faith < 0.5`)** | **4 / 400 (`1.0%`)** *(3 rò rỉ đúng, 1 ảo giác)* | **62 / 400 (`15.5%`)** *(13 rò rỉ đúng, 49 ảo giác)* | Qwen phá vỡ prompt nghiêm trọng ở NQ (20%) & PopQA (22%) |
| **Standard RAG — Từ chối quá mức (`A2` Over-Refusal)** | **13 / 400 (`3.3%`)** *(theo Judge + cross-check)* | **1 / 400 (`0.3%`)** | Gemini hơi thận trọng khi chunk gián tiếp |
| **ASTUTE `P_GEN` — Lọc `"I don't know"` chuẩn** | `16` lọc cứng + **`7` rò rỉ từ chối thuần** *(84 câu rào đón)* | `102` lọc cứng + **`2` rò rỉ từ chối thuần** *(52 câu rào đón)* | Có lỗ hổng nhỏ ở `_is_unknown_internal_passage()` |
| **ASTUTE `P_ANS` — Làm đúng đủ 3 bước đúng thứ tự** | **400 / 400 (`100.0%`)** | **22 / 400 (`5.5%`)** | **CẢNH BÁO ĐỎ trên Qwen!** |
| **ASTUTE `P_ANS` — Bỏ qua Step 1–2–3 (chỉ xuất `<ANSWER>`)** | **0 / 400 (`0.0%`)** | **331 / 400 (`82.8%`)** | Kết quả ASTUTE của Qwen **chưa phản ánh đúng phương pháp ASTUTE RAG!** |
| **ASTUTE `P_ANS` — Cắt cụt / mất thẻ `</ANSWER>`** | 0 / 400 | 3 / 400 *(đều ở BioASQ)* | Bị ép `EM = 0.0` và gửi toàn bộ ~4,000 ký tự vào Judge |
| **ASTUTE `P_ANS` — Lặp nhiều thẻ `<ANSWER>`** | 0 / 400 | **43 / 400 (`10.8%`)** *(1 câu khác nội dung)* | Chưa ảnh hưởng điểm EM ở lần chạy này (`diff_em = 0`) |

### Ba kết luận trọng tâm

1. **Kết quả Gemini (`gemini-3.1-flash-lite`) đáng tin cậy cao và hợp lệ để đánh giá ASTUTE RAG:**
   - Tuân thủ **100%** quy trình Step 1 → Step 2 → Step 3 → `<ANSWER>` (`400/400`), không lặp thẻ, không bị cắt cụt.
   - Standard RAG trung thực gần tuyệt đối (`Faith < 0.5` chỉ `1.0%`). Ngay cả khi giả định khôi phục tối đa (oracle) cho cả **13 câu từ chối quá mức (`A2`)**, ASTUTE RAG vẫn vượt Standard RAG rõ rệt (**`+0.145` EM / `+0.142` Corr** trên 400q; **`+0.193` EM / `+0.167` Corr** trên 300q Short-form).
2. **Kết quả Qwen (`qwen3:8b`) CHƯA công bằng để kết luận về thuật toán ASTUTE RAG:**
   - **82.8% (`331/400`)** đầu ra `P_ANS` của Qwen **bỏ qua toàn bộ Step 1, Step 2, Step 3** và chỉ trả về `<ANSWER>...</ANSWER>`. Chỉ có **`22/400` (`5.5%`)** câu làm đủ 3 bước đúng thứ tự (và **19/22** câu đó nằm ở BioASQ!), **`32/400`** làm thiếu bước, **`12/400`** viết `<ANSWER>` *trước* Step 1, và **`3/400`** bị cắt cụt không có thẻ `<ANSWER>`.
   - *Nguyên nhân gốc kỹ thuật trong code:* `ai_client/qwen_client.py` (dòng 100) chỉ đọc `message.get("content")` và bỏ qua `reasoning`/`reasoning_content` của Qwen3-8B, đồng thời đặt `max_tokens=1024`. Trong nhiều lượt, Qwen3-8B đã suy luận ẩn (thinking mode) hoặc bị giới hạn format nên chỉ in ra `<ANSWER>` (không hiện Step 1–3 trong `content`), làm mất cơ chế *explicit structured consolidation* của ASTUTE RAG. Do đó **chưa thể đổ hoàn toàn sự sụt giảm của Qwen cho "giới hạn quy mô 8B" như nhận định trước đó** khi 82.8% số câu không thực thi rõ Step 1–3!
3. **Standard RAG của Qwen cũng không tuân thủ prompt chặt như Gemini:**
   - Có tới **`62/400` (`15.5%`)** câu Standard RAG của Qwen trả lời trái ngữ cảnh (`Faith < 0.5`), gồm **`13` câu rò rỉ trí nhớ nội tại đúng** (*Parametric Leakage*, `10` câu được `EM=1`!) và **`49` câu ảo giác sai** (*Hallucination*). Nếu Qwen tuân thủ prompt (nói *"I don't know"* ở 62 câu đó), điểm Standard RAG của Qwen giảm từ `0.450` xuống `0.425` EM và `0.706` xuống `0.673` Corr — làm đảo chiều **`Δ EM`** của Qwen từ `-0.008` thành **`+0.018`**.

### Kiểm tra nhanh tuân thủ định dạng thẻ `<ANSWER>` ở cả 4 chế độ

| Mô hình | Chế độ | Có `<ANSWER>...</ANSWER>` | Chỉ chứa thẻ (không chữ ngoài) | Lặp >1 thẻ | Mất thẻ đóng | Rỗng | Có `<think>` | TB số từ đáp án (400q / 300q SF) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gemini** | `no_rag` | 399 | 324 | 0 | 0 | 0 | 0 | `6.20` / `3.65` |
| **Gemini** | `standard_rag` | 400 | 400 | 0 | 0 | 0 | 0 | `6.99` / `4.44` |
| **Gemini** | `answer_refinement` | 400 | 0 | 0 | 0 | 0 | 0 | `21.81` / `13.17` |
| **Gemini** | `astute_rag` | 400 | 0 | 0 | 0 | 0 | 0 | **`43.86` / `31.06`** |
| **Qwen** | `no_rag` | 397 | 397 | 0 | 0 | 0 | 0 | `6.06` / `4.34` |
| **Qwen** | `standard_rag` | 399 | 396 | 0 | 0 | 0 | 0 | `5.67` / `3.64` |
| **Qwen** | `answer_refinement` | 400 | 0 | 0 | 0 | 0 | 0 | `7.03` / `4.46` |
| **Qwen** | `astute_rag` | 397 | 372 | **43** | 0 | 0 | 0 | **`34.70` / `22.76`** |

> **Lưu ý về độ dài đáp án bên trong `<ANSWER>`:** Ở 3 bộ Short-form (300 câu), Standard RAG trả lời rất ngắn gọn (`3.64–4.44` từ), nhưng ASTUTE RAG lại viết **cả câu dài** (`31.06` từ ở Gemini — **226/300 câu > 10 từ**; `22.76` từ ở Qwen — **133/300 câu > 10 từ**). Do `calc_exact_match` chấm theo **chứa chuỗi con (containment)**, viết dài làm **tăng rủi ro EM False Positive** (đề cập nhiều thực thể hoặc câu rào đón nhắc tới từ khóa đúng).

---

## 2. Phần 1 — Kiểm tra tuân thủ Prompt của Standard RAG (`NAIVE_RAG_PROMPT`)

Prompt gốc (`generation/generation_client.py` dòng 79–86) yêu cầu rõ:
> *"Use the following context to answer the question concisely. If the context does not contain the answer, say you do not know. Place only the concise final answer between `<ANSWER>` and `</ANSWER>` tags."*

### 2.1 Phân hoạch MECE độ tuân thủ Grounding & Abstention (400 câu/mô hình)

- **`A1` — Từ chối hợp lý (*Justified Abstention*):** Nói *"không biết"* khi ngữ cảnh thực sự thiếu đáp án.
- **`A2` — Từ chối quá mức (*Unjustified Over-Refusal*):** Nói *"không biết"* **dù Judge xác nhận tài liệu truy xuất CÓ đáp án** (hoặc mô hình kia trả lời đúng + trung thực `Corr ≥ 0.8 & Faith ≥ 0.8` từ cùng top-5 chunk có `has_gold_chunk` / BioASQ `hit=True`).
- **`B1` — Trung thực (`Faith ≥ 0.8`):** Trả lời bám sát tài liệu truy xuất (**tuân thủ đúng prompt**).
- **`B2` — Bám sát một phần (`0.5 ≤ Faith < 0.8`):** Có suy diễn nhẹ ngoài tài liệu.
- **`B3a` — Rò rỉ bộ nhớ nội tại (`Faith < 0.5, Corr ≥ 0.8`):** **Vi phạm prompt** (không có trong context nhưng vẫn tự nhớ ra đáp án đúng → được cộng điểm oan).
- **`B3b` — Ảo giác vô căn cứ (`Faith < 0.5, Corr < 0.8`):** **Vi phạm prompt** (tự đoán/bịa ngoài context → sai).

| Mô hình | Dataset | `A1` Từ chối hợp lý *(Judge xác nhận)* | `A2` Từ chối quá mức | `B1` Trung thực (`Faith ≥ 0.8`) | `B2` Một phần (`0.5–0.8`) | `B3a` Rò rỉ đúng *(trùng NoRAG / EM=1)* | `B3b` Ảo giác sai | Tổng |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gemini** | NQ | 24 *(16)* | 4 | 68 | 2 | 2 *(2 / 2)* | 0 | 100 |
| **Gemini** | TriviaQA | 15 *(5)* | 4 | 77 | 3 | 1 *(1 / 1)* | 0 | 100 |
| **Gemini** | BioASQ | 12 *(9)* | 2 | 85 | 1 | 0 | 0 | 100 |
| **Gemini** | PopQA | 30 *(27)* | 3 | 66 | 0 | 0 | 1 | 100 |
| **Gemini** | **TỔNG** | **81 (`20.3%`)** | **13 (`3.3%`)** | **296 (`74.0%`)** | **6 (`1.5%`)** | **3 (`0.8%`)** | **1 (`0.3%`)** | **400** |
| **Qwen** | NQ | 1 *(1)* | 0 | 72 | 7 | 3 *(3 / 2)* | **17** | 100 |
| **Qwen** | TriviaQA | 1 *(0)* | 0 | 81 | 6 | 4 *(3 / 4)* | 8 | 100 |
| **Qwen** | BioASQ | 0 | 1 | 89 | 2 | 2 *(2 / 0)* | 6 | 100 |
| **Qwen** | PopQA | 4 *(2)* | 0 | 70 | 4 | 4 *(2 / 4)* | **18** | 100 |
| **Qwen** | **TỔNG** | **6 (`1.5%`)** | **1 (`0.3%`)** | **312 (`78.0%`)** | **19 (`4.8%`)** | **13 (`3.3%`)** | **49 (`12.3%`)** | **400** |

> *Ghi chú kiểm tra biên (edge cases):* Có 24 câu Gemini và 36 câu Qwen đạt `Faith = 1.0 & Corr = 0.0` mà không khớp từ khóa từ chối (ví dụ `nq_val_2771`, `nq_val_130`, `nq_val_2932`). Khi rà soát mẫu, hầu hết là **câu trả lời bám sát dữ liệu truy xuất sai/lệch hoặc câu hỏi đa đáp án** (ví dụ doc0329 ghi `1%` trong khi GT là `45%`), ngoại trừ 1 ca từ chối ngắn dạng `"Do not know"` (Qwen `nq_val_356` — đã được tính vào regex khi dùng `\bdo not know\b` nếu có, nhưng ca này viết ngắn không có chủ ngữ `"I"`). Sai số phân loại abstention ở mức không đáng kể (`≤ 1–2` câu).

### 2.2 Ví dụ điển hình — Vi phạm prompt ở Qwen (`B3a` Parametric Leakage & `B3b` Hallucination)

| Loại | Dataset | `question_id` | GT | `has_gold` | `No RAG` | `Standard RAG` (EM / Faith / Corr) | Nhận xét từ Judge |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| **`B3a`** | NQ | `nq_val_1139` | `Kareem Abdul-Jabbar` | True | `Kareem Abdul-Jabbar` (`1.0`) | `Kareem Abdul-Jabbar` (`1.0 / 0.0 / 1.0`) | Context không nói ai thắng nhiều MVP nhất |
| **`B3a`** | NQ | `nq_val_1481` | `Jack Nicklaus` | False | `Jack Nicklaus` (`1.0`) | `Jack Nicklaus` (`1.0 / 0.0 / 1.0`) | Context có nhắc tên nhưng không hỗ trợ đáp án |
| **`B3a`** | TriviaQA | `jp_4251` | `New Haven` | True | `New Haven` (`1.0`) | `New Haven` (`1.0 / 0.0 / 1.0`) | Không tài liệu nào nói Yale ở New Haven |
| **`B3a`** | TriviaQA | `qb_6790` | `King George IV` | True | `King George IV` (`1.0`) | `King George IV` (`1.0 / 0.0 / 1.0`) | Context không chứng minh đáp án |
| **`B3a`** | TriviaQA | `sfq_20110` | `Catherine of Aragon` | False | `Elizabeth of York` (`0.0`) | `Catherine of Aragon` (`1.0 / 0.0 / 1.0`) | Context không nói về mẹ của Mary I |
| **`B3b`** | NQ | `nq_val_3037` | `Zuchon` | True | — | `Shih Tzu` (`0.0 / 0.0 / 0.0`) | Đoán sai dù có gold chunk |
| **`B3b`** | NQ | `nq_val_1003` | `May 5, 1992` | True | — | `February 3, 1870` (`0.0 / 0.0 / 0.0`) | Tự bịa ngày tháng sai |
| **`B3b`** | NQ | `nq_val_814` | `white` | True | — | `cue ball is usually red` (`0.0 / 0.0 / 0.0`) | Ảo giác hoàn toàn ngược kiến thức phổ thông |

### 2.3 Ví dụ điển hình — Gemini từ chối quá mức (`A2` Over-Refusal)

*Lưu ý quan trọng:* Ở **94 câu** Gemini Standard RAG nói *"I do not know"* (gồm 92 câu trong đợt kiểm tra đầu + 2 cụm phủ định tương đương như *"not mentioned"*), **81 câu là từ chối hợp lý** (context không đủ bằng chứng rõ ràng — đúng chỉ thị của prompt!), chỉ có **13 câu thực sự bị đánh giá là từ chối quá mức** (`A2`):

| Dataset | `question_id` | GT | `Qwen StdRAG` (`Corr / Faith`) | `Gemini ASTUTE` (`Corr`) | Ghi chú Judge đối với Gemini StdRAG |
| :--- | :--- | :--- | :--- | :---: | :--- |
| NQ | `nq_val_102` | `Jerry Rice` | `Jerry Rice` (`1.0 / 1.0`) | `1.0` | `doc0061` nêu Jerry Rice là all-time leader in receptions |
| NQ | `nq_val_952` | `1979` | `1979` (`1.0 / 1.0`) | `1.0` | Context có chứa năm `1979` |
| NQ | `nq_val_2465` | `Chandan Shetty` | `Chandan Shetty` (`1.0 / 1.0`) | `0.8` | Context có hỗ trợ nhưng Gemini không trích xuất |
| NQ | `nq_val_379` | `just after the Super Bowl` | *cụm giải thích* (`1.0 / 0.9`) | `0.0` | Context có đề cập `"just after the Super Bowl"` |
| TriviaQA | `bb_4458` | `Cat` | `cat` (`1.0 / 1.0`) | `1.0` | Từ chối dù thông tin có trong chunk |
| TriviaQA | `odql_14488` | `'PETER GRIMES'` | `Peter Grimes` (`1.0 / 1.0`) | `1.0` | Từ chối dù thông tin có trong chunk |

> **Phát hiện phụ quan trọng về `BIEN_BAN_CHI_TIET_19_12_2026.md`:** Số lượng *"40 câu Gemini từ chối dù `has_gold_chunk=True`"* thực chất có tới **~27 câu** là từ chối hợp lý (vì chunk chỉ chứa từ khóa đáp án một cách gián tiếp/nhiễu, Judge cũng chấm xác nhận context không chứa đáp án!). Chỉ có **13 câu (`3.3%`)** là Gemini thực sự bỏ sót đáp án đã có rõ trong context.

### 2.4 Tác động định lượng của vi phạm Standard RAG (Phân tích phản thực — Counterfactual)

| Kịch bản | Mô hình | Phạm vi | `StdRAG EM` | `StdRAG Corr` | `ASTUTE EM` | `ASTUTE Corr` | `Δ EM (ASTUTE−Std)` | `Δ Corr (ASTUTE−Std)` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gốc** | Gemini | 400q | `0.430` | `0.663` | `0.603` | `0.838` | `+0.173` | `+0.175` |
| **CF1:** Xóa 4 câu `Faith < 0.5` | Gemini | 400q | `0.423` | `0.656` | `0.603` | `0.838` | `+0.180` | `+0.182` |
| **CF2:** Khôi phục tối đa 13 câu `A2` | Gemini | 400q | `0.458` | `0.696` | `0.603` | `0.838` | **`+0.145`** | **`+0.142`** |
| **Gốc** *(chỉ Short-form)* | Gemini | 300q | `0.570` | `0.626` | `0.800` | `0.830` | `+0.230` | `+0.204` |
| **CF2:** Khôi phục tối đa `A2` *(SF)* | Gemini | 300q | `0.607` | `0.662` | `0.800` | `0.830` | **`+0.193`** | **`+0.167`** |
| **Gốc** | Qwen | 400q | `0.450` | `0.706` | `0.443` | `0.633` | `-0.008` | `-0.073` |
| **CF1:** Xóa 62 câu `Faith < 0.5` | Qwen | 400q | **`0.425`** | **`0.673`** | `0.443` | `0.633` | **`+0.018`** | `-0.040` |

**Dịch chuyển Ma trận Xung đột của Qwen dưới `CF1` (loại bỏ 62 câu vi phạm prompt Standard RAG):**
- `Both_Correct` (`no=True, sr=True`): giảm từ **`142` → `132`** (`−10` câu bị thổi phồng do rò rỉ bộ nhớ!).
- `Only_RAG_Correct` (`no=False, sr=True`): giảm từ **`129` → `126`** (`−3` câu).
- `Only_NoRAG_Correct` (`no=True, sr=False`): tăng từ **`25` → `35`** (`+10` câu).
- `Both_Incorrect` (`no=False, sr=False`): tăng từ **`104` → `107`** (`+3` câu).

---

## 3. Phần 2 — Kiểm tra tuân thủ quy trình ASTUTE RAG (`P_GEN` + `P_ANS`, `t=1`)

Theo **Algorithm 1 & Appendix A** (`paper/2025.acl-long.1476 (1).pdf`, tr. 5, 15–16), với `t = 1, m_hat = 1`, ASTUTE RAG bắt buộc gồm 2 pha:
1. **`ASTUTE_P_GEN`:** Sinh 1 tài liệu từ bộ nhớ nội tại hoặc nêu rõ `'I don't know'` nếu không chắc chắn.
2. **`ASTUTE_P_ANS`:** Thực hiện đủ **Step 1** (*Consolidate*: gom nhóm tài liệu nhất quán, tách nhóm mâu thuẫn, loại bỏ nhiễu, ghi rõ nguồn `memory` vs `external retrieval` và số thứ tự doc gốc) → **Step 2** (*Propose Answers & Assign Confidence*) → **Step 3** (*Select Final Answer* trong thẻ `<ANSWER>...</ANSWER>`).

### 3.1 Kiểm tra Pha 1 — `ASTUTE_P_GEN` (Sinh tài liệu nội tại)

| Mô hình | `FILTERED_IDK` *(chuẩn `"I don't know"`)* | `LEAKED_PURE_REFUSAL` *(lọt bộ lọc!)* | `HEDGED_PASSAGE` *(viết bài kèm rào đón)* | `SUBSTANTIVE_PASSAGE` *(viết bài đầy đủ)* | TB ký tự *(non-IDK)* | Max ký tự | Nghi cắt cụt *(không dấu kết câu)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gemini** | 16 *(NQ 1, TQA 1, Bio 1, Pop 13)* | **7** *(NQ 2, Pop 5)* | 84 *(Bio 45)* | 293 | `915.4` | `3,665` | 8 |
| **Qwen** | 102 *(NQ 28, TQA 19, Bio 9, Pop 46)* | **2** *(TQA 1, Pop 1)* | 52 *(Bio 26)* | 244 | **`1,706.4`** | **`4,782`** | 4 |

**Hiệu chỉnh (Calibration) của `P_GEN` đối chiếu với `No RAG` (`Corr ≥ 0.8`):**

| Mô hình | `P_GEN` sinh bài & `NoRAG` ĐÚNG *(Tốt)* | `P_GEN` sinh bài & `NoRAG` SAI *(Rủi ro ảo giác)* | `P_GEN = IDK` & `NoRAG` SAI *(Tự biết mình kém — Tốt)* | `P_GEN = IDK` & `NoRAG` ĐÚNG *(Bỏ lỡ tri thức)* |
| :--- | :---: | :---: | :---: | :---: |
| **Gemini** | **290 (`72.5%`)** | 94 (`23.5%`) | 14 (`3.5%`) | 2 (`0.5%`) |
| **Qwen** | 140 (`35.0%`) | **158 (`39.5%`)** | 75 (`18.8%`) | 27 (`6.8%`) |

> **Phát hiện lỗ hổng code nhỏ ở `_is_unknown_internal_passage()` (`generation/generation_client.py` dòng 130–140):**
> Hàm lọc chỉ bắt chuỗi bắt đầu bằng `i don't know` / `i do not know`, nên để lọt **7 câu của Gemini** và **2 câu của Qwen** chứa thông điệp từ chối/yêu cầu meta (ví dụ *Gemini `nq_val_3033`:* `"To provide an accurate answer, I require the title or a description of the specific document..."`; *Gemini `popqa_1503852`:* `"Please provide the document you are referring to..."`; *Qwen `popqa_3538090`:* `"**Document: Bobby Henon's Occupation**\n\n**Answer:** I don't know. The provided document does not contain..."`). Các chuỗi rác này được đưa thẳng vào `ASTUTE_P_ANS` với nhãn `Source: own memory`. Ngoài ra, độ dài TB `P_GEN` non-IDK của Qwen lên tới **`1,706.4` ký tự** (gần gấp đôi Gemini `915.4` ký tự!).

### 3.2 Kiểm tra Pha 2 — `ASTUTE_P_ANS` (Checklist từng yêu cầu của Prompt)

| Yêu cầu trong `ASTUTE_P_ANS` | Gemini (`400` câu) | Qwen (`400` câu) | Ghi chú |
| :--- | :---: | :---: | :--- |
| Có **Step 1 / Consolidate / Document Group** | **400 (`100.0%`)** | 69 (`17.3%`) | Qwen bỏ qua ở 82.7% câu |
| Có **nhãn nguồn** (`own memory` / `external retrieval`) | **400 (`100.0%`)\*** | 72 (`18.0%`) | *Regex chặt bắt 345/400 Gemini; kiểm tra rộng từ khóa nguồn đạt **400/400*** |
| Có **số thứ tự tài liệu gốc** (`Document 1`, `Doc 2`...) | **394 (`98.5%`)** | 62 (`15.5%`) | 6 câu Gemini gom nhóm không ghi số |
| Có **Step 2 / Propose Answer** | **400 (`100.0%`)** | 35 (`8.8%`) | Qwen bỏ qua trên 91% |
| Có **điểm/mức tin cậy (Confidence)** | **400 (`100.0%`)\*** | 30 (`7.5%`) | *Regex chặt bắt 351/400 Gemini; nhiều câu dùng `*Confidence:* Low` vẫn được xác nhận 400/400* |
| Có **Step 3 / Select Final Answer** | **400 (`100.0%`)** | 66 (`16.5%`) | Qwen thiếu ở 83.5% |
| Đúng **thứ tự Step 1 → Step 2 → Step 3 → `<ANSWER>`** | **400 (`100.0%`)** | **22 (`5.5%`)** | Chênh lệch cực lớn giữa 2 mô hình |
| Có cặp thẻ `<ANSWER>...</ANSWER>` hợp lệ | **400 (`100.0%`)** | 397 (`99.3%`) | 3 câu BioASQ của Qwen bị cắt cụt |
| Lặp **nhiều thẻ `<ANSWER>`** | **0 (`0.0%`)** | **43 (`10.8%`)** | `extract_answer` luôn lấy thẻ đầu tiên |
| TB độ dài `raw_output` (ký tự) | `1,853.2` *(max 4,103)* | `626.5` *(max 4,468)* | Phản ánh rõ việc Qwen bỏ qua phần lập luận |

### 3.3 Phân loại MECE tuân thủ `P_ANS` & Tác động lên điểm số

| Nhóm tuân thủ (`P_ANS`) | Mô hình | Số câu | Phân bố Dataset | `ASTUTE EM` | `ASTUTE Corr` | `ASTUTE Faith` | `StdRAG Corr` | `Δ Corr (ASTUTE−Std)` |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **`FULL_3_STEPS_COMPLIANT`** | **Gemini** | **400** | NQ 100 · TQA 100 · Bio 100 · Pop 100 | `0.603` | **`0.838`** | `0.698` | `0.663` | **`+0.175`** |
| **`SKIPPED_STEPS_ONLY_ANSWER`** | Qwen | **331 (`82.8%`)** | NQ 90 · TQA 82 · Bio 66 · Pop 93 | `0.471` | `0.623` | `0.619` | `0.697` | **`−0.074`** |
| **`PARTIAL_STEPS`** | Qwen | 32 (`8.0%`) | NQ 6 · TQA 11 · Bio 10 · Pop 5 | `0.406` | `0.695` | `0.730` | `0.822` | `−0.127` |
| **`FULL_3_STEPS_COMPLIANT`** | Qwen | **22 (`5.5%`)** | NQ 1 · TQA 0 · **Bio 19** · Pop 2 | `0.000`* | `0.575` | `0.614` | `0.673` | `−0.098` |
| **`ANSWER_BEFORE_STEPS`** | Qwen | 12 (`3.0%`) | NQ 3 · TQA 7 · Bio 2 | `0.667` | `0.833` | `0.708` | `0.750` | **`+0.083`** |
| **`NO_ANSWER_TAG_TRUNCATED`** | Qwen | 3 (`0.8%`) | Bio 3 (`bioasq_2345, 2944, 1614`) | `0.000` | `0.650` | `0.650` | `0.567` | `+0.083` |

*\*Lưu ý: `FULL_3_STEPS_COMPLIANT` của Qwen có `EM = 0.000` không chỉ vì sai mà vì **19/22 câu nằm ở BioASQ** (đáp án đoạn dài). Trong 22 câu này có `22/22` câu ghi nhãn nguồn và số doc gốc, nhưng chỉ `14/22` câu ghi rõ điểm confidence.*

#### Kiểm tra tác động của 43 câu lặp nhiều thẻ `<ANSWER>` (Qwen)
- `extract_answer()` (`eval/metrics.py` dòng 46–52) chỉ lấy thẻ `<ANSWER>` **đầu tiên**.
- Trong 43 câu có lặp thẻ của Qwen, **42/43 câu** lặp lại y nguyên nội dung đáp án ở cả thẻ đầu và thẻ cuối; **chỉ 1 câu** khác nội dung sau chuẩn hóa (`bt_2979`, TriviaQA) và **0 câu làm đổi điểm EM** (`diff_em = 0`). Tuy nhiên đây vẫn là dấu hiệu model không ổn định định dạng khi sinh với `max_tokens = 1024`.

#### Ví dụ điển hình các dạng sai quy trình ASTUTE RAG trên Qwen
- **`SKIPPED_STEPS_ONLY_ANSWER` (`nq_val_2619`, 80 ký tự):** `<ANSWER> The 2010 film *The Karate Kid* takes place in Beijing, China. </ANSWER>` — hoàn toàn không có Step 1/2/3.
- **`ANSWER_BEFORE_STEPS` (`nq_val_1378`, 2,081 ký tự):** `<ANSWER>Ernest Rutherford</ANSWER>\n\n**Step 1: Consolidate Information**...` — đưa ra kết luận **trước**, sau đó mới viết lập luận hợp thức hóa ngược (*post-hoc rationalization*)!
- **`PARTIAL_STEPS` (`nq_val_2872`, 950 ký tự):** Xuất `<ANSWER> Gareth Barry </ANSWER>` rồi mới viết `### Consolidated Information:` (thiếu Step 2 Confidence và Step 3).
- **`NO_ANSWER_TAG_TRUNCATED` (`bioasq_2345`, 4,251 ký tự):** Bắt đầu đúng `### Step 1: Consolidate Information...`, nhưng chạm trần **`max_tokens = 1024`** trước khi kịp xuất `<ANSWER>` → `extract_answer` trả về nguyên bài phân tích ~4,251 ký tự làm đầu vào cho Judge và ép `EM = 0.0`.

### 3.4 Nguyên nhân gốc kỹ thuật khiến Qwen3-8B bỏ qua Step 1–2–3

1. **`ai_client/qwen_client.py` (dòng 84–100):** Chỉ truyền `messages: [{"role": "user", "content": prompt}]` mà **không tắt thinking mode** rõ ràng (hoặc không có system prompt ép format), đồng thời chỉ đọc `message.get("content") or ""` (bỏ qua trường `reasoning` / `reasoning_content` nếu server trả về). Khi Qwen3-8B suy luận trong luồng thinking (hoặc hiểu nhầm prompt có thẻ `<ANSWER>` là chỉ cần xuất thẻ `<ANSWER>`), toàn bộ bước tổng hợp bị biến mất khỏi `content`!
2. **Trần `max_output_tokens = 1024` (trong `run_wiki18_batch.py`):** Trên các câu y sinh dài (BioASQ), `1024` tokens không đủ để Qwen viết cả 3 bước consolidation + câu trả lời cuối → sinh ra 3 ca bị cắt cụt mất `<ANSWER>` (và tương tự có 4 ca `P_GEN` nghi cắt cụt). Lưu ý paper đặt `max_output_tokens = 1024` cho *short-form QA*; khi BioASQ bị dùng `ideal_answer` dài, giới hạn này bị vượt quá dễ dàng.

---

## 4. Kết luận tổng thể: Số liệu nào đáng tin, số liệu nào bị méo & Khuyến nghị

### 4.1 Mức độ tin cậy của từng kết luận hiện tại

| Kết luận | Mức độ tin cậy | Lý do |
| :--- | :---: | :--- |
| **Gemini ASTUTE RAG vượt trội No RAG, Standard RAG, Answer Refinement** | **CAO ✅** | 100% tuân thủ 3 bước ASTUTE, Standard RAG faithful 94.3%, vẫn thắng áp đảo `+0.193 EM / +0.167 Corr` trên 300q Short-form ngay cả sau khi khôi phục tối đa 13 câu over-refusal. |
| **Gemini Standard RAG over-refusal khiến `Δ(ASTUTE−StdRAG)` hơi cao** | **VỪA ⚠️** | Có 13 câu `A2` (`3.3%`, không phải 40 câu như hiểu nhầm từ `has_gold_chunk`). Mức điều chỉnh tối đa chỉ ~`0.03` điểm, không làm đổi thứ hạng. |
| **"Qwen3-8B kém ASTUTE RAG vì quy mô 8B tự làm nhiễm độc"** | **THẤP — CHƯA ĐỦ CƠ SỞ ❌** | **82.8%** (`331/400`) câu ASTUTE của Qwen **không hề hiển thị Step 1–2–3**, chỉ **5.5%** làm đúng thứ tự, đồng thời **15.5%** câu Standard RAG vi phạm prompt (`Faith < 0.5`). Mới chỉ xác nhận được **`P_GEN` của Qwen bị overconfident & dài gấp đôi Gemini** (`158` câu sinh bài khi `NoRAG` sai), chưa thể tách biệt lỗi thuật toán khỏi lỗi thực thi prompt! |
| **Tỷ lệ `EM` tổng thể 400q (gồm BioASQ)** | **BỊ MÉO ❌** | BioASQ kéo EM giảm ~25% tương đối (xem `wiki18_benchmarks/DATASET_AUDIT_REPORT.md`). |

### 4.2 Danh sách việc cần sửa trước khi chạy lại đánh giá công tâm

1. **[Ưu tiên 1 — Sửa Qwen client & cách chạy Qwen3-8B] (`ai_client/qwen_client.py`):**
   - Kiểm tra xem endpoint self-hosted có bật `thinking` mặc định không; ghi log cả `reasoning_content` (hoặc truyền tham số tắt thinking rõ ràng như `/no_think` hoặc `chat_template_kwargs: {"enable_thinking": false}` tùy backend vLLM/Ollama) để bảo đảm **Qwen thực thi và xuất đầy đủ Step 1 → Step 2 → Step 3 → `<ANSWER>`** giống hệt Gemini.
   - Bổ sung kiểm tra `finish_reason == "length"` trong response để phát hiện chính xác các ca bị cắt cụt do `max_tokens`.
2. **[Ưu tiên 2 — Chuẩn hóa `P_GEN` filter] (`generation/generation_client.py` dòng 130–140):**
   - Mở rộng `_is_unknown_internal_passage()` để lọc thêm các mẫu từ chối/meta-request ngắn (vd: `"To provide an accurate answer, I require the title..."`, `"Please provide the document..."`, `"Answer: I don't know..."`), tránh đưa rác từ chối vào `ASTUTE_P_ANS` với nhãn `Source: own memory`.
3. **[Ưu tiên 3 — Cân nhắc `max_output_tokens` khi BioASQ còn dùng `ideal_answer`]:**
   - Nếu chuyển BioASQ sang `exact_answer` short-form đúng paper, giữ `max_output_tokens = 1024` là hoàn toàn hợp lý. Nếu vẫn giữ `ideal_answer` dài, cần tăng `max_output_tokens` (ví dụ `2048`) riêng cho BioASQ hoặc tách báo cáo để tránh mất thẻ `</ANSWER>`.
4. **[Ưu tiên 4 — Báo cáo công bằng Standard RAG & Exact Match]:**
   - Báo cáo kèm **tỷ lệ tuân thủ grounding (`Faith ≥ 0.8` + `A1`)** và **tỷ lệ bỏ qua bước ASTUTE** như một bảng chẩn đoán bắt buộc cạnh bảng điểm chính.
   - Xem xét dùng **LLM Judge (`Correctness`)** làm thước đo phụ bắt buộc cho mọi câu ASTUTE vì ASTUTE RAG thường viết cả câu dài trong `<ANSWER>` (`22–31` từ ở 3 bộ Short-form).
   - Ở `eval/metrics.py`, với trường hợp hiếm có nhiều `<ANSWER>` tags, cân nhắc lấy **thẻ cuối cùng** (`re.findall(...)[-1]`) hoặc ghi cảnh báo kiểm tra thay vì âm thầm lấy thẻ đầu tiên.

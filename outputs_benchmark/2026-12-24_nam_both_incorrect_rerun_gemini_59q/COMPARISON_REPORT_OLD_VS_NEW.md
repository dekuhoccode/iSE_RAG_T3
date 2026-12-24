# Báo cáo So sánh Thí nghiệm đề xuất bởi Nam — Chạy lại tập `Both_Incorrect` (59 câu, `gemini-3.1-flash-lite`)

> **Thời điểm hoàn tất:** `2026-12-24 22:34:25`  
> **Nguồn benchmark cũ (giữ nguyên 100%, không ghi đè):** `outputs_benchmark\2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged\fullresult.json` (`SHA-256: baf70c57f46df394...`)  
> **Tiêu chí lọc tập câu chạy lại:** `no_rag.correctness < 0.8 AND standard_rag.correctness < 0.8` → **`59 / 400` câu** (`NQ`: 21 · `TriviaQA`: 4 · `BioASQ-Short`: 4 · `PopQA`: 30)  
> **Mô hình Generation:** `gemini-3.1-flash-lite` (`vertex_gcs`, `location=global`, `temperature=0.0`, `astute_t=1`)  
> **LLM Judge:** `gemini-3.8-flash` (`vertex_gcs`, giữ nguyên 100% `LLM_JUDGE_PROMPT`)  
> **Retrieval:** Tái sử dụng **100% top-5 chunks `Dense` (title-aware)** từ kết quả cũ (`0` retrieval drift).

---

## 1. Tổng hợp kết quả so sánh trên tập `Both_Incorrect` (Cũ vs Mới, `N = 59`)

| Phương pháp | Old EM | New EM | Δ EM | Old Corr (Avg) | New Corr (Avg) | Δ Corr | Old Corr ≥ 0.8 | New Corr ≥ 0.8 | Δ Câu đúng | Old Faith | New Faith | Old IDK | New IDK |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.034` | `0.119` | `+0.085` | `0.036` | `0.127` | **`+0.092`** | `0/59` (`0.0%`) | **`6/59` (`10.2%`)** | **`+6`** | `N/A` | `N/A` | `0/59` (`0.0%`) | `0/59` (`0.0%`) |
| **Standard RAG** | `0.017` | `0.085` | `+0.068` | `0.014` | `0.100` | **`+0.086`** | `0/59` (`0.0%`) | **`4/59` (`6.8%`)** | **`+4`** | `0.980` | `0.975` | `38/59` (`64.4%`) | `29/59` (`49.2%`) |
| **ASTUTE RAG** | `0.237` | `0.186` | `-0.051` | `0.212` | `0.192` | **`-0.020`** | `8/59` (`13.6%`) | **`8/59` (`13.6%`)** | **`+0`** | `0.486` | `0.512` | `2/59` (`3.4%`) | `6/59` (`10.2%`) |

### Chuyển đổi trạng thái từng câu (Old → New theo `Correctness ≥ 0.8`)

| Phương pháp | Sửa đúng mới (`Fixed +`) | Giữ đúng (`Kept`) | Làm hỏng (`Broken −`) | Vẫn sai (`Still Wrong`) | Lãi ròng (`Net`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `+6` | `0` | `-0` | `53` | **`+6`** |
| **Standard RAG** | `+4` | `0` | `-0` | `55` | **`+4`** |
| **ASTUTE RAG** | `+2` | `6` | `-2` | `49` | **`+0`** |

### Tác động ước lượng lên toàn bộ 400 câu (nếu ghép 59 câu mới vào 341 câu cũ giữ nguyên)

> *Lưu ý minh bạch:* Đây là **ước lượng cục bộ** (chỉ thay thế 59 câu `Both_Incorrect`, giữ nguyên 341 câu còn lại chưa chạy lại bằng prompt mới nên không phản ánh rủi ro thay đổi trên 341 câu cũ).

| Phương pháp | 400q Old EM | 400q Proj. EM | 400q Old Corr | 400q Proj. Corr | 400q Old Corr ≥ 0.8 | 400q Proj. Corr ≥ 0.8 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.667` | `0.680` | `0.761` | `0.775` | `298/400` (`74.5%`) | `304/400` (`76.0%`) |
| **Standard RAG** | `0.618` | `0.627` | `0.691` | `0.703` | `274/400` (`68.5%`) | `278/400` (`69.5%`) |
| **ASTUTE RAG** | `0.787` | `0.780` | `0.849` | `0.846` | `331/400` (`82.8%`) | `331/400` (`82.8%`) |

---

## 2. Chi tiết theo từng Dataset & theo điều kiện `has_gold_chunk`

| Dataset | N | Phương pháp | Old EM → New EM | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **NQ** | 21 | No RAG | `0.095` → `0.143` | `0.076` → `0.148` | `0/21` → **`2/21`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.000` → `0.095` | `0.014` → `0.071` | `0/21` → **`1/21`** | `0.990` → `0.976` | `12` → `10` |
|  |  | ASTUTE RAG | `0.333` → `0.238` | `0.281` → `0.219` | `4/21` → **`3/21`** | `0.350` → `0.340` | `0` → `0` |
| **TriviaQA** | 4 | No RAG | `0.000` → `0.250` | `0.000` → `0.250` | `0/4` → **`1/4`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.000` → `0.000` | `0.000` → `0.000` | `0/4` → **`0/4`** | `1.000` → `1.000` | `2` → `2` |
|  |  | ASTUTE RAG | `0.250` → `0.250` | `0.175` → `0.250` | `0/4` → **`1/4`** | `0.525` → `0.700` | `0` → `1` |
| **BioASQ-Short** | 4 | No RAG | `0.000` → `0.000` | `0.125` → `0.150` | `0/4` → **`0/4`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.000` → `0.250` | `0.000` → `0.725` | `0/4` → **`2/4`** | `1.000` → `1.000` | `4` → `1` |
|  |  | ASTUTE RAG | `0.250` → `0.250` | `0.425` → `0.425` | `1/4` → **`1/4`** | `0.463` → `0.450` | `0` → `0` |
| **PopQA** | 30 | No RAG | `0.000` → `0.100` | `0.000` → `0.093` | `0/30` → **`3/30`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.033` → `0.067` | `0.017` → `0.050` | `0/30` → **`1/30`** | `0.967` → `0.967` | `20` → `16` |
|  |  | ASTUTE RAG | `0.167` → `0.133` | `0.140` → `0.133` | `3/30` → **`3/30`** | `0.580` → `0.614` | `2` → `5` |

### Phân tầng theo `has_gold_chunk` (Có vs Không có chunk chứa đáp án trong Top-5)

| Nhóm `has_gold_chunk` | N | Phương pháp | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **CÓ Gold Chunk (`True`)** | 18 | No RAG | `0.000` → `0.056` | `0/18` → **`1/18`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.044` → `0.206` | `0/18` → **`2/18`** | `0.933` → `0.917` | `9` → `5` |
|  |  | ASTUTE RAG | `0.294` → `0.283` | `3/18` → **`4/18`** | `0.556` → `0.617` | `1` → `1` |
| **KHÔNG Gold Chunk (`False`)** | 41 | No RAG | `0.051` → `0.159` | `0/41` → **`5/41`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.000` → `0.054` | `0/41` → **`2/41`** | `1.000` → `1.000` | `29` → `24` |
|  |  | ASTUTE RAG | `0.176` → `0.151` | `5/41` → **`4/41`** | `0.456` → `0.465` | `1` → `5` |

---

## 3. Kiểm toán Grounding, Tỷ lệ IDK & Rủi ro Bịa đặt (Hallucination Audit)

| Phiên bản | Phương pháp | IDK / Từ chối | Trung thực (`Faith ≥ 0.8`) | Một phần (`0.5–0.8`) | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) | TB từ `<ANSWER>` | Có thẻ `<ANSWER>` | Cắt cụt |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Cũ (Baseline) | **No RAG** | `0` | `N/A` | `N/A` | `N/A` | `N/A` | `5.9` | `58/59` | `0` |
| Cũ (Baseline) | **Standard RAG** | `38` | `20` | `0` | `0` | `1` | `4.9` | `59/59` | `0` |
| Cũ (Baseline) | **ASTUTE RAG** | `2` | `19` | `12` | `5` | `21` | `45.0` | `59/59` | `0` |
| Mới (Prompt V2) | **No RAG** | `0` | `N/A` | `N/A` | `N/A` | `N/A` | `11.7` | `59/59` | `0` |
| Mới (Prompt V2) | **Standard RAG** | `29` | `28` | `1` | `0` | `1` | `16.1` | `59/59` | `0` |
| Mới (Prompt V2) | **ASTUTE RAG** | `6` | `17` | `10` | `4` | `22` | `33.0` | `59/59` | `0` |

- **Tuân thủ `ASTUTE RAG` (lượt mới):** `P_GEN` lọc IDK = `10/59` (`16.9%`) | `P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3` = **`59/59` (`100.0%`)**.

### Dịch chuyển Ma trận Xung đột trên 59 câu (từ `100% Both_Incorrect` cũ sang kết quả mới)

| Nhóm xung đột MỚI (`No RAG V2` vs `Standard RAG V2`, `Corr ≥ 0.8`) | Số câu | Tỷ trọng | ASTUTE (Mới) Đúng |
| :--- | :---: | :---: | :---: |
| `Both_Correct` | `0` | `0.0%` | `0` (`0.0%`) |
| `Only_RAG_Correct` | `4` | `6.8%` | `2` (`50.0%`) |
| `Only_NoRAG_Correct` | `6` | `10.2%` | `2` (`33.3%`) |
| `Both_Incorrect` | `49` | `83.1%` | `4` (`8.2%`) |

---

## 4. Chi tiết Thay đổi Prompt (Cũ vs Mới)

> **Bảo toàn mã nguồn lõi:** `generation/generation_client.py` được **giữ nguyên 100%** để không làm hỏng baseline và bộ kiểm thử hiện có; prompt mới được khai báo riêng trong `run_nam_both_incorrect_experiment.py` và lưu nguyên văn kèm SHA-256 trong `01_run_config_and_prompts.json`.

### 4.1 `No RAG` Prompt
- **Mục tiêu sửa:** Bổ sung chỉ thị suy nghĩ từng bước có kiểm chứng từ tri thức nội tại, cân nhắc thực thể/nghĩa phù hợp nhất nếu câu hỏi ngắn/mơ hồ, hạn chế mặc định `'I don't know'`, nhưng tuyệt đối không bịa đặt hoặc đoán bừa, và chỉ đặt đáp án ngắn gọn cuối cùng trong thẻ `<ANSWER>...</ANSWER>`.
- **Cũ (`SHA-256: 1a1ae46a9e61`):**
```text
Answer the following question concisely and accurately.
Place only the concise final answer between <ANSWER> and </ANSWER> tags.

Question: {question}
Response:
```
- **Mới (`SHA-256: 963f25685eac`):**
```text
Answer the following question accurately using your own internal knowledge.

Instructions:
* Think carefully step by step before answering: recall relevant facts from your internal knowledge, verify key details, and consider the most likely entity or interpretation if the question is brief or ambiguous.
* Make a genuine effort to provide a well-grounded answer based on what you reliably know, and avoid defaulting to 'I don't know' unless you genuinely have no reliable knowledge to support an answer.
* Do NOT fabricate, guess randomly, or invent unsupported facts. Only state 'I don't know' if you truly lack reliable internal knowledge about the question.
* After brief reasoning, place ONLY the concise, well-supported final answer inside a single <ANSWER> and </ANSWER> tag pair at the very end.

Question: {question}
Response:
```

### 4.2 `Standard RAG` Prompt
- **Mục tiêu sửa:** Giảm hiện tượng từ chối quá mức (*over-abstention* `'I don't know'` vốn chiếm `38/59 = 64.4%` ở lượt cũ) bằng cách yêu cầu đọc kỹ toàn bộ các đoạn ngữ cảnh và tổng hợp bằng chứng trực tiếp hoặc hàm ý rõ ràng (kể cả suy luận Yes/No có căn cứ), nhưng giữ nguyên ràng buộc chỉ dùng ngữ cảnh truy xuất, không dùng tri thức ngoài và không bịa đặt; chỉ trả `'I don't know'` khi ngữ cảnh thực sự không liên quan hoặc không có căn cứ nào.
- **Cũ đợt 19/12 (`nq/triviaqa/popqa`, `SHA-256: b7c2b43fed0d`):**
```text
Use the following context to answer the question concisely.
If the context does not contain the answer, say you do not know.
Place only the concise final answer between <ANSWER> and </ANSWER> tags.

Context:
{context}

Question: {question}
Response:
```
- **Cũ đợt 20/12 (`bioasq_short`, `generation_client.py`, `SHA-256: 893092996bf7`):**
```text
Use ONLY the following context to answer the question concisely. Do not use outside knowledge.
If the context does not contain enough information to answer the question, explicitly state 'I don't know'.
Place only the concise final answer between <ANSWER> and </ANSWER> tags.

Context:
{context}

Question: {question}
Response:
```
- **Mới (`SHA-256: c2900eb37f1c`):**
```text
Use ONLY the following context to answer the question accurately and concisely. Do not use outside knowledge or fabricate unsupported facts.

Instructions:
* Carefully examine all passages in the context and synthesize any direct or clearly implied evidence that helps answer the question.
* Avoid prematurely answering 'I don't know' when the context contains relevant clues or supports a well-grounded inference (including reasonable Yes/No conclusions supported by the passages).
* Keep your answer strictly grounded in the provided context; do NOT invent facts, names, or claims that are not supported by the passages.
* State 'I don't know' ONLY if the context is completely irrelevant or provides no usable basis at all to answer the question.
* Place only the concise, well-grounded final answer between <ANSWER> and </ANSWER> tags.

Context:
{context}

Question: {question}
Response:
```

### 4.3 `ASTUTE RAG` Prompt (`ASTUTE_P_GEN` & `ASTUTE_P_ANS`)
- **Giữ nguyên nguyên văn từ `generation/generation_client.py`** (`ASTUTE_P_GEN` SHA-256 `557c4fc12592`, `ASTUTE_P_ANS` SHA-256 `0cf75f009998`, `t=1`, `temp=0.0`, `maxOutputTokens=2048` cho `P_ANS`). Lưu ý nhỏ: 300 câu đợt 19/12 (`nq/triviaqa/popqa`) từng chạy bản `ASTUTE_P_ANS` chưa có dòng nhắc tường minh Step 1-2-3/IDK và dùng `maxOutputTokens=1024`; đợt chạy lại này thống nhất dùng bản chuẩn hiện hành trong `generation/generation_client.py` cho cả 59 câu.

---

## 5. Các ca thay đổi tiêu biểu (Case Studies)

### 5.1 `No RAG` — Sửa đúng mới (`+6`) / Làm hỏng (`-0`)
**Các câu sửa đúng mới (`Old Corr < 0.8` → `New Corr ≥ 0.8`):**
- **`nq:nq_val_3560`** (`gold=False`) — *where is most of the worlds gold held* | **GT:** `United States`  
  - Cũ: `In central bank reserves and private jewelry/investments.` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Most of the world's gold is held by private individuals (primarily in the form of jewelry, with India being a major holder) and by central banks (with the United States holding the` (`Corr=0.9`, `Faith=None`)
- **`nq:nq_val_1185`** (`gold=False`) — *who plays drew's boyfriend on the night shift* | **GT:** `Rick`  
  - Cũ: `Scott Wolf` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Luke Macfarlane` (`Corr=1.0`, `Faith=None`)
- **`triviaqa:sfq_11478`** (`gold=True`) — *In the British Army, which commissioned rank is indicated by a crown on each shoulder?* | **GT:** `Major`  
  - Cũ: `Colonel` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Major` (`Corr=1.0`, `Faith=None`)
- **`popqa:popqa_2875582`** (`gold=False`) — *Who was the screenwriter for The Double?* | **GT:** `Michael Brandt`  
  - Cũ: `Avi Korine and Richard Ayoade` (`Corr=0.0`, `Faith=None`)  
  - Mới: `The 2013 film directed by Richard Ayoade was written by Richard Ayoade and Avi Korine; the 2011 film directed by Michael Brandt was written by Michael Brandt and Derek Haas.` (`Corr=1.0`, `Faith=None`)
- **`popqa:popqa_5802763`** (`gold=False`) — *In what country is Springwood High School?* | **GT:** `United States of America`  
  - Cũ: `Australia` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Springwood High School is a name shared by multiple institutions located in different countries, including Australia (New South Wales), the United States (Alabama), and the United ` (`Corr=0.8`, `Faith=None`)
- **`popqa:popqa_442362`** (`gold=False`) — *Who was the director of Emma?* | **GT:** `Douglas McGrath`  
  - Cũ: `Autumn de Wilde` (`Corr=0.0`, `Faith=None`)  
  - Mới: `The 2020 film was directed by Autumn de Wilde, and the 1996 film was directed by Douglas McGrath.` (`Corr=1.0`, `Faith=None`)

### 5.2 `Standard RAG` — Sửa đúng mới (`+4`) / Làm hỏng (`-0`)
**Các câu sửa đúng mới (`Old Corr < 0.8` → `New Corr ≥ 0.8`):**
- **`nq:nq_val_2465`** (`gold=True`) — *who is the winner of bigg boss kannada season* | **GT:** `Chandan Shetty`  
  - Cũ: `I do not know.` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `The winners of the Bigg Boss Kannada seasons mentioned are: Season 2: Akul Balaji; Season 3: Shruthi; Season 5: Chandan Shetty.` (`Corr=0.8`, `Faith=1.0`)
- **`bioasq_short:bioasq13b_67dc41a618b1e36f2e000059`** (`gold=False`) — *Does loss of the tumour suppressor LKB1/STK11 contribute to cancer resistance?* | **GT:** `no`  
  - Cũ: `I don't know` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `The provided context does not state that the loss of LKB1/STK11 contributes to cancer resistance; rather, it indicates that LKB1 loss creates a metabolic vulnerability that can be ` (`Corr=1.0`, `Faith=1.0`)
- **`bioasq_short:bioasq13b_67faf34018b1e36f2e00010a`** (`gold=False`) — *Have high values of blood pressure, body mass index (BMI), and non-high-density lipoprotein (HDL) cholesterol been associated with increased dementia risk in late life?* | **GT:** `no`  
  - Cũ: `I don't know.` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `No. According to the provided text, low values of blood pressure, BMI, and non-HDL cholesterol have been associated with increased dementia risk in late life.` (`Corr=1.0`, `Faith=1.0`)
- **`popqa:popqa_5068265`** (`gold=True`) — *Who was the screenwriter for Manhattan?* | **GT:** `Edward Kitsis`  
  - Cũ: `I do not know.` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `The episode "Manhattan" of the television series "Once Upon a Time" was co-written by Edward Kitsis and Adam Horowitz.` (`Corr=1.0`, `Faith=1.0`)

### 5.3 `ASTUTE RAG` — Sửa đúng mới (`+2`) / Làm hỏng (`-2`)
**Các câu sửa đúng mới (`Old Corr < 0.8` → `New Corr ≥ 0.8`):**
- **`triviaqa:qg_736`** (`gold=True`) — *Who famously described England as “a nation of shopkeepers”?* | **GT:** `Adam Smith`  
  - Cũ: `While the phrase "a nation of shopkeepers" is most famously attributed to Napoleon Bonaparte, historical evidence suggests he likely did not originate it. The p` (`Corr=0.7`, `Faith=1.0`)  
  - Mới: `While the phrase is most famously attributed to Napoleon Bonaparte, it was first used in an offensive sense by the French revolutionary Bertrand Barère de Vieuzac in 1794, and in a` (`Corr=1.0`, `Faith=1.0`)
- **`popqa:popqa_4999128`** (`gold=True`) — *Who was the director of Little Man?* | **GT:** `Nicole Conn`  
  - Cũ: `The film *Little Man* (2006) was directed by Keenen Ivory Wayans.` (`Corr=0.0`, `Faith=0.0`)  
  - Mới: `The 2006 comedy film "Little Man" was directed by Keenen Ivory Wayans, while the documentary film "little man" was directed by Nicole Conn.` (`Corr=1.0`, `Faith=0.5`)
**Các câu bị làm hỏng (`Old Corr ≥ 0.8` → `New Corr < 0.8`):**
- **`nq:nq_val_1185`** — *who plays drew's boyfriend on the night shift* | **GT:** `Rick`  
  - Cũ: `Drew Alister's boyfriend (and later husband) on the television series *The Night Shift* is Rick Lincoln, who is played by actor Luke Macfarlane.` (`Corr=1.0`, `Faith=0.0`)  
  - Mới: `Luke Macfarlane` (`Corr=0.5`, `Faith=0.0`)
- **`popqa:popqa_5068265`** — *Who was the screenwriter for Manhattan?* | **GT:** `Edward Kitsis`  
  - Cũ: `The 1979 film *Manhattan* was written by Woody Allen and Marshall Brickman. The 2013 *Once Upon a Time* television episode titled "Manhattan" was written by Edw` (`Corr=1.0`, `Faith=0.5`)  
  - Mới: `The screenplay for the 1979 film *Manhattan* was written by Woody Allen and Marshall Brickman.` (`Corr=0.0`, `Faith=0.0`)

### 5.4 Các ca `Standard RAG` mới có dấu hiệu suy diễn/ảo giác sai (`Faith < 0.5, Corr < 0.8`)
- **`popqa:popqa_4086375`** — *Who was the screenwriter for Face to Face?* | **GT:** `Michael Rymer`  
  - Cũ: `David Williamson` (`Corr=0.0`, `Faith=0.0`)  
  - Mới: `David Williamson` (`Corr=0.0`, `Faith=0.0`)

---

## 6. Truy vết Vertex AI Batch Jobs, Lỗi & Điểm chưa chắc chắn

### 6.1 Vertex AI Batch Jobs đã thực thi
| Wave | Model | Requests | OK | Job Name |
| :--- | :--- | :---: | :---: | :--- |
| `wave1_gen` | `gemini-3.1-flash-lite` | `177` | `177` | `projects/392987605130/locations/global/batchPredictionJobs/1168884076979945472` |
| `wave2_astute_ans` | `gemini-3.1-flash-lite` | `59` | `59` | `projects/392987605130/locations/global/batchPredictionJobs/7562869647939207168` |
| `wave3_judge` | `gemini-3.8-flash` | `177` | `177` | `projects/392987605130/locations/global/batchPredictionJobs/3451083188149944320` |

### 6.2 Lỗi thực thi & Hạ tầng thiếu
- **Gemini (`gemini-3.1-flash-lite` + Judge `gemini-3.8-flash`):** `0` lỗi API/parse trong toàn bộ 3 Batch Jobs (`177 + 59 + 177 = 413` requests).
- **Nhánh Qwen (`qwen3:14b`):** Tại thời điểm chạy nhánh Gemini (`22:34`), `QWEN_BASE_URL` tạm trả `HTTP 404 Not Found`; ngay sau khi server Qwen bật lại, nhánh Qwen (**`96` câu `Both_Incorrect`**) đã được chạy hoàn tất và lưu tách riêng tại `outputs_benchmark/2026-12-24_nam_both_incorrect_rerun_qwen3-14b_96q/` (xem báo cáo gộp 2 mô hình tại `outputs_benchmark/2026-12-24_nam_both_incorrect_combined_report.md`).

### 6.3 Điểm chưa chắc chắn & Giả định phương pháp cần lưu ý
1. **Định nghĩa "đều sai" (`Correctness < 0.8` vs `EM == 0`):** Đã chọn tiêu chí chính của dự án là **`Correctness < 0.8`** → **`59` câu** (thay vì `EM == 0` → `81` câu), vì `25` câu chênh lệch giữa `EM == 0` và `Correctness < 0.8` là *false negative* của EM (ví dụ `'Shinzo Abe'` vs `'Prime Minister Shinzo Abe'`, `'HER2'` vs `'HER-2'`, vốn đã đúng ngữ nghĩa `Corr ≥ 0.8`). Ngược lại, có `3` câu (`nq::nq_val_2661, nq::nq_val_3127, popqa::popqa_2589947`) có `EM == 1.0` nhờ khớp chuỗi con nhưng `Correctness < 0.8` nên vẫn được đưa vào tập chạy lại.
2. **Nguồn benchmark nền chọn để lọc:** Chọn bản ghép 400 câu chính thức mới nhất trên nhánh `main` (`outputs_benchmark/2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged/fullresult.json`), thay vì thư mục thí nghiệm Oracle Gold 326 câu của Huân (`2026-12-21_14-02-25_huan_oracle_gold_vs_v2_326q`) hay lượt cũ `19 12 2026` (còn dùng `bioasq` cũ).
3. **Khác biệt nhỏ về cấu hình giữa lượt cũ và lượt mới:** Trong lượt Gemini cũ, `no_rag` và `standard_rag` để `temperature` mặc định của Vertex AI, còn lượt mới cố định `temperature = 0.0` cho cả 3 chế độ để đảm bảo khả năng tái lập và công bằng giữa `No RAG`, `Standard RAG` và `ASTUTE RAG`. Ngoài ra, 55 câu thuộc `nq/triviaqa/popqa` ở lượt 19/12 từng dùng `ASTUTE_P_ANS` phiên bản 19/12 (`maxOutputTokens=1024`), còn lượt chạy lại này dùng đồng nhất bản `ASTUTE_P_ANS` chuẩn hiện hành trong `generation/generation_client.py` (`maxOutputTokens=2048`).
4. **Phạm vi suy rộng (Selection Bias):** Vì chỉ chạy lại đúng 59 câu mà cả `No RAG` và `Standard RAG` đều sai trước đó, kết quả chưa đo được liệu prompt mới có làm tăng ảo giác hay làm hỏng câu nào trong 341 câu còn lại (nơi Standard RAG/No RAG cũ đã đúng hoặc trả IDK hợp lý) hay không. Nếu muốn kết luận trên toàn bộ 400 câu, cần chạy bổ sung kiểm chứng trên phần còn lại.
5. **Độ dao động nội tại của LLM Judge (`gemini-3.8-flash`) & Temporal Drift:** Các câu có câu hỏi mơ hồ (đặc biệt trên `PopQA` như *Emma*, *Manhattan*, *Brave*, *The Rescue*) hoặc mốc thời gian hậu-2018 (Wikipedia 2018) có thể vẫn bị chấm thấp dù mô hình nêu thông tin hợp lệ theo ngữ cảnh mở.

---

## 7. Danh mục tệp đầu ra

- `selected_questions_both_incorrect_59q.json` & `.csv`: Danh sách chi tiết 59 câu chạy lại (kèm kết quả cũ).
- `qwen_both_incorrect_questions_96q_reference.json`: Danh sách tham chiếu 96 câu `Both_Incorrect` của Qwen3-14B (chờ server Qwen online).
- `01_run_config_and_prompts.json`: Cấu hình đầy đủ, nguyên văn prompt cũ/mới + SHA-256, Batch Job IDs, kiểm toán token.
- `fullresult.json`: Full result gộp 3 phương pháp (tương thích 100% `eval/analyze_results.py`).
- `per_method/fullresult_no_rag.json`: Full result riêng cho **No RAG** (prompt mới + đối chiếu cũ).
- `per_method/fullresult_standard_rag.json`: Full result riêng cho **Standard RAG** (prompt mới + đối chiếu cũ).
- `per_method/fullresult_astute_rag.json`: Full result riêng cho **ASTUTE RAG** (chạy lại cùng đợt + đối chiếu cũ).
- `COMPARISON_REPORT_OLD_VS_NEW.md`: Báo cáo so sánh chi tiết (tệp này).
- `comparison_old_vs_new.xlsx`: Bảng Excel 5 sheets so sánh Old vs New.
- `basic_metrics.xlsx` & `analysis/`: Bộ metric chuẩn và phân tích xung đột/lỗi (`by_correctness_0.8/` & `by_exact_match/`).
- `batch_work/`: Toàn bộ JSONL input/output gốc và trạng thái 3 Vertex AI Batch Jobs.

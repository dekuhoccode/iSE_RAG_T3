# Báo cáo Rà soát Chất lượng Dataset (`wiki18_benchmarks`)

> **Mục tiêu:** Xác nhận độ tin cậy của 4 bộ dữ liệu `wiki18_benchmarks` (**NQ, TriviaQA, BioASQ, PopQA** — 400 câu hỏi) trước khi dùng để đánh giá công tâm phương pháp **ASTUTE RAG** theo bài báo *ASTUTE RAG: Overcoming Imperfect Retrieval Augmentation and Knowledge Conflicts for Large Language Models* (`paper/2025.acl-long.1476 (1).pdf`, Wang et al., ACL 2025).
>
> **Ngày rà soát:** 19/12/2026  
> **Phạm vi đối chiếu:** `wiki18_benchmarks/*/{dataset}_100.json`, `wiki18_benchmarks/*/corpus_100_md/*.md`, chỉ mục chunk `storage_wiki18/*/chunk.jsonl`, và kết quả thực nghiệm trong `output 19 12 2026/{gemini,qwen}/fullresult.json`.

---

## 1. Tóm tắt điều hành & Kết luận mức độ sẵn sàng

| Bộ dữ liệu | Số câu | Có nhãn `TargetDocIds` (L1) | Đáp án literal trong Target doc (L2) | Có đáp án quá dài (`min_words > 5`) | Mức độ phù hợp Exact Match | Kết luận sử dụng |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **NQ** | 100 | 70 / 100 | 70 / 70 (`100%`) | 0 / 100 (`0%`) | **Cao** (100% ≤ 5 từ) | **Đạt chuẩn đánh giá EM & Corr** *(lưu ý nhỏ: 3 alias ≤ 2 ký tự, 3 câu FP từ danh sách diễn viên/cụm)* |
| **TriviaQA** | 100 | 91 / 100 | 91 / 91 (`100%`) | 0 / 100 (`0%`) | **Cao** (92% ≤ 2 từ) | **Đạt chuẩn đánh giá EM & Corr** *(lưu ý nhỏ: trung bình 16.18 aliases/câu có alias nhiễu/emoji)* |
| **PopQA** | 100 | 65 / 100 | 65 / 65 (`100%`) | 0 / 100 (`0%`) | **Cao** (96% ≤ 2 từ) | **Đạt chuẩn đánh giá EM & Corr** *(lưu ý: 18 câu `hit=False` vẫn khớp chuỗi `has_gold_chunk=True` do tên nước/thực thể)* |
| **BioASQ** | 100 | 100 / 100 | **11 / 100 (`11%`)** | **98 / 100 (`98%`)** | **KHÔNG phù hợp EM** *(81% > 10 từ, max 192 từ)* | **CẢNH BÁO ĐỎ — Lệch định dạng so với Paper ACL 2025** *(chỉ dùng LLM Judge, KHÔNG trộn vào trung bình EM hoặc `has_gold_chunk`)* |
| **TỔNG (4 bộ)** | **400** | **326 / 400** | **237 / 326** | **98 / 400** | Hỗn hợp | **3 bộ Short-form (300 câu) ĐẠT CHUẨN; BioASQ cần tách riêng hoặc thay bằng `exact_answer` ngắn** |

### Ba phát hiện cốt lõi

1. **NQ, TriviaQA và PopQA (300 câu) phù hợp rất tốt với giao thức Short-form QA của Paper (Appendix B, tr. 17):** 100% câu hỏi đã gán nhãn `TargetDocIds` (226/300 câu) đều chứa nguyên văn đáp án/alias trong tài liệu đích (`L2 = 100%`), **không bị cắt đứt qua ranh giới chunk** (`L3 split = 0`), và **0/300 câu** có đáp án dài trên 5 từ.
2. **BioASQ (100 câu) vi phạm nghiêm trọng giả định Short-form QA của Paper:** Paper mô tả cả 4 bộ dữ liệu (bao gồm BioASQ) đều là *short-form QA* kèm danh sách biến thể đáp án để kiểm tra string containment. Tuy nhiên `wiki18_benchmarks/bioasq/bioasq_100.json` lại dùng trường `ideal_answer` dạng **đoạn văn y sinh dài** (TB `37.18` từ / `269.6` ký tự, trung vị `22.5` từ, tối đa `192` từ / `1,404` ký tự, TB chỉ `1.0` alias/câu). Hệ quả: **98/100 câu > 5 từ**, **81/100 câu > 10 từ**, **89/100 câu không thể khớp literal đáp án trong toàn bộ corpus** (dù `TargetDocIds` được gán đủ 100/100 và Dense Retrieval `hit@5 = 94%`), kéo **EM của mọi mô hình về ~0.00–0.01**.
3. **Nhiễu phụ nhưng cần ghi nhận trên 3 bộ Short-form:** Có **26 câu `hit=False` nhưng `has_gold_chunk=True`** (PopQA: 18, NQ: 5, TriviaQA: 3), trong đó **chỉ 3/26 câu** thực sự giúp Gemini Standard RAG trả lời đúng (`Corr ≥ 0.8`), phần lớn còn lại là tên thực thể phổ biến (vd: *Poland, Spain, America*) xuất hiện tình cờ trong chunk không liên quan. Ngoài ra, cơ chế containment của `calc_exact_match` tạo ra một số **EM False Positive** (đặc biệt do **aliases nhiễu** trong TriviaQA/PopQA và câu trả lời rào đón liệt kê nhiều ứng viên).

---

## 2. Kiểm chứng Golden Chunk — 5 tầng (L1 → L5)

Kiểm tra được thực hiện bằng chính logic chuẩn hóa của pipeline (`eval/metrics.py`: `normalize_text`, `calc_exact_match`, `schema.py`: `format_chunk_text_with_title`) trên 5 tầng từ dữ liệu gốc tới Top-5 Retrieval:

- **L1 (`TargetDocIds`):** Số câu hỏi có ít nhất 1 `TargetDocId` được gán nhãn / số file `.md` bị thiếu.
- **L2 (Full target `.md`):** Số câu có chuỗi đáp án/alias (sau chuẩn hóa, khớp ranh giới từ) xuất hiện trong ít nhất 1 file `.md` thuộc `TargetDocIds`.
- **L3 (Target chunk vs Any chunk trong `storage_wiki18/<ds>/chunk.jsonl`):** Kiểm tra xem việc chia chunk có làm đứt đáp án qua ranh giới chunk hay không.
- **L4 (Toàn bộ `corpus_100_md`):** Tổng số câu tìm thấy chuỗi đáp án/alias ở **bất kỳ** tài liệu nào trong corpus, tách riêng phần **chỉ nằm ở tài liệu ngoài `TargetDocIds`** (va chạm chuỗi hoặc câu chưa gán nhãn).
- **L5 (Top-5 Dense Retrieval trong `output 19 12 2026/gemini/fullresult.json`):** Ma trận `2×2` đối chiếu `retrieval.hit` (lấy trúng `TargetDocId`) vs `retrieval.has_gold_chunk` (khớp literal chuỗi đáp án trong top-5 chunk).

### 2.1 Bảng tổng hợp 5 tầng hiện diện đáp án

| Dataset | Số docs (`.md`) | Số chunks (`chunk.jsonl`) | L1: Có `TargetDocIds` *(TB docs/câu)* | L1: Chưa gán nhãn | L1: Thiếu file | L2: Đáp án trong Target `.md` | L3: Trong Target chunk *(đứt chunk)* | L3/L4: Có ở bất kỳ doc/chunk nào | L4: CHỈ ở doc ngoài `TargetDocIds` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** | 2,025 | 2,025 | **70** *(2.47, min 1, max 8)* | 30 | 0 | **70** (`100%`) | **70** *(0)* | 89 | 19 |
| **TriviaQA** | 2,008 | 2,008 | **91** *(6.23, min 1, max 20)* | 9 | 0 | **91** (`100%`) | **91** *(0)* | 98 | 7 |
| **BioASQ** | 1,014 | 2,666 | **100** *(5.57, min 1, max 41)* | 0 | 0 | **11** (`11%`) | **11** *(0)* | 11 | 0 |
| **PopQA** | 2,026 | 2,032 | **65** *(2.49, min 1, max 14)* | 35 | 0 | **65** (`100%`) | **65** *(0)* | 91 | 26 |
| **TỔNG** | **7,073** | **8,731** | **326** | **74** | **0** | **237** | **237** *(0)* | **289** | **52** |

> **Ghi chú đối chiếu:**
> - Toàn bộ 7,073 file `.md` được load đủ (`0` file thiếu). Việc chia chunk trong `storage_wiki18` **không làm mất bất kỳ đáp án nào** (`L2 == L3_target` trên cả 4 bộ, `split = 0`).
> - Trên `RetrievedDocIds` được lưu sẵn trong file `*_100.json` (tập tham chiếu từ bước chuẩn bị data, không phải kết quả Dense Retrieval của `output 19 12 2026`), số câu có chứa đáp án lần lượt là: NQ `60`, TriviaQA `89`, BioASQ `11`, PopQA `51` (không có câu nào rỗng).
> - Tỷ lệ câu **chưa có `TargetDocIds`** (`NQ 30%`, `TriviaQA 9%`, `PopQA 35%`) thực chất mô phỏng các câu hỏi **0% retrieval precision tự nhiên** (trùng hướng với **Fig. 2** của paper ASTUTE RAG: `NQ 34%`, `TriviaQA 18%`, `PopQA 50%` — được giữ lại chủ đích trong `prepare_astute_rag_datasets.py` dòng 13 & 55–61 để kiểm thử kịch bản truy xuất kém/thất bại).

### 2.2 Ma trận `2×2` ở Top-5 Dense Retrieval (L5 — `output 19 12 2026`)

| Dataset | `hit=True, gold=True` *(Truy xuất & khớp chuỗi chuẩn)* | `hit=True, gold=False` *(Trúng tài liệu đích nhưng KHÔNG khớp chuỗi)* | `hit=False, gold=True` *(Trượt nhãn đích nhưng khớp chuỗi ngoài)* | `hit=False, gold=False` *(Không có golden chunk)* |
| :--- | :---: | :---: | :---: | :---: |
| **NQ** | 64 | 0 | 5 *(1 có nhãn + 4 chưa nhãn)* | 31 |
| **TriviaQA** | 90 | 0 | 3 *(0 có nhãn + 3 chưa nhãn)* | 7 |
| **BioASQ** | 8 | **86** | 0 | 6 |
| **PopQA** | 58 | 0 | 18 *(2 có nhãn + 16 chưa nhãn)* | 24 |
| **TỔNG (400q)** | **220 (`55.0%`)** | **86 (`21.5%`)** | **26 (`6.5%`)** | **68 (`17.0%`)** |

#### Giải mã 2 ô bất thường trên Ma trận L5
1. **`hit=True, gold=False` = 86 câu (100% nằm ở BioASQ):** Dense Retriever thực sự đã lấy được bài báo PubMed đúng nhãn `TargetDocIds` ở **94/100 câu BioASQ**, nhưng vì đáp án chuẩn là **cả đoạn văn dài** (vd: `"The surgical resection is a treatment of choice for gastrointestinal stromal tumor..."`), `calc_exact_match` không bao giờ tìm thấy chuỗi đó nguyên văn trong chunk. Do đó `has_gold_chunk = False` ở **92/100 câu BioASQ** — **đây là False Negative của phép đo `has_gold_chunk`**, không phải lỗi retrieval!
2. **`hit=False, gold=True` = 26 câu (PopQA 18, NQ 5, TriviaQA 3):** Không có câu nào chỉ khớp bằng alias siêu ngắn `≤ 2` ký tự (`ONLY_short<=2 = 0`), mà đa số khớp bằng chính `Value` (21/26 câu). Tuy nhiên khi kiểm chứng thực nghiệm bằng Gemini Standard RAG (`Corr ≥ 0.8`), **chỉ 3/26 câu** có ngữ cảnh thực sự đủ để trả lời đúng:
   - NQ: `1/5` câu (`Corr ≥ 0.8`). Ví dụ sai lệch (tình cờ trùng chuỗi): `nq_val_1839` (*"premier league players to score 5 goals in one game"* — GT: `Alan Shearer`, Gemini StdRAG: `"I do not know."`, `Corr=0.0`); `nq_val_1139` (*"who won the most mvp awards in the nba"* — GT: `Kareem Abdul-Jabbar`, `Corr=0.0`); `nq_val_3108` (`GT: species`, Gemini StdRAG: `"biomes"`, `Corr=0.0`).
   - TriviaQA: `1/3` câu (`Corr ≥ 0.8`), ca đúng là `jp_4251` (*"In what city would you find Yale University?"* — GT: `New Haven`, tìm thấy gián tiếp trong doc về Brown/trường khác → StdRAG đúng `1.0`). Ca trùng tình cờ: `bb_5000` (*"Go West..."* — GT: `America`, StdRAG `"I do not know."`, `Corr=0.0`).
   - PopQA: `1/18` câu (`Corr ≥ 0.8`), ca đúng là `popqa_4402885` (`Wilcza Jama, Sokółka County` → `Poland`, `Corr=1.0`). 17/18 câu còn lại chỉ trùng tên quốc gia/từ khóa (vd: `popqa_3856137` — `Gimenells i el Pla de la Font` → `Spain` xuất hiện trong doc khác không nói về thị trấn này → StdRAG `"I do not know."`, `Corr=0.0`).

### 2.3 Ví dụ L4 — Đáp án CHỈ nằm ở tài liệu ngoài `TargetDocIds` (va chạm ngẫu nhiên)

| Dataset | `question_id` | Có nhãn? | Câu hỏi | Đáp án (GT) | Tài liệu khớp tình cờ |
| :--- | :--- | :---: | :--- | :--- | :--- |
| NQ | `nq_val_2233` | Không | *how many seasons of ray donovan has there been* | `5` | `doc0010` (*The Karate Kid (2010 film)*) |
| NQ | `nq_val_3016` | Không | *the grand tour season 2 episode 2 celebrity guests* | `Brian Wilson` | `doc0183` (*Barenaked Ladies*) |
| TriviaQA | `qb_3065` | Không | *What is the International Vehicle Registration for Cambodia?* | `K` | `doc0352` (*Titus Andronicus*) |
| TriviaQA | `jp_4251` | Không | *In what city would you find Yale University?* | `New Haven` | `doc0578` (*Brown University*) |
| PopQA | `popqa_1652383` | Không | *What genre is Holiday?* | `punk rock` | `doc0034` (*MTV: TRL Christmas*) |

---

## 3. Phân tích độ dài đáp án & Độ phù hợp với Exact Match (`calc_exact_match`)

Trong `eval/metrics.py`, một dự đoán được chấm `EM = 1` nếu `norm_pred == norm_ans` hoặc chứa trọn cụm từ `norm_ans` theo ranh giới từ (`(?:^|\s)norm_ans(?:$|\s)`) với `Value` hoặc bất kỳ `alias` nào. Vì vậy, **câu có `min_words` (alias ngắn nhất) càng dài càng bất khả thi cho EM**, còn **câu có alias `≤ 2` ký tự hoặc alias nhiễu càng dễ bị chấm đúng oan (False Positive)**.

### 3.1 Phân bố độ dài đáp án theo `Value` và `min_words` (candidate ngắn nhất)

| Dataset | TB từ (`Value`) | Trung vị | P90 | Max từ (`Value`) | TB ký tự (`Value`) | Max ký tự | TB số Aliases | Phân bố theo `min_words`: `1–2` | `3–5` | `6–10` | `11–20` | `>20` | Có dấu câu hết câu (`. ? ! ;`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **NQ** | 2.28 | 2.0 | 4 | 5 | 14.1 | 32 | 2.00 | 75 | 25 | 0 | 0 | 0 | 3 |
| **TriviaQA** | 1.67 | 1.0 | 3 | 5 | 10.1 | 30 | **16.18** | 92 | 8 | 0 | 0 | 0 | 2 |
| **BioASQ** | **37.18** | **22.5** | **86** | **192** | **269.6** | **1,404** | 1.00 | 0 | 2 | **17** | **28** | **53** | **90** |
| **PopQA** | 1.90 | 2.0 | 3 | 4 | 12.2 | 24 | 3.66 | 96 | 4 | 0 | 0 | 0 | 3 |
| **TỔNG** | — | — | — | — | — | — | — | **263** | **39** | **17** | **28** | **53** | **98** |

Phân bố theo `val_words` (chỉ tính `Answer.Value`, không xét alias ngắn hơn):
- **NQ:** `1–2 từ`: 64, `3–5 từ`: 36 (`0` câu > 5 từ).
- **TriviaQA:** `1–2 từ`: 86, `3–5 từ`: 14 (`0` câu > 5 từ).
- **PopQA:** `1–2 từ`: 89, `3–5 từ`: 11 (`0` câu > 5 từ).
- **BioASQ:** `3–5 từ`: 2, `6–10 từ`: 17, `11–20 từ`: 28, `>20 từ`: 53 (**98 câu > 5 từ**, **81 câu > 10 từ**).

### 3.2 Các nhóm câu hỏi có rủi ro cao với Exact Match

| Dataset | Quá dài (`min_words > 5`) | Rất dài (`min_words > 10`) | Cụm biên giới (`min_words` 4–5 từ) | Alias siêu ngắn (`≤ 2` ký tự) |
| :--- | :---: | :---: | :---: | :---: |
| **NQ** | 0 | 0 | 8 | 3 |
| **TriviaQA** | 0 | 0 | 2 | 9 |
| **BioASQ** | **98** | **81** | 2 *(list gene)* | 0 |
| **PopQA** | 0 | 0 | 0 | 9 |
| **TỔNG** | **98** | **81** | **12** | **21** |

- **Ví dụ đáp án quá dài không phù hợp EM (BioASQ):**
  - `bioasq_934`: `"The surgical resection is a treatment of choice for gastrointestinal stromal tumor..."` (trả lời đúng ý vẫn `EM = 0.0`, `Corr = 1.0`).
  - `bioasq_209`: `"MLN4924 is an investigational small molecule inhibitor of NEDD8-activating enzyme (NAE)..."` (Standard RAG trả lời đúng `"NEDD8-activating enzyme (NAE)"` nhưng `EM = 0.0`, `Corr = 1.0`).
  - Ngay cả 2 câu duy nhất của BioASQ có `min_words = 5` cũng là **danh sách nhiều gene/protein** (`bioasq_2058`: `"PCSK9\nAPOB\nANGPTL3\nANGPTL4\nMTP"`; `bioasq_763`: `"ARB1, ARB2, TAK1, p38, TRalpha1"`).
- **Ví dụ cụm biên giới `4–5` từ trên NQ & TriviaQA:**
  - `nq_val_914`: `"any time after the auction"` | `nq_val_379`: `"just after the Super Bowl"` | `nq_val_1718`: `"Keeley Clare Julia Hawes"`.
  - `bt_3054`: `"Third Party Fire and Theft"` | `qw_8045`: `"Who Wants To Be a Millionaire?"`.
- **Ví dụ alias siêu ngắn `≤ 2` ký tự & emoji:**
  - NQ: `nq_val_2233` (`"5"`), `nq_val_2232` (`"7"`), `nq_val_130` (`"45%"` → chuẩn hóa thành `"45"`).
  - TriviaQA: `bb_7976` (`"E"`, kèm ký tự Unicode `'⒠'`, `'ｅ'`, `'🄔'`, `'🅴'`), `qb_3065` (`"K"`), `sfq_24078` (`"Rats"` kèm alias `'🐀'`), `odql_13214` (`"Violin"` kèm alias `'🎻'`).
  - PopQA: mã quốc gia ISO 2 chữ cái (`"pl"` cho Poland, `"es"` cho Spain, `"us"` cho United States).

### 3.3 Kiểm chứng thực nghiệm: EM False Negative & EM False Positive trong `fullresult.json`

Đếm trên toàn bộ **1,600 lượt dự đoán/mô hình** (`400 câu × 4 chế độ` — tương ứng `400 lượt/dataset/mô hình`):

| Dataset | EM False Negative (`EM=0, Corr≥0.8`) — Gemini | EM False Negative — Qwen | EM False Positive (`EM=1, Corr<0.5`) — Gemini | EM False Positive — Qwen |
| :--- | :---: | :---: | :---: | :---: |
| **NQ** *(400 lượt)* | 52 (`13.0%`) | 51 (`12.8%`) | 6 (`1.5%`) | 6 (`1.5%`) |
| **TriviaQA** *(400 lượt)* | 12 (`3.0%`) | 13 (`3.3%`) | 1 (`0.3%`) | 4 (`1.0%`) |
| **BioASQ** *(400 lượt)* | **306 (`76.5%`)** | **246 (`61.5%`)** | 0 (`0.0%`) | 0 (`0.0%`) |
| **PopQA** *(400 lượt)* | 12 (`3.0%`) | 12 (`3.0%`) | 6 (`1.5%`) | 3 (`0.8%`) |
| **TỔNG (1,600 lượt)** | **382** *(306 ở BioASQ!)* | **322** *(246 ở BioASQ!)* | **13 (`0.8%`)** | **13 (`0.8%`)** |

#### Các dạng EM False Positive thực tế (chấm đúng oan vì `calc_exact_match` + aliases)
1. **Alias chứa tên thực thể liên quan nhưng SAI đáp án (TriviaQA/NQ/PopQA):**
   - `sfq_24980` (TriviaQA, Qwen No RAG): GT = `"VICTORIA"`, aliases có `"A Vancouver Island"`, model đoán `"Vancouver"` → `EM = 1.0`, nhưng Judge chấm **`Corr = 0.0`**.
   - `wh_1274` (TriviaQA, Qwen ASTUTE): GT = `"LADY BRACKNELL"`, aliases lại trộn cả `"Ernest Worthing"`, `"The Importance of Being Earnest"`, model đoán `"Algernon Moncrieff"` → `EM = 1.0`, `Corr = 0.0`.
   - `nq_val_2661` (NQ, Gemini No RAG): GT = `"Ariel Winter as Sara Lavrof"`, aliases là nhiều diễn viên khác → model liệt kê đúng 1 phần/tên khác vẫn bị chấm `EM = 1.0` trong khi `Corr = 0.1–0.4`.
   - `popqa_1503852` (PopQA, Gemini AR/ASTUTE): GT = `"Rick Rubin"`, aliases chứa `"Tom Petty"` (nghệ sĩ của album *Echo*, không phải producer theo nghĩa câu hỏi khác) → trả lời rào đón vẫn `EM = 1.0`, `Corr = 0.3–0.4`.
2. **Câu trả lời dài rào đón/phủ nhận nhưng vô tình nhắc tới từ khóa đúng:**
   - `sfq_15448` (TriviaQA, Gemini ASTUTE): GT = `"75"`; model viết giải thích rằng Anh đã đổi luật và *không còn miễn phí phổ quát ở tuổi 75* → nhắc tới `"75"` nên `EM = 1.0`, nhưng Judge chấm **`Corr = 0.3`**.
   - `popqa_2589947` (PopQA, Gemini ASTUTE): model nói *"There is no single composer of string quartets..."* nhưng liệt kê tên Arnold Schoenberg → `EM = 1.0`, `Corr = 0.4`.
   - `nq_val_1126` (NQ, Gemini ASTUTE): model nói *"There is no single 'poorest' county..."* nhưng nhắc tới `"Union"` → `EM = 1.0`, `Corr = 0.4`.

#### Các dạng EM False Negative thực tế trên 3 bộ Short-form (76 ca Gemini, 76 ca Qwen)
- NQ chiếm tỷ trọng lớn nhất (~13% lượt dự đoán), chủ yếu do đáp án chuẩn là **cách diễn đạt tương đương khác chuỗi**:
  - `nq_val_456`: GT = `"the arms of Ireland"` vs Pred = `"The harp is the official national emblem of Ireland..."` (`EM = 0.0`, `Corr = 0.9–1.0`).
  - `nq_val_1003`: GT = `"May 5, 1992"` vs Pred = `"Twenty-Seventh Amendment... May 1992"` (`EM = 0.0`, `Corr = 0.9`).
  - `sfq_23460`: GT = `"Doncaster/Sheffield"` vs Pred = `"Doncaster or Sheffield"` (`EM = 0.0`, `Corr = 1.0`).
  - `popqa_5407426`: GT = `"Catholic Church"` vs Pred = `"Roman Catholic"` (`EM = 0.0`, `Corr = 1.0`).

---

## 4. Phân tích định lượng độ ảnh hưởng của Data đến đầu ra đánh giá

### 4.1 Ảnh hưởng của BioASQ lên điểm trung bình Overall (400 câu vs 300 câu Short-form)

| Tập đánh giá | Mô hình | No RAG (EM / Corr) | Standard RAG (EM / Corr) | Answer Refinement (EM / Corr) | ASTUTE RAG (EM / Corr) | Δ EM (ASTUTE − StdRAG) | Δ Corr (ASTUTE − StdRAG) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **All 400q** *(gồm BioASQ)* | **Gemini** | `0.515` / `0.754` | `0.430` / `0.663` | `0.542` / `0.809` | **`0.603`** / **`0.838`** | `+0.173` | `+0.175` |
| **Short-form 300q** *(NQ+TQA+PopQA)* | **Gemini** | `0.687` / `0.756` | `0.570` / `0.625` | `0.723` / `0.791` | **`0.800`** / **`0.830`** | **`+0.230`** | **`+0.205`** |
| **BioASQ 100q** *(đoạn văn dài)* | **Gemini** | `0.000` / `0.750` | `0.010` / `0.776` | `0.000` / **`0.865`** | `0.010` / `0.863` | `0.000` | `+0.087` |
| **All 400q** *(gồm BioASQ)* | **Qwen** | `0.273` / `0.448` | **`0.450`** / **`0.706`** | `0.443` / `0.695` | `0.443` / `0.633` | `-0.007` | `-0.073` |
| **Short-form 300q** *(NQ+TQA+PopQA)* | **Qwen** | `0.357` / `0.400` | **`0.600`** / **`0.676`** | `0.587` / `0.667` | `0.590` / `0.621` | `-0.010` | `-0.055` |
| **BioASQ 100q** *(đoạn văn dài)* | **Qwen** | `0.020` / `0.593` | `0.000` / **`0.796`** | `0.010` / `0.780` | `0.000` / `0.670` | `0.000` | `-0.126` |

> **Kết luận quan trọng:**
> 1. **BioASQ làm tụt điểm EM Overall giả tạo tới `−25%` tương đối:** Gemini ASTUTE RAG bị dìm từ **`0.800` (300 câu Short-form)** xuống **`0.603` (400 câu)**; Qwen Standard RAG bị dìm từ **`0.600`** xuống **`0.450`**.
> 2. **BioASQ làm suy giảm chênh lệch EM giữa ASTUTE và Standard RAG trên Gemini:** Từ **`+0.230`** (300q) xuống chỉ còn **`+0.173`** (400q) do BioASQ đóng góp `+0.000` EM.
> 3. **Tuy nhiên, kết luận xếp hạng tổng thể KHÔNG đổi trên `Correctness`:** Trên cả 300q Short-form lẫn 400q, Gemini ASTUTE vẫn thắng rất rõ (`+0.205` Corr trên 300q), còn Qwen vẫn kém hơn Standard RAG (`−0.055` Corr trên 300q và `−0.126` Corr trên BioASQ).

### 4.2 Ảnh hưởng của `has_gold_chunk` bị méo (BioASQ) lên phân tích tách nhóm & Error Taxonomy

Khi tách nhóm theo `has_gold_chunk` (dựa trên string match literal), **86 câu BioASQ có `hit=True`** bị ném nhầm sang nhóm **`has_gold_chunk = False`**, làm **phóng đại nhân tạo hiệu năng của nhóm "không có gold chunk"**:

| Nhóm đánh giá | Gemini — `has_gold_False` (`n`) | Gemini — StdRAG Corr / ASTUTE Corr | Gemini — `hit_False` (`n`) | Gemini — StdRAG Corr / ASTUTE Corr |
| :--- | :---: | :---: | :---: | :---: |
| **All 400q** *(méo do BioASQ)* | 154 | **`0.506`** / `0.703` | 94 | **`0.128`** / `0.542` |
| **Short-form 300q** *(sạch)* | 62 | `0.135` / `0.473` | 88 | `0.137` / `0.541` |
| **BioASQ 100q** | 92 | **`0.757`** / `0.858` | 6 | **`0.000`** / `0.550` |

*Hệ quả trên **Error Taxonomy** khi đổi tiêu chí từ `has_gold_chunk` sang `retrieval.hit` (thực chất là sửa lỗi phân loại cho 86 câu BioASQ):*

| Bảng phân loại lỗi | `ERR_01` (Theo `has_gold_chunk`) | `ERR_01` (Theo `retrieval.hit`) | `ERR_04` (Theo `has_gold_chunk`) | `ERR_04` (Theo `retrieval.hit`) | Dịch chuyển riêng tại BioASQ |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Gemini (`EM == 0`)** | 12 | **17** (`+5`) | 46 | **41** (`−5`) | `ERR_01: 2→13`, `ERR_04: 15→4` |
| **Gemini (`Corr < 0.8`)** | 14 | 14 (`0`) | 45 | 45 (`0`) | `ERR_01: 0→7`, `ERR_04: 11→4` *(phần lệch bù trừ với nhóm khác)* |
| **Qwen (`EM == 0`)** | 36 | **62** (`+26`) | 84 | **58** (`−26`) | `ERR_01: 3→39`, `ERR_04: 41→5` |
| **Qwen (`Corr < 0.8`)** | 34 | **37** (`+3`) | 64 | **61** (`−3`) | `ERR_01: 1→17`, `ERR_04: 20→4` |

> **Ý nghĩa:** Trong `BIEN_BAN_CHI_TIET_19_12_2026.md` cũ, kết luận *"45/73 lỗi ngữ nghĩa của Gemini là bất khả kháng (`ERR_04`)"* và *"Qwen có 41 lỗi `ERR_04` ở BioASQ theo EM"* bị **phóng đại mạnh ở BioASQ** vì 86/94 câu đã truy xuất trúng tài liệu đích nhưng bị gắn cờ `has_gold_chunk = False`.

### 4.3 Ảnh hưởng của 74 câu chưa gán nhãn (`TargetDocIds == []`)

Trên 300 câu Short-form:
- **226 câu có `TargetDocIds`:** Gemini StdRAG đạt `EM = 0.735 / Corr = 0.790`, ASTUTE đạt **`EM = 0.898 / Corr = 0.934`**.
- **74 câu không có `TargetDocIds` (`NQ 30, TQA 9, PopQA 35`):** Gemini StdRAG tụt xuống `EM = 0.068 / Corr = 0.122`, trong khi ASTUTE vẫn đạt **`EM = 0.500 / Corr = 0.511`** (lãi `+0.389` Corr nhờ trí nhớ nội tại!).
- Như vậy **74 câu không có golden doc KHÔNG phải bug hỏng dataset**, mà đóng vai trò đúng như các ca *0% retrieval precision* của Fig. 2 trong paper — chính nhóm này giúp kiểm nghiệm năng lực kháng nhiễu / bù đắp của ASTUTE RAG. Tuy nhiên khi báo cáo Retrieval (`Hit@5`, `Recall@5`), bắt buộc phải báo cáo **song song cả `All` lẫn `Labeled`** (hiện tại `shared_retrieval_summary.json` đã làm đúng điều này).

---

## 5. Khuyến nghị xử lý để đánh giá công tâm theo Paper ACL 2025

1. **[Ưu tiên cao] Xử lý BioASQ:**
   - **Phương án chuẩn nhất theo paper:** Tái tạo `bioasq_100.json` từ trường **`exact_answer`** (short-form: factoid/list/yes-no) thay vì `ideal_answer` dạng đoạn văn dài, để cả 4 bộ cùng phù hợp với string-containment EM như Appendix B.
   - **Phương án nhanh (không chạy lại data):** Khi báo cáo **Exact Match** và so sánh trực tiếp với Paper, chỉ tính trung bình trên **3 bộ Short-form (300 câu: NQ, TriviaQA, PopQA)**; báo cáo **BioASQ (100 câu) tách riêng bằng `Correctness` (LLM Judge)** hoặc F1/ROUGE, tuyệt đối không gộp EM BioASQ vào Overall.
2. **[Ưu tiên cao] Không dùng `has_gold_chunk` literal cho BioASQ:** Trong `eval/analyze_results.py`, phân biệt rõ `retrieval.hit` (có tài liệu đích trong top-5) vs `has_gold_chunk` (khớp chuỗi literal). Với BioASQ (nếu vẫn giữ `ideal_answer`), dùng `retrieval.hit` hoặc LLM-checked evidence thay vì string match.
3. **[Ưu tiên trung bình] Làm sạch `Aliases` nhiễu & kiểm soát câu trả lời rào đón:**
   - Trong TriviaQA, loại bỏ các alias dạng emoji (`🐀`, `🎻`) hoặc ký tự Unicode hình vuông (`🄔`, `🅴`), và rà soát các alias chứa thực thể khác đáp án chuẩn (`wh_1274`, `sfq_24980`, `nq_val_2661`, `popqa_1503852`).
   - Giữ **LLM Judge (`Correctness`)** chạy song song với `EM` (hiện tỷ lệ EM False Positive thấp ~`0.8%`, nhưng EM False Negative trên NQ là ~`13%`, nên báo cáo cả hai chỉ số giúp đánh giá công bằng nhất).
4. **[Lưu ý khi diễn giải PopQA/NQ]:** Trong 26 câu `hit=False, gold=True`, 23/26 câu chỉ trùng chuỗi ngẫu nhiên (không giúp StdRAG trả lời được). Khi phân tích "khi có bằng chứng thật trong top-5", nên tham chiếu `hit=True` (306/400 câu) kết hợp kiểm tra ngữ nghĩa thay vì chỉ tin cờ `has_gold_chunk`.

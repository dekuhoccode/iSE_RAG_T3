# Báo cáo Chạy bổ sung 33 câu thiếu (`EM == 0 Both_Incorrect`) — Qwen (`qwen3:14b`)

> **Thời điểm hoàn tất:** `2026-12-25 13:08:10`  
> **File danh sách đối chiếu:** `C:\Users\drago\Downloads\missing_33_em_both_incorrect_questions.txt` (`SHA-256: 0b1073fb76014a3e...`)  
> **Lượt chạy Qwen trước (giữ nguyên 100%):** `outputs_benchmark\2026-12-24_nam_both_incorrect_rerun_qwen3-14b_96q\fullresult.json` (`96` câu `Corr < 0.8`)  
> **Nguồn baseline Qwen 400q (giữ nguyên 100%):** `outputs_benchmark\2026-12-20_23-14-44_qwen3-14b_400q_temp0\fullresult.json`  
> **Mô hình Generation:** `qwen3:14b` (`endpoint=https://unpleased-drift-poking.ngrok-free.dev/v1`, `temperature=0.0`, `astute_t=1`, Prompt V2 giống hệt lượt 96q)  
> **LLM Judge:** `gemini-3.8-flash` (`vertex_gcs`, cùng `LLM_JUDGE_PROMPT`, Job `projects/392987605130/locations/global/batchPredictionJobs/1633907126785015808`)  
> **Retrieval:** Tái sử dụng **100% top-5 chunks `Dense` (title-aware)** từ baseline cũ (`0` retrieval drift).

---

## 1. Kết quả đối chiếu danh sách câu hỏi

- Tổng số ID trong `missing_33_em_both_incorrect_questions.txt`: **`33`** (`NQ: 17` · `BioASQ-Short: 13` · `TriviaQA: 2` · `PopQA: 1`).
- Tìm thấy trong baseline Qwen 400q: **`33/33`** (`0` thiếu).
- Đã chạy trong lượt 96q trước: **`0`** → **Cần chạy bổ sung: `33` câu** (`100%` khớp `EM_Both_Incorrect_125 − Rerun_96q = 125 − 92 = 33`).
- Ghi nhận đặc thù của 33 câu này ở lượt cũ: cả 33 câu đều có `old no_rag.em == 0` và `old standard_rag.em == 0`, nhưng **100% đều đã có ít nhất 1 trong 2 baseline đạt `Correctness ≥ 0.8`** (chủ yếu là *False Negative* của EM) — vì vậy đợt chạy bổ sung này vừa hoàn thiện đủ tập `125` câu `EM == 0`, vừa kiểm định **độ ổn định / rủi ro regression ngữ nghĩa** của Prompt V2.

---

## 2. Kết quả so sánh riêng trên 33 câu bổ sung (Cũ vs Mới)

| Phương pháp | Old EM | New EM | Δ EM | Old `EM==1` → New | Old Corr | New Corr | Δ Corr | Old `Corr ≥ 0.8` → New (Δ) | Old Faith → New | Old IDK → New |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.000` | `0.121` | **`+0.121`** | `0/33` → **`4/33`** | `0.679` | `0.567` | **`-0.112`** | `22/33` → **`16/33`** (`-6`) | `N/A` → `N/A` | `0` → `3` |
| **Standard RAG** | `0.000` | `0.152` | **`+0.152`** | `0/33` → **`5/33`** | `0.729` | `0.761` | **`+0.032`** | `23/33` → **`22/33`** (`-1`) | `0.976` → `0.961` | `3` → `2` |
| **ASTUTE RAG** | `0.212` | `0.212` | **`+0.000`** | `7/33` → **`7/33`** | `0.827` | `0.845` | **`+0.018`** | `26/33` → **`28/33`** (`+2`) | `0.741` → `0.712` | `1` → `0` |

### Chuyển đổi trạng thái từng câu trên 33 câu bổ sung (`EM == 1` & `Correctness ≥ 0.8`)

| Phương pháp | `EM`: Fixed (+) | `EM`: Kept | `EM`: Broken (−) | `EM`: Still 0 | `Corr≥0.8`: Fixed (+) | `Corr≥0.8`: Kept | `Corr≥0.8`: Broken (−) | `Corr≥0.8`: Still <0.8 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `+4` | `0` | `-0` | `29` | `+1` | `15` | `-7` | `10` |
| **Standard RAG** | `+5` | `0` | `-0` | `28` | `+1` | `21` | `-2` | `9` |
| **ASTUTE RAG** | `+1` | `6` | `-1` | `25` | `+2` | `26` | `-0` | `5` |

---

## 3. Chi tiết theo từng Dataset (trên 33 câu bổ sung)

| Dataset | N | Phương pháp | Old EM → New EM | Old Corr → New Corr | Old `Corr ≥ 0.8` → New | Old Faith → New | Old IDK → New |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **NQ** | 17 | No RAG | `0.000` → `0.176` | `0.812` → `0.618` | `13/17` → **`10/17`** | `N/A` → `N/A` | `0` → `2` |
|  |  | Standard RAG | `0.000` → `0.176` | `0.632` → `0.688` | `10/17` → **`10/17`** | `0.953` → `0.929` | `2` → `2` |
|  |  | ASTUTE RAG | `0.235` → `0.294` | `0.824` → `0.859` | `13/17` → **`15/17`** | `0.685` → `0.662` | `1` → `0` |
| **TriviaQA** | 2 | No RAG | `0.000` → `0.000` | `0.000` → `0.500` | `0/2` → **`1/2`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.000` → `0.000` | `1.000` → `1.000` | `2/2` → **`2/2`** | `1.000` → `1.000` | `0` → `0` |
|  |  | ASTUTE RAG | `0.500` → `0.000` | `0.500` → `0.500` | `1/2` → **`1/2`** | `0.500` → `0.500` | `0` → `0` |
| **BioASQ-Short** | 13 | No RAG | `0.000` → `0.077` | `0.585` → `0.515` | `8/13` → **`5/13`** | `N/A` → `N/A` | `0` → `1` |
|  |  | Standard RAG | `0.000` → `0.154` | `0.808` → `0.831` | `10/13` → **`10/13`** | `1.000` → `0.992` | `1` → `0` |
|  |  | ASTUTE RAG | `0.077` → `0.077` | `0.869` → `0.869` | `11/13` → **`11/13`** | `0.831` → `0.804` | `0` → `0` |
| **PopQA** | 1 | No RAG | `0.000` → `0.000` | `1.000` → `0.500` | `1/1` → **`0/1`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.000` → `0.000` | `0.800` → `0.600` | `1/1` → **`0/1`** | `1.000` → `1.000` | `0` → `0` |
|  |  | ASTUTE RAG | `1.000` → `1.000` | `1.000` → `1.000` | `1/1` → **`1/1`** | `1.000` → `0.800` | `0` → `0` |

---

## 4. Góc nhìn tổng hợp gộp (chỉ đọc, không sửa thư mục lượt 96q cũ)

### 4.1 Đủ trọn bộ **`125` câu `EM == 0 Both_Incorrect`** (`92` câu từ lượt 96q + `33` câu bổ sung)

| Phương pháp | Old EM → New EM (Δ) | Old `EM==1` → New | Old Corr → New Corr (Δ) | Old `Corr ≥ 0.8` → New (Δ) | Old Faith → New | Old IDK → New |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.000 → 0.072` (**`+0.072`**) | `0/125` → **`9/125`** | `0.206 → 0.209` (**`+0.002`**) | `22/125` → **`22/125`** (`+0`) | `N/A → N/A` | `0 → 16` |
| **Standard RAG** | `0.000 → 0.120` (**`+0.120`**) | `0/125` → **`15/125`** | `0.222 → 0.326` (**`+0.104`**) | `23/125` → **`34/125`** (`+11`) | `0.911 → 0.892` | `54 → 41` |
| **ASTUTE RAG** | `0.152 → 0.168` (**`+0.016`**) | `19/125` → **`21/125`** | `0.358 → 0.370` (**`+0.012`**) | `41/125` → **`44/125`** (`+3`) | `0.664 → 0.641` | `18 → 15` |

### 4.2 Tập hợp nhất **`129` câu đã chạy lại** (`96` câu `Corr < 0.8` ∪ `125` câu `EM == 0`)

| Phương pháp | Old EM → New EM (Δ) | Old Corr → New Corr (Δ) | Old `Corr ≥ 0.8` → New (Δ) | Old Faith → New | Old IDK → New |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.016 → 0.085` (`+0.070`) | `0.204 → 0.213` (**`+0.009`**) | `22/129` → **`23/129`** (`+1`) | `N/A → N/A` | `0 → 16` |
| **Standard RAG** | `0.016 → 0.132` (`+0.116`) | `0.225 → 0.326` (**`+0.100`**) | `23/129` → **`34/129`** (`+11`) | `0.911 → 0.892` | `55 → 41` |
| **ASTUTE RAG** | `0.178 → 0.186` (`+0.008`) | `0.367 → 0.375` (**`+0.008`**) | `43/129` → **`46/129`** (`+3`) | `0.658 → 0.631` | `18 → 15` |

---

## 5. Kiểm toán Grounding, Định dạng & Case Studies (trên 33 câu bổ sung)

| Phiên bản | Phương pháp | IDK | Trung thực (`Faith ≥ 0.8`) | Một phần (`0.5–0.8`) | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) | Có `<ANSWER>` | Cắt cụt (`length`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Cũ (Baseline) | **No RAG** | `0` | `N/A` | `N/A` | `N/A` | `N/A` | `33/33` | `0` |
| Cũ (Baseline) | **Standard RAG** | `3` | `29` | `0` | `0` | `1` | `33/33` | `0` |
| Cũ (Baseline) | **ASTUTE RAG** | `1` | `20` | `5` | `3` | `4` | `33/33` | `0` |
| Mới (Prompt V2) | **No RAG** | `3` | `N/A` | `N/A` | `N/A` | `N/A` | `32/33` | `1` |
| Mới (Prompt V2) | **Standard RAG** | `2` | `29` | `2` | `0` | `0` | `33/33` | `0` |
| Mới (Prompt V2) | **ASTUTE RAG** | `0` | `18` | `8` | `4` | `3` | `33/33` | `0` |

- **Tuân thủ `ASTUTE RAG`:** `P_GEN` lọc IDK = `6/33` (`18.2%`) | `P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3` = **`33/33` (`100.0%`)**.

### 5.1 `No RAG` (`Corr≥0.8`: `+1` / `-7` | `EM==1`: `+4`)
- **[Fixed Corr] `triviaqa:sfq_23460`** — *Name either of the cities served by Robin Hood airport?* | GT: `Doncaster/Sheffield`  
  - Cũ: `Nottingham` (`EM=0.0`, `Corr=0.0`, `Faith=None`)  
  - Mới: `Doncaster` (`EM=0.0`, `Corr=1.0`, `Faith=None`)
- **[Broken Corr] `nq:nq_val_122`** — *where does new york drinking water come from* | GT: `the eastern Catskill Mountains`  
  - Cũ: `New York's drinking water primarily comes from the Catskill and Delaware watersheds, which supply the New York City Water Supply System.` (`EM=0.0`, `Corr=1.0`, `Faith=None`)  
  - Mới: `New York's drinking water primarily comes from reservoirs in the Catskill Mountains and the Adirondack Mountains, managed by the New York City Department of Env` (`EM=0.0`, `Corr=0.6`, `Faith=None`)
- **[Broken Corr] `nq:nq_val_1718`** — *who plays lindsay denton in line of duty* | GT: `Keeley Clare Julia Hawes`  
  - Cũ: `Keeley Hawes` (`EM=0.0`, `Corr=1.0`, `Faith=None`)  
  - Mới: `Lindsay Denton is not a character in "Line of Duty." The show features characters such as DS Steve Arnott, DCI James Carter, and others, but Lindsay Denton is n` (`EM=0.0`, `Corr=0.0`, `Faith=None`)
- **[Broken Corr] `nq:nq_val_326`** — *when did the nba create the 3 point line* | GT: `the 1979–80 season`  
  - Cũ: `1979` (`EM=0.0`, `Corr=1.0`, `Faith=None`)  
  - Mới: `1972` (`EM=0.0`, `Corr=0.0`, `Faith=None`)
- **[Broken Corr] `bioasq_short:bioasq13b_67d4354518b1e36f2e000010`** — *Prevalence of Premenstrual Dysphoric Disorder* | GT: `2-8%`  
  - Cũ: `Approximately 2-5% of women of reproductive age.` (`EM=0.0`, `Corr=0.8`, `Faith=None`)  
  - Mới: `Approximately 2–5% of women of reproductive age are affected by Premenstrual Dysphoric Disorder.` (`EM=0.0`, `Corr=0.7`, `Faith=None`)
- **[Broken Corr] `bioasq_short:bioasq13b_67e133f118b1e36f2e00006f`** — *Why is Calabash chalk consumed by pregnant women?* | GT: `antiemetic`  
  - Cũ: `Calabash chalk is consumed by pregnant women in some cultures as a traditional remedy to relieve morning sickness and to strengthen bones.` (`EM=0.0`, `Corr=0.9`, `Faith=None`)  
  - Mới: `Calabash chalk is consumed by some pregnant women in certain regions based on traditional beliefs, though this practice is not supported by medical science and ` (`EM=0.0`, `Corr=0.1`, `Faith=None`)
- **[Broken Corr] `bioasq_short:bioasq13b_67e4165d18b1e36f2e0000a6`** — *Are biologicals safe during pregnancy?* | GT: `no`  
  - Cũ: `Biologicals may not be safe during pregnancy; their use should be carefully evaluated by a healthcare provider based on the specific drug an` (`EM=0.0`, `Corr=0.9`, `Faith=None`)  
  - Mới: `It depends on the specific biological product; some may be contraindicated during pregnancy, while others may be used under medical supervision. Consult a healt` (`EM=0.0`, `Corr=0.2`, `Faith=None`)
- **[Broken Corr] `popqa:popqa_1689521`** — *Who is the mother of Samson?* | GT: `Wife of Manoah`  
  - Cũ: `Manoah's wife` (`EM=0.0`, `Corr=1.0`, `Faith=None`)  
  - Mới: `Samson's mother is not named in the Bible, but she is described as a woman from the tribe of Dan who was barren and prayed to God for a child.` (`EM=0.0`, `Corr=0.5`, `Faith=None`)

### 5.2 `Standard RAG` (`Corr≥0.8`: `+1` / `-2` | `EM==1`: `+5`)
- **[Fixed Corr] `bioasq_short:bioasq13b_67e6cd6a18b1e36f2e0000ce`** — *Is Luvadaxistat effective for Friedreich's Ataxia?* | GT: `no`  
  - Cũ: `I don't know` (`EM=0.0`, `Corr=0.0`, `Faith=1.0`)  
  - Mới: `No` (`EM=1.0`, `Corr=1.0`, `Faith=1.0`)
- **[Broken Corr] `bioasq_short:bioasq13b_662fc277187cba990d000013`** — *Does the consensus molecular subtype (CMS) classification for colorectal cancer any use in routine clinical practice?* | GT: `no`  
  - Cũ: `Understanding CMS is a crucial step in personalized medicine, although prospective clinical trials selecting patients by CMS are required to` (`EM=0.0`, `Corr=1.0`, `Faith=1.0`)  
  - Mới: `Yes, as it can inform prognosis, therapeutic response, and potential novel therapeutic strategies, although prospective clinical trials are needed to validate i` (`EM=0.0`, `Corr=0.2`, `Faith=1.0`)
- **[Broken Corr] `popqa:popqa_1689521`** — *Who is the mother of Samson?* | GT: `Wife of Manoah`  
  - Cũ: `Zelelponit or Hazelelponit` (`EM=0.0`, `Corr=0.8`, `Faith=1.0`)  
  - Mới: `Samson's mother is identified as Hazelelponit in some sources and Tzelelponit in others.` (`EM=0.0`, `Corr=0.6`, `Faith=1.0`)

### 5.3 `ASTUTE RAG` (`Corr≥0.8`: `+2` / `-0` | `EM==1`: `+1`)
- **[Fixed Corr] `nq:nq_val_456`** — *what is the meaning of the harp in ireland* | GT: `the arms of Ireland`  
  - Cũ: `The harp is a significant symbol of Ireland, representing the country's rich musical heritage, Gaelic traditions, and national identity. It ` (`EM=0.0`, `Corr=0.75`, `Faith=0.6`)  
  - Mới: `The harp is a significant symbol of Ireland, representing the country's rich musical and cultural legacy. It has been associated with Ireland for centuries and ` (`EM=1.0`, `Corr=0.9`, `Faith=0.65`)
- **[Fixed Corr] `nq:nq_val_1455`** — *when does the heart develop and begin pumping blood* | GT: `by week 4 of development`  
  - Cũ: `The heart begins to develop around 18 to 19 days after fertilization and starts to beat and pump blood at around day 21 or 22. It begins to ` (`EM=0.0`, `Corr=0.5`, `Faith=0.5`)  
  - Mới: `The heart begins to develop around day 18 to 19 after fertilization and starts to beat and pump blood at around day 21 or 22. By week 8 of gestation, the heart ` (`EM=0.0`, `Corr=0.8`, `Faith=0.7`)

---

## 6. Lỗi & Ghi chú

- **0 lỗi Generation/Judge** trên toàn bộ `33` câu × 3 chế độ (`99` lượt chấm Judge).
- **Đồng nhất thiết lập với lượt 96q:** Cùng model `qwen3:14b`, `temp=0.0`, `astute_t=1`, cùng bộ prompt SHA-256 (`No RAG V2 = 963f25685eac`, `Standard RAG V2 = c2900eb37f1c`, `ASTUTE_P_GEN = 557c4fc12592`, `ASTUTE_P_ANS = 0cf75f009998`), cùng `LLM_JUDGE_PROMPT` và Judge `gemini-3.8-flash`.

# Báo cáo So sánh Thí nghiệm đề xuất bởi Nam — Chạy lại tập `Both_Incorrect` (96 câu, `qwen3:14b`)

> **Thời điểm hoàn tất:** `2026-12-24 23:48:07`  
> **Nguồn benchmark cũ (giữ nguyên 100%, không ghi đè):** `outputs_benchmark\2026-12-20_23-14-44_qwen3-14b_400q_temp0\fullresult.json` (`SHA-256: c80f23556bd97034...`)  
> **Tiêu chí lọc tập câu chạy lại:** `no_rag.correctness < 0.8 AND standard_rag.correctness < 0.8` → **`96 / 400` câu** (`NQ`: 35 · `TriviaQA`: 10 · `BioASQ-Short`: 7 · `PopQA`: 44)  
> **Mô hình Generation:** `qwen3:14b` (endpoint `https://unpleased-drift-poking.ngrok-free.dev/v1`, `temperature=0.0`, `astute_t=1`)  
> **LLM Judge:** `gemini-3.8-flash` (`vertex_gcs`, giữ nguyên 100% `LLM_JUDGE_PROMPT`, Job `projects/392987605130/locations/global/batchPredictionJobs/6380956220731162624`)  
> **Retrieval:** Tái sử dụng **100% top-5 chunks `Dense` (title-aware)** từ kết quả cũ (`0` retrieval drift).

---

## 1. Tổng hợp kết quả so sánh trên tập `Both_Incorrect` (Cũ vs Mới, `N = 96`)

| Phương pháp | Old EM | New EM | Δ EM | Old Corr (Avg) | New Corr (Avg) | Δ Corr | Old Corr ≥ 0.8 | New Corr ≥ 0.8 | Δ Câu đúng | Old Faith | New Faith | Old IDK | New IDK |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.021` | `0.073` | `+0.052` | `0.041` | `0.091` | **`+0.051`** | `0/96` (`0.0%`) | **`7/96` (`7.3%`)** | **`+7`** | `N/A` | `N/A` | `0/96` (`0.0%`) | `13/96` (`13.5%`) |
| **Standard RAG** | `0.021` | `0.125` | `+0.104` | `0.052` | `0.176` | **`+0.124`** | `0/96` (`0.0%`) | **`12/96` (`12.5%`)** | **`+12`** | `0.889` | `0.869` | `52/96` (`54.2%`) | `39/96` (`40.6%`) |
| **ASTUTE RAG** | `0.167` | `0.177` | `+0.010` | `0.209` | `0.214` | **`+0.004`** | `17/96` (`17.7%`) | **`18/96` (`18.8%`)** | **`+1`** | `0.629` | `0.603` | `17/96` (`17.7%`) | `15/96` (`15.6%`) |

### Chuyển đổi trạng thái từng câu (Old → New theo `Correctness ≥ 0.8`)

| Phương pháp | Sửa đúng mới (`Fixed +`) | Giữ đúng (`Kept`) | Làm hỏng (`Broken −`) | Vẫn sai (`Still Wrong`) | Lãi ròng (`Net`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `+7` | `0` | `-0` | `89` | **`+7`** |
| **Standard RAG** | `+12` | `0` | `-0` | `84` | **`+12`** |
| **ASTUTE RAG** | `+1` | `17` | `-0` | `78` | **`+1`** |

### Tác động ước lượng lên toàn bộ 400 câu (ghép 96 câu mới vào 304 câu cũ giữ nguyên)

| Phương pháp | 400q Old EM | 400q Proj. EM | 400q Old Corr | 400q Proj. Corr | 400q Old Corr ≥ 0.8 | 400q Proj. Corr ≥ 0.8 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **No RAG** | `0.445` | `0.458` | `0.523` | `0.536` | `203/400` (`50.7%`) | `210/400` (`52.5%`) |
| **Standard RAG** | `0.600` | `0.625` | `0.676` | `0.706` | `263/400` (`65.8%`) | `275/400` (`68.8%`) |
| **ASTUTE RAG** | `0.632` | `0.635` | `0.726` | `0.727` | `282/400` (`70.5%`) | `283/400` (`70.8%`) |

---

## 2. Chi tiết theo từng Dataset & `has_gold_chunk`

| Dataset | N | Phương pháp | Old EM → New EM | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **NQ** | 35 | No RAG | `0.057` → `0.143` | `0.054` → `0.130` | `0/35` → **`4/35`** | `N/A` → `N/A` | `0` → `4` |
|  |  | Standard RAG | `0.000` → `0.086` | `0.043` → `0.166` | `0/35` → **`4/35`** | `0.834` → `0.851` | `17` → `12` |
|  |  | ASTUTE RAG | `0.200` → `0.200` | `0.206` → `0.211` | `6/35` → **`6/35`** | `0.560` → `0.474` | `6` → `4` |
| **TriviaQA** | 10 | No RAG | `0.000` → `0.100` | `0.100` → `0.190` | `0/10` → **`1/10`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.000` → `0.100` | `0.100` → `0.250` | `0/10` → **`2/10`** | `0.900` → `0.850` | `5` → `4` |
|  |  | ASTUTE RAG | `0.200` → `0.200` | `0.320` → `0.300` | `2/10` → **`2/10`** | `0.380` → `0.370` | `1` → `1` |
| **BioASQ-Short** | 7 | No RAG | `0.000` → `0.143` | `0.029` → `0.329` | `0/7` → **`2/7`** | `N/A` → `N/A` | `0` → `0` |
|  |  | Standard RAG | `0.143` → `0.429` | `0.157` → `0.429` | `0/7` → **`2/7`** | `0.871` → `0.800` | `2` → `1` |
|  |  | ASTUTE RAG | `0.143` → `0.286` | `0.457` → `0.471` | `3/7` → **`3/7`** | `0.786` → `0.786` | `0` → `0` |
| **PopQA** | 44 | No RAG | `0.000` → `0.000` | `0.018` → `0.000` | `0/44` → **`0/44`** | `N/A` → `N/A` | `0` → `9` |
|  |  | Standard RAG | `0.023` → `0.114` | `0.032` → `0.127` | `0/44` → **`4/44`** | `0.932` → `0.898` | `28` → `22` |
|  |  | ASTUTE RAG | `0.136` → `0.136` | `0.148` → `0.155` | `6/44` → **`7/44`** | `0.716` → `0.730` | `10` → `10` |

### Phân tầng theo `has_gold_chunk`

| Nhóm `has_gold_chunk` | N | Phương pháp | Old Corr → New Corr | Old Corr ≥ 0.8 → New | Old Faith → New | Old IDK → New |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **CÓ Gold Chunk (`True`)** | 48 | No RAG | `0.058` → `0.101` | `0/48` → **`4/48`** | `N/A` → `N/A` | `0` → `7` |
|  |  | Standard RAG | `0.077` → `0.254` | `0/48` → **`9/48`** | `0.888` → `0.873` | `26` → `19` |
|  |  | ASTUTE RAG | `0.298` → `0.302` | `12/48` → **`13/48`** | `0.615` → `0.585` | `8` → `6` |
| **KHÔNG Gold Chunk (`False`)** | 48 | No RAG | `0.023` → `0.081` | `0/48` → **`3/48`** | `N/A` → `N/A` | `0` → `6` |
|  |  | Standard RAG | `0.027` → `0.098` | `0/48` → **`3/48`** | `0.890` → `0.865` | `26` → `20` |
|  |  | ASTUTE RAG | `0.121` → `0.125` | `5/48` → **`5/48`** | `0.644` → `0.621` | `9` → `9` |

---

## 3. Kiểm toán Grounding, IDK & Rủi ro Bịa đặt (Hallucination Audit)

| Phiên bản | Phương pháp | IDK | Trung thực (`Faith ≥ 0.8`) | Một phần (`0.5–0.8`) | Rò rỉ bộ nhớ đúng (`Faith < 0.5, Corr ≥ 0.8`) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) | TB từ `<ANSWER>` | Có `<ANSWER>` | Cắt cụt |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Cũ (Baseline) | **No RAG** | `0` | `N/A` | `N/A` | `N/A` | `N/A` | `8.3` | `95/96` | `0` |
| Cũ (Baseline) | **Standard RAG** | `52` | `31` | `4` | `0` | `9` | `4.2` | `96/96` | `0` |
| Cũ (Baseline) | **ASTUTE RAG** | `17` | `41` | `4` | `5` | `29` | `14.6` | `96/96` | `0` |
| Mới (Prompt V2) | **No RAG** | `13` | `N/A` | `N/A` | `N/A` | `N/A` | `17.9` | `95/96` | `0` |
| Mới (Prompt V2) | **Standard RAG** | `39` | `41` | `6` | `2` | `8` | `7.7` | `96/96` | `0` |
| Mới (Prompt V2) | **ASTUTE RAG** | `15` | `40` | `5` | `5` | `31` | `26.3` | `95/96` | `0` |

- **Tuân thủ `ASTUTE RAG` (lượt mới):** `P_GEN` lọc IDK = `46/96` (`47.9%`) | `P_ANS` đủ trình tự `Step 1 → Step 2 → Step 3` = **`95/96` (`99.0%`)**.

### Dịch chuyển Ma trận Xung đột trên tập chạy lại

| Nhóm xung đột MỚI (`No RAG V2` vs `Standard RAG V2`, `Corr ≥ 0.8`) | Số câu | Tỷ trọng | ASTUTE (Mới) Đúng |
| :--- | :---: | :---: | :---: |
| `Both_Correct` | `3` | `3.1%` | `3` (`100.0%`) |
| `Only_RAG_Correct` | `9` | `9.4%` | `4` (`44.4%`) |
| `Only_NoRAG_Correct` | `4` | `4.2%` | `3` (`75.0%`) |
| `Both_Incorrect` | `80` | `83.3%` | `8` (`10.0%`) |

---

## 4. Thay đổi Prompt (Đồng nhất 100% SHA-256 với nhánh Gemini)

- **`No RAG`:** Cũ (`1a1ae46a9e61`) → Mới (`963f25685eac`).
- **`Standard RAG`:** Cũ (`893092996bf7`) → Mới (`c2900eb37f1c`).
- **`ASTUTE RAG`:** Giữ nguyên 100% từ `generation/generation_client.py` (`P_GEN=557c4fc12592`, `P_ANS=0cf75f009998`).

### 4.1 Case Studies tiêu biểu
#### `No RAG` — Sửa đúng mới (`+7`) / Làm hỏng (`-0`)
- **`nq:nq_val_102`** (`gold=True`) — *who has the most catches in nfl history* | **GT:** `Jerry Rice`  
  - Cũ: `John Stallworth` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Jerry Rice` (`Corr=1.0`, `Faith=None`)
- **`nq:nq_val_2885`** (`gold=True`) — *what nfl player has the most nfl rings* | **GT:** `Charles Haley`  
  - Cũ: `Tom Nalen` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Tom Brady` (`Corr=1.0`, `Faith=None`)
- **`nq:nq_val_3503`** (`gold=True`) — *who lives at the end of king lear* | **GT:** `Kent`  
  - Cũ: `Edgar and Cordelia` (`Corr=0.3`, `Faith=None`)  
  - Mới: `Edgar, Albany, and the Fool (though the Fool's fate is ambiguous) survive to the end of *King Lear*.` (`Corr=0.85`, `Faith=None`)
- **`nq:nq_val_3549`** (`gold=False`) — *tujhe dekha toh yeh jana sanam movie name* | **GT:** `Dilwale Dulhania Le Jayenge`  
  - Cũ: `Hum Aapke Hain Koun..!` (`Corr=0.0`, `Faith=None`)  
  - Mới: `"Tujhe dekha toh yeh jana sanam" is a song from the movie "Dilwale Dulhania Le Jayenge" (1995), directed by Aditya Chopra and produced by Yash Chopra. It is one of the mo` (`Corr=1.0`, `Faith=None`)
- **`triviaqa:sfq_20110`** (`gold=False`) — *Who was the mother of Queen Mary 1st of England?* | **GT:** `Catherine of Aragon`  
  - Cũ: `Philippa of Hainault` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Catherine of Aragon` (`Corr=1.0`, `Faith=None`)
- **`bioasq_short:bioasq13b_67fd5d6e18b1e36f2e000139`** (`gold=True`) — *What is a frequently lost chromosomal region in secondary glioblastoma?* | **GT:** `Chromosome 10q`  
  - Cũ: `1p/19q` (`Corr=0.0`, `Faith=None`)  
  - Mới: `Chromosome 10, particularly the 10q23.3 region containing the PTEN gene.` (`Corr=1.0`, `Faith=None`)
- **`bioasq_short:bioasq13b_67df18f518b1e36f2e000064`** (`gold=False`) — *Is MAP3K15 associated with obesity?* | **GT:** `no`  
  - Cũ: `Yes, MAP3K15 is associated with obesity, as it plays a role in metabolic regulation and inflammation linked to adipose tissue function.` (`Corr=0.0`, `Faith=None`)  
  - Mới: `No` (`Corr=1.0`, `Faith=None`)

#### `Standard RAG` — Sửa đúng mới (`+12`) / Làm hỏng (`-0`)
- **`nq:nq_val_914`** (`gold=True`) — *when do you declare honors in contract bridge* | **GT:** `any time after the auction`  
  - Cũ: `At the conclusion of play for strategic reasons.` (`Corr=0.5`, `Faith=1.0`)  
  - Mới: `Honors may be declared and scored at any time after the auction but for strategic reasons it is best to do so at the conclusion of play.` (`Corr=1.0`, `Faith=1.0`)
- **`nq:nq_val_1470`** (`gold=True`) — *who was the chief guest of 2014 republic day* | **GT:** `Prime Minister Shinzo Abe`  
  - Cũ: `President Barack Obama` (`Corr=0.0`, `Faith=0.0`)  
  - Mới: `Shinzo Abe, the Japanese Prime Minister, was the chief guest of the 2014 Republic Day celebrations.` (`Corr=1.0`, `Faith=1.0`)
- **`nq:nq_val_2885`** (`gold=True`) — *what nfl player has the most nfl rings* | **GT:** `Charles Haley`  
  - Cũ: `I don't know` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `Bill Belichick` (`Corr=1.0`, `Faith=0.5`)
- **`nq:nq_val_2708`** (`gold=True`) — *who will get ticket to finale in rising star 2* | **GT:** `Hemant Brijwasi`  
  - Cũ: `I don't know` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `Hemant Brijwasi` (`Corr=1.0`, `Faith=1.0`)
- **`triviaqa:bt_2979`** (`gold=True`) — *Who duetted with Aretha Franklin on Sisters Are Doing It For Themselves* | **GT:** `Annie Lennox`  
  - Cũ: `Eurythmics` (`Corr=0.5`, `Faith=1.0`)  
  - Mới: `Eurythmics` (`Corr=0.8`, `Faith=1.0`)
- **`triviaqa:sfq_20110`** (`gold=False`) — *Who was the mother of Queen Mary 1st of England?* | **GT:** `Catherine of Aragon`  
  - Cũ: `I don't know` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `Henry VIII's first wife, Catherine of Aragon, was the mother of Queen Mary I of England.` (`Corr=1.0`, `Faith=0.0`)
- **`bioasq_short:bioasq13b_67dc41a618b1e36f2e000059`** (`gold=False`) — *Does loss of the tumour suppressor LKB1/STK11 contribute to cancer resistance?* | **GT:** `no`  
  - Cũ: `Yes, loss of the tumour suppressor LKB1/STK11 contributes to cancer resistance by uncovering a metabolic vulnerability that can be exploited with spec` (`Corr=0.0`, `Faith=0.5`)  
  - Mới: `No` (`Corr=1.0`, `Faith=1.0`)
- **`bioasq_short:bioasq13b_67df18f518b1e36f2e000064`** (`gold=False`) — *Is MAP3K15 associated with obesity?* | **GT:** `no`  
  - Cũ: `I don't know` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `No` (`Corr=1.0`, `Faith=1.0`)
- *(Còn `4` câu khác trong `comparison_old_vs_new.xlsx` và `per_method/fullresult_standard_rag.json`.)*

#### `ASTUTE RAG` — Sửa đúng mới (`+1`) / Làm hỏng (`-0`)
- **`popqa:popqa_1948461`** (`gold=True`) — *Who is the author of Baby?* | **GT:** `Patricia MacLachlan`  
  - Cũ: `I don't know` (`Corr=0.0`, `Faith=1.0`)  
  - Mới: `There are multiple works titled "Baby," each with different authors. For example, "Baby" by Kirsten Thorup (1973), "Baby" by Patricia MacLachlan (1995), and others. Pleas` (`Corr=0.8`, `Faith=1.0`)

#### Các ca `Standard RAG` mới có ảo giác sai (`Faith < 0.5, Corr < 0.8`)
- **`nq:nq_val_26`** — *who plays matthew on anne with an e* | GT: `R. H. Thomson` | Cũ: `Martin Sheen` → Mới: `Martin Sheen` (`Corr=0.0`, `Faith=0.0`)
- **`nq:nq_val_3108`** — *communities of similar organisms found in a particular environment are called* | GT: `species` | Cũ: `biotic communities` → Mới: `biotope` (`Corr=0.0`, `Faith=0.3`)
- **`nq:nq_val_511`** — *when did we first put a rover on mars* | GT: `January 2004` | Cũ: `1997` → Mới: `1971` (`Corr=0.0`, `Faith=0.0`)
- **`nq:nq_val_3549`** — *tujhe dekha toh yeh jana sanam movie name* | GT: `Dilwale Dulhania Le Jayenge` | Cũ: `I don't know` → Mới: `Ek Ladki Ko Dekha Toh Aisa Laga` (`Corr=0.0`, `Faith=0.0`)
- **`bioasq_short:bioasq13b_67e0053118b1e36f2e000067`** — *Do MiOXSYS and OxiSperm measure ROS(Reactive Oxygen Species) in sperm?* | GT: `no` | Cũ: `Yes` → Mới: `Yes` (`Corr=0.0`, `Faith=0.0`)
- **`popqa:popqa_4086375`** — *Who was the screenwriter for Face to Face?* | GT: `Michael Rymer` | Cũ: `David Williamson` → Mới: `David Williamson` (`Corr=0.0`, `Faith=0.0`)
- **`popqa:popqa_2949028`** — *Who was the director of Sugar?* | GT: `Sergio Martino` | Cũ: `Rattana Pestonji` → Mới: `Rattana Pestonji` (`Corr=0.0`, `Faith=0.0`)
- **`popqa:popqa_2534092`** — *What is the capital of Haute-Corse?* | GT: `Bastia` | Cũ: `Corte` → Mới: `Corte is the capital of Haute-Corse.` (`Corr=0.0`, `Faith=0.0`)

---

## 5. Lỗi & Điểm chưa chắc chắn

- **0 lỗi chưa khắc phục** trên toàn bộ `96` câu × 3 chế độ (`288` lượt chấm Judge bằng `gemini-3.8-flash`).
- **Ghi chú chạy bù (`recovery`) & cắt cụt:** Trong lượt chạy chính ở `concurrency=12`, có `3` câu `ASTUTE P_ANS` bị `ReadTimeout` (240s) do câu trả lời rất dài khi xếp hàng trên Ollama (`triviaqa:sfq_2455`, `popqa:popqa_4768224`, `popqa:popqa_2589947`). Cả 3 câu đã được chạy bù thành công ở `concurrency=1` (`timeout=360s`, `temp=0.0`) và chấm điểm bằng đúng model `gemini-3.8-flash` (online Vertex API, cùng `LLM_JUDGE_PROMPT`); riêng `triviaqa:sfq_2455` chạm giới hạn `finish_reason=length` ở `2048` tokens (chưa đóng thẻ `<ANSWER>`, chấm `Corr=0.0, Faith=0.0`). Ngoài ra, ở `No RAG V2` có `1/96` câu thiếu thẻ `<ANSWER>` (`95/96` có thẻ).
- **Tiêu chí lọc:** `Correctness < 0.8` (`96` câu) vs `EM == 0` (`125` câu; có `33` câu false negative EM đã đúng ngữ nghĩa).
- **Selection bias:** Chưa đo tác động của prompt mới trên phần còn lại (`304` câu) nơi Qwen baseline cũ đã có ít nhất 1 trong 2 phương pháp đúng.

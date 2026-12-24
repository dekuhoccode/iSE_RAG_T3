# Báo cáo Tổng hợp So sánh Thí nghiệm đề xuất bởi Nam — Gemini (`59` câu) & Qwen3-14B (`96` câu)

> **Ngày hoàn tất:** `2026-12-24` (`Gemini`: `22:34:25`, `Qwen3-14B`: `23:48:07`)  
> **Mục tiêu thí nghiệm:** Xác định từ kết quả benchmark 400 câu hiện có các câu mà **cả `No RAG` và `Standard RAG` đều sai** (`Both_Incorrect`, theo tiêu chí chính của dự án `Correctness < 0.8`), chỉ chạy lại đúng tập câu này cho 3 phương pháp (**`No RAG`**, **`Standard RAG`**, **`ASTUTE RAG`**) với prompt mới cho `No RAG` (suy nghĩ kỹ hơn, dùng tri thức nội tại, hạn chế `"I don't know"`, có căn cứ không bịa) và `Standard RAG` (hạn chế `"I don't know"`, bám ngữ cảnh có căn cứ không bịa), giữ nguyên 100% kết quả cũ và mã nguồn lõi.  
> **Nguyên tắc toàn vẹn:** `0` tệp cũ bị ghi đè (`git diff` rỗng trên toàn bộ file gốc của repo); tái sử dụng **100% top-5 chunks `Dense` (title-aware)** và cùng **LLM Judge `gemini-3.8-flash`** (`LLM_JUDGE_PROMPT` giữ nguyên).

---

## 1. Số lượng câu được chọn & Mức độ giao nhau giữa 2 mô hình

| Nhánh mô hình | Nguồn benchmark cũ (`400` câu) | Tiêu chí chính (`Corr < 0.8`) | Phân bổ theo dataset (`NQ / TriviaQA / BioASQ-Short / PopQA`) | Tiêu chí phụ (`EM == 0`) | Trạng thái chạy lại |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Gemini (`gemini-3.1-flash-lite`)** | `outputs_benchmark/2026-12-21_16-01-39_gemini-3.1-flash-lite_400q_merged/fullresult.json` | **`59`** | `21 / 4 / 4 / 30` | `81` *(25 FN của EM)* | ✅ `59/59` OK (`0` lỗi, `0` cắt cụt) |
| **Qwen (`qwen3:14b`)** | `outputs_benchmark/2026-12-20_23-14-44_qwen3-14b_400q_temp0/fullresult.json` | **`96`** | `35 / 10 / 7 / 44` | `125` *(33 FN của EM)* | ✅ `96/96` OK *(3 câu `p_ans` chạy bù ở `c=1`; 1 câu `sfq_2455` chạm `length` 2048 tok)* |

- **Giao nhau giữa 2 tập:** **`56` câu trùng nhau** (`Gemini-only`: `3` câu · `Qwen-only`: `40` câu).

---

## 2. Bảng So sánh Trực diện: Kết quả Cũ vs Kết quả Mới (Gemini `59q` & Qwen `96q`)

| Mô hình | Phương pháp | Old EM → New EM (Δ) | Old Corr → New Corr (Δ) | Old `Corr ≥ 0.8` → New (Δ) | Old Faith → New Faith | Old IDK → New IDK (Δ) | Ảo giác sai (`Faith < 0.5, Corr < 0.8`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Gemini** (`N=59`) | **No RAG (Prompt V2)** | `0.034 → 0.119` (`+0.085`) | `0.036 → 0.127` (**`+0.092`**) | `0/59 → 6/59` (**`+6`**, `10.2%`) | `N/A` | `0 → 0` (`0`) | `N/A` |
| | **Standard RAG (Prompt V2)** | `0.017 → 0.085` (`+0.068`) | `0.014 → 0.100` (**`+0.086`**) | `0/59 → 4/59` (**`+4`**, `6.8%`) | `0.980 → 0.975` | `38 → 29` (`-9`) | `1 → 1` *(không tăng)* |
| | **ASTUTE RAG (chạy lại)** | `0.237 → 0.186` (`-0.051`) | `0.212 → 0.192` (`-0.020`) | `8/59 → 8/59` (`+0`, `13.6%`) | `0.486 → 0.512` | `2 → 6` (`+4`) | `21 → 22` |
| **Qwen3-14B** (`N=96`) | **No RAG (Prompt V2)** | `0.021 → 0.073` (`+0.052`) | `0.041 → 0.091` (**`+0.051`**) | `0/96 → 7/96` (**`+7`**, `7.3%`) | `N/A` | `0 → 13` (`+13`) | `N/A` |
| | **Standard RAG (Prompt V2)** | `0.021 → 0.125` (`+0.104`) | `0.052 → 0.176` (**`+0.124`**) | `0/96 → 12/96` (**`+12`**, `12.5%`) | `0.889 → 0.869` | `52 → 39` (`-13`) | `9 → 8` *(giảm 1)* |
| | **ASTUTE RAG (chạy lại)** | `0.167 → 0.177` (`+0.010`) | `0.209 → 0.214` (`+0.004`) | `17/96 → 18/96` (`+1`, `18.8%`) | `0.629 → 0.603` | `17 → 15` (`-2`) | `29 → 31` |

---

## 3. Ước lượng tác động lên toàn bộ 400 câu *(chỉ thay thế tập `Both_Incorrect`, giữ nguyên phần còn lại)*

| Mô hình | Phương pháp | 400q Old `Corr ≥ 0.8` | 400q Proj. `Corr ≥ 0.8` | 400q Old Corr (Avg) | 400q Proj. Corr (Avg) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Gemini** (`400q`) | No RAG | `298/400` (`74.5%`) | **`304/400` (`76.0%`)** | `0.761` | `0.775` |
| | Standard RAG | `274/400` (`68.5%`) | **`278/400` (`69.5%`)** | `0.691` | `0.703` |
| | ASTUTE RAG | `331/400` (`82.8%`) | `331/400` (`82.8%`) | `0.849` | `0.846` |
| **Qwen3-14B** (`400q`) | No RAG | `203/400` (`50.7%`) | **`210/400` (`52.5%`)** | `0.523` | `0.536` |
| | Standard RAG | `263/400` (`65.8%`) | **`275/400` (`68.8%`)** | `0.676` | `0.706` |
| | ASTUTE RAG | `282/400` (`70.5%`) | `283/400` (`70.8%`) | `0.726` | `0.727` |

---

## 4. Nhận định khoa học cốt lõi (Trả lời giả thuyết của Nam)

1. **Giả thuyết của Nam được xác nhận rõ rệt trên cả hai mô hình:**
   - Sửa prompt `No RAG` để suy nghĩ từng bước từ tri thức nội tại giúp cứu **`+6/59` (`+10.2%`)** câu ở Gemini và **`+7/96` (`+7.3%`)** câu ở Qwen3-14B mà trước đây cả 2 baseline đều sai.
   - Sửa prompt `Standard RAG` để giảm từ chối quá mức (`"I don't know"`) giúp giảm mạnh IDK (`38 → 29` ở Gemini, `52 → 39` ở Qwen) và cứu **`+4/59` (`+6.8%`)** câu ở Gemini (nổi bật trên `BioASQ-Short`: `Corr` vọt `0.000 → 0.725`, `Faith = 1.000`) và **`+12/96` (`+12.5%`)** câu ở Qwen3-14B (đặc biệt trên nhóm `has_gold_chunk = True`: `0/48 → 9/48`, `Corr` `0.077 → 0.254`).
2. **Kiểm soát ảo giác (không bịa) đạt yêu cầu:**
   - Số ca ảo giác sai của `Standard RAG` (`Faith < 0.5, Corr < 0.8`) **không hề tăng** ở Gemini (`1 → 1`, `Faith` giữ ở `0.975`) và thậm chí **giảm nhẹ** ở Qwen (`9 → 8`, `Faith` `0.889 → 0.869`, có `2` ca rò rỉ bộ nhớ đúng).
   - Ở `No RAG V2` trên Qwen3-14B, chỉ thị *"không bịa / chỉ nói I don't know khi thật sự thiếu tri thức"* làm Qwen tự giác từ chối ở `13/96` câu (9 câu thực thể hiếm trên `PopQA`) thay vì đoán bừa sai như trước, đồng thời vẫn cứu đúng `+7` câu thực sự nằm trong tri thức nội tại.
3. **`ASTUTE RAG` vẫn giữ vị trí #1 trên tập câu khó ở cả 2 mô hình**, nhưng biên độ lợi thế so với `Standard RAG` đã thu hẹp đáng kể trên Qwen (`+12` câu cứu mới ở Qwen Standard RAG V2 đẩy ước lượng 400q lên `68.8%` so với `70.8%` của ASTUTE), đồng thời một phần câu `Both_Incorrect → Synergy` cũ của ASTUTE (như `nq_val_3560`, `nq_val_1185`, `popqa_442362`, `bioasq13b_67faf34018b1e36f2e00010a`, `popqa_5068265`) đã có thể được giải quyết trực tiếp bởi `No RAG V2` hoặc `Standard RAG V2`.

---

## 5. Tóm tắt Thay đổi Prompt (Đồng nhất 100% SHA-256 cho cả Gemini & Qwen)

- **`No RAG` (`1a1ae46a9e61` → `963f25685eac`):** Từ 2 dòng tối giản sang chỉ thị suy nghĩ từng bước có kiểm chứng từ tri thức nội tại, cân nhắc nghĩa/thực thể phù hợp nếu câu hỏi ngắn/mơ hồ, hạn chế mặc định `'I don't know'`, cấm bịa đặt, chỉ xuất đáp án ngắn gọn cuối cùng trong `<ANSWER>...</ANSWER>`.
- **`Standard RAG` (`b7c2b43fed0d` / `893092996bf7` → `c2900eb37f1c`):** Từ siết IDK cứng sang yêu cầu đọc kỹ toàn bộ các đoạn ngữ cảnh và tổng hợp bằng chứng trực tiếp hoặc hàm ý rõ ràng (bao gồm suy luận Yes/No có căn cứ), tránh từ chối sớm `'I don't know'`, giữ nguyên ràng buộc chỉ dùng ngữ cảnh truy xuất và cấm bịa đặt, chỉ nói `'I don't know'` khi ngữ cảnh hoàn toàn không liên quan hoặc không có cơ sở.
- **`ASTUTE RAG` (`P_GEN=557c4fc12592`, `P_ANS=0cf75f009998`):** Giữ nguyên nguyên văn từ `generation/generation_client.py`.

---

## 6. Danh mục đường dẫn đầy đủ

- **Script tái lập:**
  - `run_nam_both_incorrect_experiment.py` (nhánh Gemini Vertex Batch)
  - `run_nam_both_incorrect_qwen.py` (nhánh Qwen3-14B + Judge Vertex Batch)
- **Thư mục kết quả Gemini (`59` câu):** `outputs_benchmark/2026-12-24_nam_both_incorrect_rerun_gemini_59q/`
  - Danh sách câu: `selected_questions_both_incorrect_59q.json`, `selected_questions_both_incorrect_59q.csv`
  - Full result gộp & từng phương pháp: `fullresult.json`, `per_method/fullresult_no_rag.json`, `per_method/fullresult_standard_rag.json`, `per_method/fullresult_astute_rag.json`
  - Báo cáo so sánh: `COMPARISON_REPORT_OLD_VS_NEW.md`, `comparison_old_vs_new.xlsx`, `basic_metrics.xlsx`, `01_run_config_and_prompts.json`, `analysis/`
- **Thư mục kết quả Qwen3-14B (`96` câu):** `outputs_benchmark/2026-12-24_nam_both_incorrect_rerun_qwen3-14b_96q/`
  - Danh sách câu: `selected_questions_both_incorrect_96q.json`, `selected_questions_both_incorrect_96q.csv`
  - Full result gộp & từng phương pháp: `fullresult.json`, `per_method/fullresult_no_rag.json`, `per_method/fullresult_standard_rag.json`, `per_method/fullresult_astute_rag.json`
  - Báo cáo so sánh: `COMPARISON_REPORT_OLD_VS_NEW.md`, `comparison_old_vs_new.xlsx`, `basic_metrics.xlsx`, `01_run_config_and_prompts.json`, `analysis/`

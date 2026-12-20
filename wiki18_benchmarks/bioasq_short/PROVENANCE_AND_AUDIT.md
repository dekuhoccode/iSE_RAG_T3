# Minh chứng Nguồn gốc & Báo cáo Kiểm định `bioasq_short`

> **Mục tiêu:** Cung cấp bộ dataset **BioASQ dạng ngắn (`factoid` + `yesno`)** phù hợp tiêu chí **Exact Match (EM)** trong `wiki18_benchmarks/bioasq_short/`, **không xóa** bộ `wiki18_benchmarks/bioasq/` cũ để đối chiếu.
>
> **Cam kết xác thực:** **100%** câu hỏi, đáp án (`exact_answer` + synonyms), `ideal_answer`, mã `BioASQId`, và tài liệu tham chiếu (`corpus_100_md/*.md`) đều lấy **nguyên văn** từ dữ liệu chính thức **BioASQ Task 13B Golden Enriched** và bản sao mở **PubMed/MEDLINE** (EMBL-EBI Europe PMC). **Không tự tổng hợp hay chỉnh sửa nội dung bằng AI.**
>
> **Ngày tạo & kiểm định:** 20/12/2026

---

## 1. Nguồn gốc chính thức & Minh chứng xác thực chéo

### 1.1 Các nguồn dữ liệu công khai được sử dụng

| Vai trò | Nguồn | Đường dẫn | Ghi chú xác thực |
| :--- | :--- | :--- | :--- |
| **Nguồn gốc chính thức** | BioASQ Challenge — Task 13B Golden Enriched (`Task13BGoldenEnriched.zip`) | https://participants-area.bioasq.org/datasets/ | Cổng chính thức của ban tổ chức BioASQ (yêu cầu đăng ký tài khoản để tải trực tiếp file zip gốc) |
| **Mirror 1 (Primary QA)** | HuggingFace `ssswwwxxx/bioasq-13b-golden` | https://huggingface.co/datasets/ssswwwxxx/bioasq-13b-golden | Chuyển đổi lossless sang Parquet từ 4 file test chính thức `13B1_golden.json` .. `13B4_golden.json` (giữ nguyên `raw_record_json` & `source_file`) |
| **Mirror 2 (Cross-check)** | HuggingFace `JJBauer/bioasq-14b` | https://huggingface.co/datasets/JJBauer/bioasq-14b | Đóng gói lại `training14b.json` (gồm editions 1–13, `split_13b == "test"` chính là 340 câu test của BioASQ 13B) |
| **Nguồn Corpus (Documents)** | EMBL-EBI Europe PMC REST API (mirror chính thức của PubMed/MEDLINE) | https://www.ebi.ac.uk/europepmc/webservices/rest/searchPOST | Truy vấn đúng các **PMID** chính thức trong trường `documents` của BioASQ 13B để lấy nguyên văn `ArticleTitle` & `AbstractText` *(lưu ý: `eutils.ncbi.nlm.nih.gov` trả về trang HTML chặn IP từ máy chạy nên chuyển sang Europe PMC — cùng dữ liệu PubMed/MEDLINE)* |

### 1.2 Kết quả xác thực chéo 2 nguồn độc lập (Dual-Mirror Verification)

Toàn bộ **`177` câu hỏi `factoid` (95) + `yesno` (82)** từ `ssswwwxxx/bioasq-13b-golden` đã được đối chiếu từng câu với `JJBauer/bioasq-14b` (`split_13b == "test"`):

| Tiêu chí đối chiếu | Kết quả |
| :--- | :---: |
| Tổng số câu `factoid` + `yesno` gốc BioASQ 13B | **177** *(95 `factoid` + 82 `yesno`)* |
| Khớp tuyệt đối **`id` (24-hex BioASQ), `type`, `question`, `exact_answer` (kể cả synonyms)** giữa 2 repo độc lập | **177 / 177 (`100.0%`)** |
| Số câu sai lệch hoặc thiếu | **0** |
| File lưu toàn bộ 177 bản ghi gốc nguyên bản (có `raw_record_json`) | [raw_bioasq_13b_factoid_yesno_177.json](file:///c:/Users/Admin/Project/iSE_RAG_T3/wiki18_benchmarks/bioasq_short/source_provenance/raw_bioasq_13b_factoid_yesno_177.json) |
| SHA-256 của `raw_bioasq_13b_factoid_yesno_177.json` | `843950d60db90715fb3d220a949dbebee9abda8b119911b190881c84f9c36fad` |
| Ánh xạ kiểm chứng từng `docXXXX.md` ↔ `PMID` & URL PubMed | [doc_pmid_map.json](file:///c:/Users/Admin/Project/iSE_RAG_T3/wiki18_benchmarks/bioasq_short/source_provenance/doc_pmid_map.json) |

### 1.3 Minh chứng nguồn gốc của bộ `wiki18_benchmarks/bioasq` cũ (Lý do bộ cũ lỗi EM)

Khi đối chiếu ngược bộ cũ [bioasq_100.json](file:///c:/Users/Admin/Project/iSE_RAG_T3/wiki18_benchmarks/bioasq/bioasq_100.json) (lấy từ `rag-datasets/rag-mini-bioasq`) vào `JJBauer/bioasq-14b`, kết quả khớp **`100 / 100` câu hỏi**:

| Loại câu hỏi gốc BioASQ | Số câu trong `bioasq_100.json` cũ | Ghi chú |
| :--- | :---: | :--- |
| `factoid` | 23 | Bộ cũ **bỏ mất `exact_answer`**, thay bằng `ideal_answer` dài |
| `yesno` | 29 | Bộ cũ **bỏ mất `exact_answer`**, thay bằng `ideal_answer` dài |
| `list` | 19 | Nhiều đáp án liệt kê, không phù hợp EM đơn giản |
| `summary` | 29 | Bản chất câu hỏi tóm tắt đoạn văn dài |
| **Tổng** | **100** | **100/100** câu bị gán đáp án `ideal_answer` dài → `EM ≈ 0.00–0.01` |

### 1.4 Mẫu kiểm chứng trực tiếp (nhấp link PubMed để đối chiếu tức thì)

| `QuestionId` | Batch gốc | Loại | Câu hỏi (nguyên văn BioASQ) | `Answer.Value` *(Aliases)* | URL PubMed gốc |
| :--- | :---: | :---: | :--- | :--- | :--- |
| `bioasq13b_65f7741fc4010b4d78000027` | `13B1_golden.json` | `factoid` | *What proportion of colorectal cancer cases are not assignable to any of the consensus molecular subtype (CMS) groups?* | `13%` *(`13%`, `13% mixed feature cases`, `about 13%`)* | https://pubmed.ncbi.nlm.nih.gov/26457759/ |
| `bioasq13b_662154f0b9f8b89d7e000009` | `13B1_golden.json` | `factoid` | *What is the most appropriate systemic treatment for conversion therapy in colorectal cancer with potentially resectable liver metastasis?* | `mFOLFOXIRI and Bevacizumab` *(`FOLFIRINOX plus Bevacizumab`, `FOLFOXIRI plus bevacizumab`, `FOLFOXIRI+bevacizumab`...)* | https://pubmed.ncbi.nlm.nih.gov/35280386/ |
| `bioasq13b_67d3434d18b1e36f2e000002` | `13B1_golden.json` | `factoid` | *Which biomedical challenge has been designed to facilitate interaction between biomedical experts and automated question-answering systems in order to promote COVID-19 research?* | `BioASQ Synergy` | https://pubmed.ncbi.nlm.nih.gov/39180335/ |
| `bioasq13b_67d34fb318b1e36f2e000007` | `13B1_golden.json` | `factoid` | *Which role does AAAGG have in RFC1 repeat expansions?* | `Pathogenic` *(`pathogenic`, `pathogenic when large (>500 repeats)`)* | https://pubmed.ncbi.nlm.nih.gov/37450567/ |
| `bioasq13b_67d4354518b1e36f2e000010` | `13B1_golden.json` | `factoid` | *Prevalence of Premenstrual Dysphoric Disorder* | `2-8%` | https://pubmed.ncbi.nlm.nih.gov/33663193/ |
| `bioasq13b_662fc277187cba990d000013` | `13B1_golden.json` | `yesno` | *Does the consensus molecular subtype (CMS) classification for colorectal cancer any use in routine clinical practice?* | `no` | https://pubmed.ncbi.nlm.nih.gov/34909395/ |
| `bioasq13b_66301d1d187cba990d000026` | `13B1_golden.json` | `yesno` | *Are respiratory measurements correlated with disease severity in Duchenne Muscular Dystrophy?* | `yes` | https://pubmed.ncbi.nlm.nih.gov/36596294/ |
| `bioasq13b_67cc89fa81b102733300000c` | `13B1_golden.json` | `yesno` | *Is the inactivation of the X chromsome linked to cognition?* | `yes` | https://pubmed.ncbi.nlm.nih.gov/9192895/ |

---

## 2. Quy tắc lọc minh bạch (177 → 100 câu) & Cấu trúc thư mục

### 2.1 Quy trình lọc tự động, tái lập được (`seed = 42`, không sửa tay)

1. **Tập đầu vào:** 95 câu `factoid` + 82 câu `yesno` (`54 yes`, `28 no`) của **BioASQ Task 13B Golden Enriched**.
2. **Corpus PubMed/MEDLINE:** Với mỗi câu, ưu tiên tối đa **8 PMID vàng** (ưu tiên các PMID có `snippet` chứa đáp án cho `factoid`, sau đó tới các PMID có `snippet` chuyên gia đánh dấu, rồi tới `documents`). Ngoài ra lấy thêm **500 PMID nhiễu y sinh thật** từ các câu `list` và `summary` khác của chính BioASQ 13B (không trùng với PMID vàng của 100 câu đã chọn).
   - Tổng số tài liệu tải từ Europe PMC: **`1,829 / 1,849`** PMID trả về bản ghi.
   - Trong `603` tài liệu vàng của 100 câu được chọn: **`596` (`98.8%`)** là **full PubMed abstract**; **`7` (`1.2%`)** dùng **nguyên văn snippet chính thức của BioASQ** do bài báo gốc (vd: bình luận/letter) không có `AbstractText`.
   - `500` tài liệu nhiễu đều là **full PubMed abstract** (`≥ 100` ký tự).
3. **Lọc `60` câu `factoid` (từ 95 câu gốc):**
   - `16` câu bị loại vì `min_words > 5` (đáp án chuẩn/synonym ngắn nhất vẫn dài hơn 5 từ).
   - `8` câu bị loại vì không khớp nguyên văn chuỗi `exact_answer`/alias trong 8 abstract vàng đã tải.
   - Từ **`71` câu đạt chuẩn**, chọn ngẫu nhiên xác định (`seed = 42`) **`60` câu**.
4. **Lọc `40` câu `yesno` cân bằng (từ 82 câu gốc):**
   - Chọn ngẫu nhiên xác định (`seed = 42`) **`20` câu `yes`** (từ `54` câu đủ điều kiện) + **`20` câu `no`** (từ `28` câu đủ điều kiện).
5. **Phân bố đều trên cả 4 batch test chính thức BioASQ 13B:**

| Batch gốc | `factoid` | `yesno` | Tổng |
| :--- | :---: | :---: | :---: |
| `13B1_golden.json` | 12 | 6 | 18 |
| `13B2_golden.json` | 19 | 10 | 29 |
| `13B3_golden.json` | 14 | 8 | 22 |
| `13B4_golden.json` | 15 | 16 | 31 |
| **TỔNG** | **60** | **40** | **100** |

### 2.2 So sánh trực diện `bioasq` cũ vs `bioasq_short` mới

| Tiêu chí | `wiki18_benchmarks/bioasq` *(cũ — giữ nguyên)* | `wiki18_benchmarks/bioasq_short` *(mới)* |
| :--- | :---: | :---: |
| **Số câu hỏi** | 100 *(23 factoid, 29 yesno, 19 list, 29 summary)* | **100 *(60 `factoid` + 20 `yes` + 20 `no`)*** |
| **Trường đáp án dùng cho `Answer.Value`** | `ideal_answer` (đoạn văn dài) | **`exact_answer` chính thức** (+ synonyms cho `factoid`) |
| **Độ dài TB `Value` (từ)** | `37.18` *(trung vị 22.5, max 192)* | **`1.64`** *(factoid: TB `2.07`, trung vị `2.0`, max `12`\*)* |
| **Độ dài TB `min_words` (alias ngắn nhất)** | `37.18` | **`1.41`** *(factoid: TB `1.68`, trung vị `1.0`, max `5`)* |
| **Số câu `min_words > 5`** | **`98 / 100`** | **`0 / 100`** |
| **Số alias TB (`factoid`)** | `1.00` | **`2.75`** *(min 1, max 10)* |
| **Số file `.md` trong `corpus_100_md/`** | 1,014 | **1,103** *(603 gold + 500 distractors)* |
| **Tiêu đề có nghĩa (`is_informative_title`)** | **`0 / 1,014` (`0%`)** *(`BioASQ Passage <id>`)* | **`1,103 / 1,103` (`100%`)** *(tiêu đề bài báo PubMed thật)* |
| **TB `TargetDocIds` / `DistractorDocIds` mỗi câu** | `5.57` / `5.00` | `6.06` / `5.00` |
| **Golden chunk literal (L2 doc / L3 chunk)** | `11 / 100` (`11%`) | **`factoid`: `60 / 60` (`100%`, `0` mất qua chunk!)** · `yesno`: `13 / 40`\*\* |
| **Tổng số chunk (`TextChunker 800/150`)** | 2,666 | **3,114** *(TB `2.82` chunk/doc)* |
| **`load_eval_samples()` & `load_corpus_documents()`** | Đạt | **Đạt 100%** *(100 sample, 1,103 doc, 0 lỗi tách section, 0 text rỗng)* |

*\*Ở một số ít câu `factoid`, `Value` chính (`exact_answer[0][0]`) có thể dài tới 12 từ nhưng luôn có ít nhất 1 alias/synonym chính thức dài `≤ 5` từ (`min_words max = 5`).*  
*\*\*Với 40 câu `yesno`, chỉ `13/40` abstract tình cờ chứa chữ `"yes"`/`"no"` nguyên văn vì bài báo y sinh thường kết luận bằng mệnh đề khẳng định/phủ định chứ không viết chữ `"yes"`/`"no"`!*

---

## 3. Lưu ý phương pháp luận khi chạy đánh giá trên `bioasq_short`

1. **Cách tính Golden Chunk:**
   - Với **60 câu `factoid`**, cả `retrieval.hit` (lấy trúng `TargetDocIds`) lẫn `has_gold_chunk` (khớp literal đáp án) đều sạch và khớp `100%`.
   - Với **40 câu `yesno`**, **hãy dùng `retrieval.hit` (`TargetDocIds`)** để xác định có lấy đúng tài liệu bằng chứng hay không — **không** dùng `has_gold_chunk` (tìm chuỗi con `"yes"`/`"no"` trong abstract).
2. **Cách chấm Exact Match cho `yesno`:**
   - Vì `eval/metrics.py` dùng **containment match** (`(?:^|\s)yes(?:$|\s)`), nếu LLM viết một câu dài giải thích có chứa từ `"no"` hoặc `"yes"` bên trong thẻ `<ANSWER>` (đặc biệt ở ASTUTE RAG như đã phát hiện ở `PROMPT_COMPLIANCE_AUDIT_19_12_2026.md`), `yesno` có thể bị **EM False Positive**. Khi chạy đánh giá trên `bioasq_short`, nên tách báo cáo **`EM` riêng cho `factoid` (60 câu)** và **`yesno` (40 câu)** (hoặc dùng strict match chỉ lấy đúng `"yes"`/`"no"` ở câu `yesno`) đồng thời chạy kèm **LLM Judge (`Correctness`)**.
3. **Tương thích pipeline:**
   - `bioasq_short_100.json` và `corpus_100_md/` khớp hoàn toàn định dạng `wiki18_benchmarks` (`Data`, `QuestionId`, `Question`, `TargetDocIds`, `DistractorDocIds`, `Answer`, `RetrievedDocIds`, `RetrievalPrecision`) và vẫn giữ thêm `IdealAnswer`, `QuestionType`, `BioASQId`, `SourceFile`, `GoldPubMedUrls` để truy vết. File `eval/loader.py` chưa bị sửa — có thể đăng ký thêm key `"bioasq_short"` vào `WIKI18_DATASET_CONFIGS` bất cứ lúc nào khi sẵn sàng chạy benchmark.

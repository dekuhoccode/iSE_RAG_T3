# Chunks truy xuất của các câu sai — NQ (Natural Questions) (Bản tiếng Việt)

- **Nguồn dữ liệu:** `output gemini 13 12 2026/fullresult.json`
- **Model sinh câu trả lời:** `gemini-3.1-flash-lite` | **Judge:** `gemini-3.8-flash`
- **Retriever sử dụng cho RAG:** `dense` (`top_k = 5`)
- **Tiêu chí lọc câu sai:** `ASTUTE RAG` có `EM == 0` (khớp `astute_error_logs.xlsx`)
- **Tổng số câu hỏi trong bộ NQ (Natural Questions):** **100**
- **Số câu ASTUTE RAG sai (`EM == 0`):** **35** (tổng số chunk trả về: **175**)

## Mục lục nhanh các câu sai

| # | Question ID | EM (ASTUTE) | Correctness | Hit | Gold Chunk | Phân loại nhanh |
|---:|---|---:|---:|:---:|:---:|---|
| 1 | `nq_test2840` | `0.00` | `0.50` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 2 | `nq_test697` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 3 | `nq_test2174` | `0.00` | `1.00` | ❌ | ❌ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 4 | `nq_test1624` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 5 | `nq_test385` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 6 | `nq_test2279` | `0.00` | `0.80` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 7 | `nq_test211` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 8 | `nq_test2579` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 9 | `nq_test22` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 10 | `nq_test1225` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 11 | `nq_test3153` | `0.00` | `0.00` | ❌ | ❌ | LỖI RETRIEVAL — MISS |
| 12 | `nq_test1730` | `0.00` | `0.00` | ❌ | ❌ | LỖI RETRIEVAL — MISS |
| 13 | `nq_test2200` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 14 | `nq_test2894` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 15 | `nq_test429` | `0.00` | `0.30` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 16 | `nq_test2531` | `0.00` | `1.00` | ❌ | ❌ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 17 | `nq_test1108` | `0.00` | `1.00` | ✅ | ❌ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 18 | `nq_test2284` | `0.00` | `0.00` | ❌ | ❌ | LỖI RETRIEVAL — MISS |
| 19 | `nq_test65` | `0.00` | `0.00` | ❌ | ❌ | LỖI RETRIEVAL — MISS |
| 20 | `nq_test3043` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 21 | `nq_test2381` | `0.00` | `0.80` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 22 | `nq_test1173` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 23 | `nq_test2508` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 24 | `nq_test1717` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 25 | `nq_test2350` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 26 | `nq_test256` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 27 | `nq_test366` | `0.00` | `1.00` | ❌ | ❌ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 28 | `nq_test1298` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 29 | `nq_test54` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 30 | `nq_test2962` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 31 | `nq_test1642` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 32 | `nq_test1925` | `0.00` | `0.90` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 33 | `nq_test294` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 34 | `nq_test1524` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 35 | `nq_test2395` | `0.00` | `0.90` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |

---

## 1. `nq_test2840` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** Hồng vệ binh bắt đầu và kết thúc khi nào
- **Câu hỏi gốc:** when did the red guards start and end
- **Đáp án chuẩn (`ground_truth`):** 1966 and 1967 *(aliases: in 1966 and 1967)*
- **Tài liệu đích (`target_doc_ids`):** `doc0001`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Phong trào Hồng vệ binh bắt đầu vào ngày 29 tháng 5 năm 1966, khi nhóm học sinh đầu tiên tại Trường Trung học trực thuộc Đại học Thanh Hoa lấy tên gọi này, và trên thực tế đã kết thúc vào năm 1968 khi Mao Trạch Đông giải tán các tổ chức này và đưa học sinh về nông thôn.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.20` | Correctness = `0.50`
- **Lý do Judge chấm:** Nguồn truy xuất chỉ nêu rằng Hồng vệ binh được huy động vào năm 1966 và 1967. Phần lớn các chi tiết trong câu dự đoán (ngày chính xác 29 tháng 5, Trường Trung học trực thuộc Đại học Thanh Hoa và năm kết thúc 1968) không được ngữ cảnh hỗ trợ. Về độ chính xác, năm bắt đầu (1966) khớp, nhưng năm kết thúc khác với đáp án chuẩn (1967 so với 1968).

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.50`): Hồng vệ binh hoạt động từ tháng 5 năm 1966 đến năm 1968.
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Năm 1966 và 1967
- **Answer Refinement** (EM = `1.00` | Faithfulness = `0.30` | Correctness = `0.60`): Phong trào Hồng vệ binh bắt đầu vào tháng 5 năm 1966, khi Cách mạng Văn hóa khởi phát. Dù tầm ảnh hưởng đỉnh cao của phong trào diễn ra từ năm 1966 đến năm 1967, phong trào này trên thực tế đã bị chính phủ Trung Quốc trấn áp và giải tán vào năm 1968, mặc dù bản thân Cách mạng Văn hóa vẫn tiếp diễn cho đến năm 1976.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0001` | `score`: `0.8052` | ✅ `[CHỨA ĐÁP ÁN]`
> Hồng vệ binh (tiếng Trung giản thể: 红卫兵; tiếng Trung phồn thể: 紅衛兵; bính âm: Hóng Wèibīng) là một phong trào xã hội bán quân sự quần chúng của học sinh, sinh viên do Mao Trạch Đông huy động vào năm 1966 và 1967, trong thời kỳ Cách mạng Văn hóa.[1] Theo một thủ lĩnh Hồng vệ binh, mục tiêu của phong trào như sau:

**Chunk 2** — `doc_id`: `doc0007` | `score`: `0.5341` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Các mốc thời gian liên quan bao gồm năm 117 SCN, khi Đế chế đạt đến độ rộng lãnh thổ lớn nhất, và sự lên ngôi của Diocletian vào năm 284. Tuy nhiên, sự mất mát lãnh thổ lớn không thể đảo ngược bắt đầu vào năm 376 với cuộc xâm nhập quy mô lớn của người Goth và các tộc người khác. Năm 395, sau khi thắng hai cuộc nội chiến tàn khốc, Theodosius I qua đời, để lại một đội quân dã chiến đang sụp đổ và Đế chế—vẫn bị người Goth quấy nhiễu—bị chia cắt giữa hai người con trai bất tài của ông. Đến năm 476, khi Odoacer phế truất Hoàng đế Romulus, Hoàng đế Tây La Mã chỉ nắm giữ quyền lực quân sự, chính trị hoặc tài chính không đáng kể và không còn quyền kiểm soát thực chất đối với các vùng lãnh thổ rải rác ở phía Tây vốn vẫn có thể được mô tả là thuộc La Mã. Các bộ tộc man di xâm lược đã thiết lập quyền lực riêng của họ trên phần lớn khu vực của Đế chế Tây La Mã.

**Chunk 3** — `doc_id`: `doc0092` | `score`: `0.5316` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ... vào mùa đông năm sau nó đã dịu xuống, và đến tháng 12 năm 1349 tình hình dần trở lại tương đối bình thường.[39] Dịch bệnh đã mất khoảng 500 ngày để lan khắp cả nước.[40]

**Chunk 4** — `doc_id`: `doc0035` | `score`: `0.5273` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> That '70s Show là một bộ phim hài tình huống (sitcom) lịch sử truyền hình của Mỹ, phát sóng lần đầu trên kênh Fox từ ngày 23 tháng 8 năm 1998 đến ngày 18 tháng 5 năm 2006. Loạt phim xoay quanh cuộc sống của một nhóm bạn tuổi thiếu niên sống tại thị trấn hư cấu Point Place, Wisconsin từ ngày 17 tháng 5 năm 1976 đến ngày 31 tháng 12 năm 1979.[1]

**Chunk 5** — `doc_id`: `doc0142` | `score`: `0.5230` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tên gọi này bắt nguồn từ từ nár trong tiếng Quenya, có nghĩa là lửa. Chiếc nhẫn này còn được gọi là Narya Vĩ đại, Nhẫn Lửa, Nhẫn Đỏ và Người Nhóm Lửa (The Kindler).

---

## 2. `nq_test697` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** một vòng tự quay hoàn chỉnh của Trái Đất mất bao lâu
- **Câu hỏi gốc:** how long is one full rotation of the earth
- **Đáp án chuẩn (`ground_truth`):** about 24 hours
- **Tài liệu đích (`target_doc_ids`):** `doc0002`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Một vòng tự quay hoàn chỉnh của Trái Đất mất khoảng 24 giờ khi đo theo Mặt Trời (ngày Mặt Trời), và mất 23 giờ, 56 phút và 4 giây khi đo theo các ngôi sao cố định (ngày thiên văn).
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán phản ánh chính xác đáp án chuẩn và được hỗ trợ hoàn toàn bởi thông tin cung cấp trong doc0002.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): 23 giờ, 56 phút và 4 giây
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): 23 giờ, 56 phút và 4 giây xét theo các ngôi sao, hoặc khoảng 24 giờ xét theo Mặt Trời.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Một vòng tự quay hoàn chỉnh của Trái Đất xét theo các ngôi sao (ngày thiên văn) mất 23 giờ, 56 phút và 4 giây, trong khi một vòng tự quay hoàn chỉnh xét theo Mặt Trời (ngày Mặt Trời) mất khoảng 24 giờ.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0002` | `score`: `0.7374` | ✅ `[CHỨA ĐÁP ÁN]`
> Trái Đất tự quay một vòng trong khoảng 24 giờ xét theo Mặt Trời, nhưng là mỗi 23 giờ, 56 phút và 4 giây xét theo các ngôi sao (xem bên dưới). Tốc độ tự quay của Trái Đất đang chậm dần một chút theo thời gian; do đó, một ngày trong quá khứ ngắn hơn. Điều này là do tác động thủy triều của Mặt Trăng lên sự tự quay của Trái Đất. Đồng hồ nguyên tử cho thấy một ngày hiện đại dài hơn khoảng 1.7 mili-giây so với một thế kỷ trước,[1] làm tăng dần tần suất điều chỉnh giờ UTC bằng giây nhuận. Phân tích các ghi chép thiên văn học lịch sử cho thấy xu hướng chậm lại 2.3 mili-giây mỗi thế kỷ kể từ thế kỷ thứ 8 TCN.[2]

**Chunk 2** — `doc_id`: `doc0039` | `score`: `0.5471` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trước sự kiện này, chưa có hiện tượng nhật thực nào có thể quan sát được trên toàn bộ phần đất liền liên tục của Hoa Kỳ kể từ ngày 8 tháng 6 năm 1918; và kể từ nhật thực tháng 2 năm 1979 mới lại có hiện tượng nhật thực toàn phần quan sát được từ một nơi nào đó trên đất liền Hoa Kỳ.[6] Đường đi của vùng nhật thực toàn phần quét qua 14 tiểu bang, và phần còn lại của Hoa Kỳ quan sát được nhật thực một phần.[6] Diện tích đường đi của vùng nhật thực toàn phần chiếm khoảng 16 phần trăm diện tích Hoa Kỳ,[7] với phần lớn diện tích này nằm trên đại dương chứ không phải đất liền. Vùng bóng của sự kiện bắt đầu bao phủ đất liền tại bờ biển Oregon dưới dạng nhật thực một phần vào lúc 4:05 chiều UTC (9:05 sáng PDT), với pha nhật thực toàn phần bắt đầu tại đó vào lúc 5:16 chiều UTC (10:16 sáng PDT); phạm vi bao phủ đất liền của nhật thực toàn phần kết thúc dọc theo bờ biển South Carolina vào khoảng 6:44 chiều UTC (2:44 chiều

**Chunk 3** — `doc_id`: `doc0039` | `score`: `0.5413` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...ning tại đó lúc 5:16 chiều UTC (10:16 sáng PDT); phạm vi phủ trên đất liền của nhật thực toàn phần kết thúc dọc theo bờ biển South Carolina vào khoảng 6:44 chiều UTC (2:44 chiều EDT).[6] Khả năng quan sát dưới dạng nhật thực một phần tại Honolulu, Hawaii bắt đầu vào lúc bình minh lúc 4:20 chiều UTC (6:20 sáng HST) và kết thúc trước 5:25 chiều UTC (7:25 sáng HST).[8]

**Chunk 4** — `doc_id`: `doc0092` | `score`: `0.5252` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ... vào mùa đông năm sau nó đã dịu xuống, và đến tháng 12 năm 1349 tình hình dần trở lại tương đối bình thường.[39] Dịch bệnh đã mất khoảng 500 ngày để lan khắp cả nước.[40]

**Chunk 5** — `doc_id`: `doc0061` | `score`: `0.5244` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Các nhà Ai Cập học tin rằng kim tự tháp này được xây dựng làm lăng mộ cho pharaoh Ai Cập thuộc Vương triều thứ Tư là Khufu (thường được Hy Lạp hóa thành "Cheops") và được thi công trong khoảng thời gian 20 năm. Tể tướng của Khufu, Hemiunu (còn gọi là Hemon), được một số người cho là kiến trúc sư của Đại Kim tự tháp.[2] Người ta cho rằng, khi xây dựng, Đại Kim tự tháp ban đầu cao 280 cubit Hoàng gia Ai Cập (146.5 mét (480.6 ft)), nhưng do xói mòn và thiếu mất phần đỉnh chóp (pyramidion), chiều cao hiện tại của nó là 138.8 mét (455.4 ft). Mỗi cạnh đáy dài 440 cubit, tức 230.4 mét (755.9 ft). Khối lượng của kim tự tháp ước tính khoảng 5.9 triệu tấn. Thể tích, bao gồm cả gò đất đá bên trong, vào khoảng 2,500,000 mét khối (88,000,000 ft khối).[3]

---

## 3. `nq_test2174` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** ghim được thả trên Google Maps dùng để làm gì
- **Câu hỏi gốc:** what is a dropped pin on google maps for
- **Đáp án chuẩn (`ground_truth`):** marks locations in Google Maps *(aliases: marks locations)*
- **Tài liệu đích (`target_doc_ids`):** `N/A`
- **Retrieval (`dense`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Ghim được thả (dropped pin) trên Google Maps là một dấu đánh dấu trực quan dùng để xác định và tương tác với một vị trí địa lý cụ thể, đặc biệt khi vị trí đó không có địa chỉ chính thức hoặc thông tin doanh nghiệp. Bằng cách nhấn giữ trên bản đồ, người dùng có thể "thả" một chiếc ghim để lấy tọa độ vĩ độ và kinh độ chính xác của điểm đó. Tính năng này cho phép người dùng nhận chỉ đường đến vị trí đó, chia sẻ tọa độ chính xác với người khác, lưu vị trí vào danh sách của mình hoặc tìm kiếm các địa điểm đáng chú ý ở gần đó.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán giải thích chính xác và toàn diện mục đích sử dụng của ghim được thả, khớp với đáp án chuẩn. Tuy nhiên, nguồn truy xuất hầu như không chứa thông tin nào về mục đích và chức năng của ghim được thả, nghĩa là dự đoán hoàn toàn dựa trên kiến thức bên ngoài và không trung thành với các tài liệu được cung cấp.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Ghim được thả dùng để đánh dấu một vị trí cụ thể trên Google Maps nhằm nhận chỉ đường, chia sẻ vị trí, xem chi tiết địa chỉ hoặc lưu lại để tham khảo sau.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Ngữ cảnh được cung cấp không chứa câu trả lời.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `1.00`): Ghim được thả trên Google Maps được dùng để đánh dấu một vị trí cụ thể trên bản đồ, cho phép người dùng xem địa chỉ của điểm đó, nhận chỉ đường đến hoặc đi từ điểm đó, chia sẻ tọa độ hoặc lưu vị trí để tham khảo về sau.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0003` | `score`: `0.7338` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Google đã sử dụng biểu tượng chiếc ghim trong các chiến dịch tiếp thị trực tuyến và in ấn truyền thống cho Google Maps. Chiếc ghim được hiển thị như một phần của biểu tượng ứng dụng di động Google Maps, trên một bản đồ cách điệu cùng với chữ cái in hoa "G" đại diện cho "Google."

**Chunk 2** — `doc_id`: `doc0114` | `score`: `0.5054` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Một số tòa nhà bê tông cốt thép ở Hiroshima đã được xây dựng rất kiên cố do nguy cơ động đất ở Nhật Bản, và khung kết cấu của chúng đã không bị sụp đổ mặc dù nằm khá gần tâm vụ nổ. Vì quả bom phát nổ trên không, sức nổ hướng xuống dưới nhiều hơn là sang ngang, đây là nguyên nhân chính giúp Nhà xúc tiến Công nghiệp Tỉnh (Prefectural Industrial Promotional Hall), ngày nay thường được biết đến là Vòm Genbaku (Vòm Bom nguyên tử), tồn tại. Tòa nhà này do kiến trúc sư người Séc Jan Letzel thiết kế và xây dựng, và chỉ cách tâm chấn mặt đất (ground zero) 150 m (490 ft).

**Chunk 3** — `doc_id`: `doc0190` | `score`: `0.4950` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Khi ở vị trí chính giữa (hướng 12 giờ), quy luật (pan law) có thể được thiết kế để gửi đều −3, −4.5 hoặc −6 decibel (dB) đến mỗi bus. "Tín hiệu đi qua cả hai kênh với âm lượng bằng nhau khi núm xoay cân bằng (pan pot) chỉ thẳng lên trên."[1] Nếu hai bus đầu ra sau đó được gộp lại thành tín hiệu đơn âm (monaural), thì quy luật cân bằng -6 dB là lý tưởng. Nếu hai bus đầu ra vẫn giữ ở dạng âm thanh nổi (stereo), thì quy luật -3 dB là lý tưởng. Quy luật −4.5 dB ở chính giữa là sự dung hòa giữa hai mức trên. Khi xoay hết núm điều chỉnh pan sang một bên, tín hiệu nguồn sẽ được gửi với cường độ tối đa (0 dB) đến một bus (kênh trái hoặc kênh phải) và cường độ bằng không (−∞ dB) đến bus còn lại.

**Chunk 4** — `doc_id`: `doc0114` | `score`: `0.4902` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...biết đến là Vòm Genbaku (Vòm Bom nguyên tử). Tòa nhà này do kiến trúc sư người Séc Jan Letzel thiết kế và xây dựng, và chỉ cách tâm chấn mặt đất 150 m (490 ft). Di tích này được đặt tên là Đài tưởng niệm Hòa bình Hiroshima và được công nhận là Di sản Thế giới của UNESCO vào năm 1996 bất chấp sự phản đối của Hoa Kỳ và Trung Quốc, những nước bày tỏ sự dè dặt với lý do các quốc gia châu Á khác mới là những nước chịu tổn thất lớn nhất về nhân mạng và tài sản, và việc tập trung vào Nhật Bản thiếu góc nhìn lịch sử.[149] Vụ ném bom đã gây ra các đám cháy lan nhanh qua những ngôi nhà bằng gỗ và giấy. Cũng như ở các thành phố khác của Nhật Bản, các vành đai cản lửa tỏ ra không hiệu quả.[150] Những đám cháy dữ dội bùng phát đã thiêu rụi mọi thứ trong bán kính 2 kilômét (1.2 dặm).[151]

**Chunk 5** — `doc_id`: `doc0041` | `score`: `0.4893` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mercedes-Benz G-Class, đôi khi được gọi là G-Wagen (viết tắt của Geländewagen, nghĩa là "xe địa hình việt dã"), là một mẫu SUV hạng sang cỡ trung dẫn động bốn bánh do Magna Steyr (trước đây là Steyr-Daimler-Puch) sản xuất tại Áo và do Mercedes-Benz phân phối. Ở một số thị trường nhất định, mẫu xe này được bán dưới tên Puch là Puch G. G-Wagen đặc trưng bởi kiểu dáng vuông vức và kết cấu thân xe trên khung rời (body-on-frame). Xe sử dụng ba bộ vi sai khóa hoàn toàn, là một trong số ít các mẫu xe có tính năng này. Bất chấp sự ra mắt của mẫu xe dự kiến thay thế là dòng SUV khung liền khối Mercedes-Benz GL-Class vào năm 2006, G-Class vẫn tiếp tục được sản xuất và là một trong những mẫu Mercedes-Benz được sản xuất lâu đời nhất trong lịch sử của Daimler, kéo dài 35 năm. Chỉ có Unimog vượt qua được con số này.[4]

---

## 4. `nq_test1624` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** đội Astros đã đấu với ai trong lần gần nhất họ vào World Series
- **Câu hỏi gốc:** who did the astros play last time they were in the world series
- **Đáp án chuẩn (`ground_truth`):** White Sox *(aliases: Los Angeles Dodgers)*
- **Tài liệu đích (`target_doc_ids`):** `doc0005, doc0006`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.80` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Lần gần nhất Houston Astros góp mặt tại World Series là vào năm 2022, nơi họ thi đấu với đội Philadelphia Phillies.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Câu dự đoán khẳng định rằng Astros đã đấu với Philadelphia Phillies vào năm 2022, điều này không được nguồn truy xuất hỗ trợ (nguồn chỉ đề cập đến kỳ World Series năm 2017 gặp Los Angeles Dodgers) và cũng không khớp với Đáp án chuẩn được cung cấp.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Philadelphia Phillies
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Los Angeles Dodgers
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Philadelphia Phillies

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0005` | `score`: `0.6915` | ✅ `[CHỨA ĐÁP ÁN]`
> ...Sox và Astros đều góp mặt trong cuộc đua tranh suất Wild Card cho đến những tuần cuối cùng của mùa giải, với White Sox kết thúc với 90 trận thắng, còn Astros với 82 trận thắng. White Sox có lần đầu tiên góp mặt ở vòng playoff kể từ sau năm 2005 vào năm 2008, trong khi Astros không trở lại vòng postseason cho đến năm 2015, mùa giải thứ ba của họ với tư cách là một đội thuộc American League, và không trở lại World Series cho đến năm 2017, mùa giải thứ năm của họ tại American League.

**Chunk 2** — `doc_id`: `doc0006` | `score`: `0.6735` | ✅ `[CHỨA ĐÁP ÁN]`
> ...per Bowl XX và chức vô địch World Series của chính Chicago Cubs vào năm 2016, tất cả các đội thể thao của Chicago đều đã giành được ít nhất một chức vô địch lớn kể từ năm 1985. Trong khi đó, bản thân Astros đã trở lại World Series vào năm 2017, nhưng lần này với tư cách là một đội thuộc American League (AL), nơi họ đánh bại Los Angeles Dodgers sau bảy trận đấu, mang về chức vô địch thể thao chuyên nghiệp đầu tiên cho Houston kể từ khi Houston Dynamo giành hai chức vô địch MLS liên tiếp vào các năm 2006–07.

**Chunk 3** — `doc_id`: `doc0005` | `score`: `0.6382` | ✅ `[CHỨA ĐÁP ÁN]`
> Không đội nào tiến vào vòng post-season năm 2006, nhưng World Series 2006 một lần nữa chứng kiến cuộc đối đầu giữa các đội từ phân khu American League Central và National League Central, lần này đại diện lần lượt là Detroit Tigers và St. Louis Cardinals. Cardinals giành chức vô địch World Series sau năm trận đấu, qua đó huấn luyện viên Tony La Russa trở thành huấn luyện viên thứ hai vô địch World Series ở cả hai giải American League và National League, trước đó ông từng dẫn dắt Oakland Athletics giành chức vô địch World Series 1989. Cả White Sox và Astros đều nằm trong cuộc đua tranh suất Wild Card cho đến những tuần cuối cùng của mùa giải, với White Sox kết thúc với 90 trận thắng và Astros với 82 trận thắng.

**Chunk 4** — `doc_id`: `doc0006` | `score`: `0.5460` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Đây là chức vô địch thể thao chuyên nghiệp đầu tiên của thành phố Chicago kể từ khi Chicago Fire giành MLS Cup '98 (diễn ra bốn tháng sau chức vô địch NBA lần thứ sáu của Chicago Bulls trong năm đó). Chức vô địch thể thao lớn tiếp theo của Chicago đến vào năm 2010, khi đội Chicago Blackhawks của giải NHL chấm dứt cơn khát danh hiệu Stanley Cup kéo dài 49 năm. Cùng với chiến thắng của Chicago Bears tại Super Bowl XX và chức vô địch World Series của chính Chicago Cubs vào năm 2016, tất cả các đội thể thao của Chicago đều đã giành được ít nhất một chức vô địch lớn kể từ năm 1985.

**Chunk 5** — `doc_id`: `doc0058` | `score`: `0.5398` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Sanders chơi bóng bầu dục Mỹ chủ yếu ở vị trí hậu vệ biên (cornerback), đồng thời kiêm vai trò trả bóng phát bóng (kick returner), trả bóng đá phạt (punt returner) và thỉnh thoảng là tiền đạo bắt bóng (wide receiver). Ông thi đấu tại Giải Bóng bầu dục Quốc gia (NFL) cho các đội Atlanta Falcons, San Francisco 49ers, Dallas Cowboys, Washington Redskins và Baltimore Ravens, giành chức vô địch Super Bowl cùng cả 49ers lẫn Cowboys. Là một cầu thủ sân ngoài (outfielder) trong môn bóng chày, ông thi đấu chuyên nghiệp cho New York Yankees, Atlanta Braves, Cincinnati Reds và San Francisco Giants, và tham dự World Series 1992 cùng Braves. Ông theo học tại Đại học Bang Florida (Florida State University), nơi ông hai lần được vinh danh All-American ở môn bóng bầu dục, đồng thời cũng chơi bóng chày và thi đấu điền kinh.

---

## 5. `nq_test385` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** ai đã đánh bại đội quân La Mã cuối cùng còn lại ở châu Âu
- **Câu hỏi gốc:** who defeated the last remaining roman army in europe
- **Đáp án chuẩn (`ground_truth`):** Goths
- **Tài liệu đích (`target_doc_ids`):** `doc0007`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Danh tính của đội quân La Mã "cuối cùng" phụ thuộc vào bối cảnh lịch sử: 
1. Vào năm **476 SCN**, lực lượng của Đế chế Tây La Mã tại Ý đã bị **Odoacer**, một thủ lĩnh người Giéc-manh, đánh bại và ông đã phế truất vị hoàng đế Tây La Mã cuối cùng là Romulus Augustulus. 
2. Vào năm **486 SCN**, tàn dư cuối cùng của quyền lực La Mã tại Gaul (Lãnh địa Soissons) đã bị quốc vương người Frank là **Clovis I** đánh bại. 
3. Vào năm **1453 SCN**, đội quân La Mã cuối cùng của Đế chế Đông La Mã (Byzantine) đã bị **Đế chế Ottoman** dưới sự chỉ huy của Sultan Mehmed II đánh bại trong sự kiện Constantinople thất thủ.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.30` | Correctness = `0.00`
- **Lý do Judge chấm:** Câu dự đoán không xác định được người Goth, vốn là đáp án được nêu trong Đáp án chuẩn. Hơn nữa, phần lớn các chi tiết được cung cấp trong câu dự đoán (như Clovis I vào năm 486 SCN và Đế chế Ottoman vào năm 1453 SCN) không có trong Nguồn truy xuất, mặc dù việc Odoacer phế truất Romulus vào năm 476 có được đề cập một phần.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Syagrius
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Đội quân La Mã cuối cùng còn lại ở châu Âu thường được coi là đã bị đánh bại vào năm 486 SCN trong trận Soissons, nơi Clovis I, quốc vương của người Frank, đánh bại Syagrius, vị chỉ huy La Mã cuối cùng ở Gaul (thường được gọi là "Vua của người La Mã"). Mặc dù trận Adrianople vào năm 378 SCN là một đòn giáng thảm khốc đối với quân đội La Mã, thất bại của Syagrius mới đánh dấu sự sụp đổ hoàn toàn của quyền lực quân sự La Mã có tổ chức tại các tỉnh phía Tây.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0007` | `score`: `0.6487` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...các vùng lãnh thổ phía Tây vốn vẫn có thể được mô tả là thuộc La Mã. Các bộ tộc man di xâm lược đã thiết lập quyền lực riêng của họ trên phần lớn khu vực của Đế chế Tây La Mã. Dù tính chính danh của đế chế này còn tồn tại thêm nhiều thế kỷ nữa và ảnh hưởng văn hóa của nó vẫn còn đến ngày nay, Đế chế Tây La Mã không bao giờ còn đủ sức mạnh để trỗi dậy trở lại.

**Chunk 2** — `doc_id`: `doc0007` | `score`: `0.6203` | ✅ `[CHỨA ĐÁP ÁN]`
> Các mốc thời gian liên quan bao gồm năm 117 SCN, khi Đế chế đạt đến độ rộng lãnh thổ lớn nhất, và sự lên ngôi của Diocletian vào năm 284. Tuy nhiên, sự mất mát lãnh thổ lớn không thể đảo ngược bắt đầu vào năm 376 với cuộc xâm nhập quy mô lớn của người Goth và các tộc người khác. Năm 395, sau khi thắng hai cuộc nội chiến tàn khốc, Theodosius I qua đời, để lại một đội quân dã chiến đang sụp đổ và Đế chế—vẫn bị người Goth quấy nhiễu—bị chia cắt giữa hai người con trai bất tài của ông. Đến năm 476, khi Odoacer phế truất Hoàng đế Romulus, Hoàng đế Tây La Mã chỉ nắm giữ quyền lực quân sự, chính trị hoặc tài chính không đáng kể và không còn quyền kiểm soát thực chất đối với các vùng lãnh thổ rải rác ở phía Tây vốn vẫn có thể được mô tả là thuộc La Mã. Các bộ tộc man di xâm lược đã thiết lập quyền lực riêng của họ trên phần lớn khu vực của Đế chế Tây La Mã.

**Chunk 3** — `doc_id`: `doc0123` | `score`: `0.5584` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trong năm cuối cùng của cuộc chiến, phe Đồng minh đã chuẩn bị cho điều được dự báo sẽ là một cuộc đổ bộ đẫm máu vào đất liền Nhật Bản. Chiến dịch này được mở màn bằng một đợt ném bom thông thường và bom cháy đã phá hủy 67 thành phố của Nhật Bản. Chiến tranh tại châu Âu đã kết thúc khi Đức ký văn kiện đầu hàng vào ngày 8 tháng 5 năm 1945. Khi phe Đồng minh dồn toàn bộ sự chú ý sang Chiến tranh Thái Bình Dương, Nhật Bản cũng phải đối mặt với số phận tương tự. Phe Đồng minh đã kêu gọi lực lượng vũ trang Đế quốc Nhật Bản đầu hàng vô điều kiện trong Tuyên bố Potsdam ngày 26 tháng 7 năm 1945—nếu không sẽ phải chịu "sự hủy diệt nhanh chóng và hoàn toàn". Phía Nhật Bản đã phớt lờ tối hậu thư này và cuộc chiến tiếp tục diễn ra.

**Chunk 4** — `doc_id`: `doc0176` | `score`: `0.5355` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Khi chiếc nhẫn không còn, phép màu và vẻ đẹp của Lórien cũng phai tàn cùng những cây mallorn kỳ diệu (ngoại trừ cây mà Samwise Gamgee trồng ở Hobbiton), và vùng đất này dần thưa vắng dân cư, cho đến khi Arwen đến đó để qua đời vào năm F.A. 121 (Kỷ Đệ Tứ 121) thì nơi đây đã trở nên hoang vắng và đổ nát.

**Chunk 5** — `doc_id`: `doc0194` | `score`: `0.5305` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Ngay cả trước khi Đức Quốc xã đầu hàng vào ngày 8 tháng 5 năm 1945, các kế hoạch đã được triển khai cho chiến dịch lớn nhất của Chiến tranh Thái Bình Dương, Chiến dịch Downfall, cuộc đổ bộ của phe Đồng minh vào Nhật Bản.[9] Chiến dịch gồm hai phần: Chiến dịch Olympic và Chiến dịch Coronet. Dự kiến bắt đầu vào tháng 10 năm 1945, Olympic bao gồm một loạt cuộc đổ bộ của Tập đoàn quân số 6 Hoa Kỳ nhằm chiếm phần ba phía nam của Kyūshū, đảo chính cực nam của Nhật Bản.[10] Chiến dịch Olympic sẽ được tiếp nối vào tháng 3 năm 1946 bởi Chiến dịch Coronet, cuộc tấn công chiếm đồng bằng Kantō gần Tokyo trên đảo chính Honshū của Nhật Bản do các Tập đoàn quân số 1, số 8 và số 10 của Hoa Kỳ cùng một Quân đoàn Khối Thịnh vượng chung gồm các sư đoàn Úc, Anh và Canada thực hiện.

---

## 6. `nq_test2279` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** những ai đã tham gia vào Nội chiến Hoa Kỳ
- **Câu hỏi gốc:** who took part in the american civil war
- **Đáp án chuẩn (`ground_truth`):** nationalists of the Union
- **Tài liệu đích (`target_doc_ids`):** `doc0009`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Nội chiến Hoa Kỳ (1861–1865) chủ yếu diễn ra giữa **Liên bang** (**Union** – Hợp chúng quốc Hoa Kỳ, do Tổng thống Abraham Lincoln lãnh đạo) và **Liên minh miền Nam Hoa Kỳ** (**Confederate States of America**, do Tổng thống Jefferson Davis lãnh đạo). Liên bang gồm các bang miền Bắc và miền Tây, trong khi Liên minh miền Nam gồm 11 bang miền Nam ly khai.

Ngoài các lực lượng quân đội chính, các bên tham gia còn bao gồm:
*   **Các bang biên giới (Border States):** Công dân từ Delaware, Maryland, Kentucky và Missouri bị chia rẽ và chiến đấu cho cả hai phe.
*   **Các bộ lạc người Mỹ bản địa:** Các phe phái liên kết với phe Liên bang hoặc phe Liên minh miền Nam.
*   **Người Mỹ gốc Phi từng bị nô dịch:** Nhiều người phục vụ trong lực lượng Quân đội Da màu Hoa Kỳ (United States Colored Troops – USCT) của phe Liên bang, với khoảng 180,000 người tham gia.
*   **Tình nguyện viên nước ngoài:** Những cá nhân đến từ các quốc gia như Ireland, Đức và Vương quốc Anh phục vụ trong cả hai quân đội.
*   **Lực lượng không chính quy:** Nhiều nhóm du kích khác nhau, như "bushwhackers" và "jayhawkers", tham gia vào các cuộc xung đột cục bộ.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.30` | Correctness = `0.80`
- **Lý do Judge chấm:** Dự đoán xác định chính xác Liên bang (những người theo chủ nghĩa dân tộc của Liên bang) là một bên tham gia chủ chốt, cùng với Liên minh miền Nam và các nhóm khác, bao quát được đáp án chuẩn. Tuy nhiên, phần lớn các chi tiết được đưa ra trong dự đoán (như Jefferson Davis, các bang biên giới, các bộ lạc người Mỹ bản địa, USCT, tình nguyện viên nước ngoài và lực lượng du kích) không có trong nguồn truy xuất, dẫn đến điểm trung thực (faithfulness) thấp.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Nội chiến Hoa Kỳ diễn ra giữa Hợp chúng quốc Hoa Kỳ (Liên bang hay miền Bắc) và Liên minh miền Nam Hoa Kỳ (Liên minh hay miền Nam).
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Liên bang (những người theo chủ nghĩa dân tộc) và Liên minh miền Nam (những người ly khai).
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Nội chiến Hoa Kỳ diễn ra giữa Hợp chúng quốc Hoa Kỳ (Liên bang), bên vẫn trung thành với Hiến pháp Hoa Kỳ, và Liên minh miền Nam Hoa Kỳ (Liên minh), gồm các bang đã ly khai khỏi Liên bang.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0009` | `score`: `0.7065` | ✅ `[CHỨA ĐÁP ÁN]`
> Nội chiến Hoa Kỳ diễn ra tại Hoa Kỳ từ năm 1861 đến năm 1865. Hệ quả từ cuộc tranh cãi kéo dài về chế độ nô lệ, chiến tranh bùng nổ vào tháng 4 năm 1861, khi lực lượng Liên minh miền Nam tấn công Pháo đài Sumter (Fort Sumter) ở South Carolina, ngay sau khi Tổng thống Hoa Kỳ Abraham Lincoln nhậm chức. Những người theo chủ nghĩa dân tộc của Liên bang tuyên bố trung thành với Hiến pháp Hoa Kỳ. Họ đối đầu với những người ly khai thuộc Liên minh miền Nam, những người ủng hộ quyền của các bang trong việc mở rộng chế độ nô lệ.

**Chunk 2** — `doc_id`: `doc0146` | `score`: `0.5225` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tại mặt trận Thái Bình Dương, quân Đồng minh đã trở lại Philippines,[2] tái chiếm Miến Điện (Burma),[3] và tiến đánh Borneo.[4] Các cuộc tấn công được tiến hành nhằm tiêu hao lực lượng Nhật Bản còn lại ở Bougainville, New Guinea và Philippines.[5] Vào tháng 4 năm 1945, lực lượng Hoa Kỳ đổ bộ lên Okinawa, nơi giao tranh ác liệt kéo dài đến tháng 6. Trong quá trình đó, tỷ lệ thương vong giữa quân Nhật và quân Mỹ đã giảm từ 5:1 ở Philippines xuống còn 2:1 ở Okinawa.[1] Mặc dù một số binh sĩ Nhật Bản bị bắt làm tù binh, phần lớn đều chiến đấu đến khi tử trận hoặc tự sát. Gần 99% trong số 21,000 lính phòng thủ ở Iwo Jima đã thiệt mạng. Trong số 117,000 binh sĩ Okinawa và Nhật Bản phòng thủ tại Okinawa từ tháng 4 đến tháng 6 năm 1945, 94% đã thiệt mạng;[6] 7,401 binh sĩ Nhật Bản đã đầu hàng, một con số lớn chưa từng có tiền lệ.[7]

**Chunk 3** — `doc_id`: `doc0087` | `score`: `0.5219` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Bộ An ninh Nội địa Hoa Kỳ (Department of Homeland Security) được thành lập vào ngày 25 tháng 11 năm 2002 theo Đạo luật An ninh Nội địa năm 2002. Bộ này được lập ra nhằm hợp nhất các tổ chức thuộc nhánh hành pháp Hoa Kỳ liên quan đến "an ninh nội địa" vào một cơ quan cấp Nội các duy nhất. 22 cơ quan sau đây đã được sáp nhập vào bộ mới:[32]

**Chunk 4** — `doc_id`: `doc0165` | `score`: `0.5174` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Quân đội Nhật Bản không thể ngăn chặn các cuộc tấn công của quân Đồng minh và công tác chuẩn bị phòng thủ dân sự của đất nước tỏ ra không đầy đủ. Tiêm kích và pháo phòng không Nhật Bản gặp khó khăn khi đánh chặn các máy bay ném bom bay ở độ cao lớn.[47] Từ tháng 4 năm 1945, các máy bay đánh chặn của Nhật còn phải đối mặt với tiêm kích hộ tống của Mỹ đóng quân tại Iwo Jima và Okinawa.[48] Trong tháng đó, Không lực Lục quân Đế quốc Nhật Bản và Không lực Hải quân Đế quốc Nhật Bản đã ngừng nỗ lực đánh chặn các cuộc không kích nhằm bảo toàn máy bay tiêm kích để đối phó với cuộc đổ bộ dự kiến.[49] Đến giữa năm 1945, Nhật Bản chỉ thỉnh thoảng cho máy bay cất cánh khẩn cấp để đánh chặn từng chiếc B-29 đơn lẻ thực hiện các phi vụ trinh sát trên bầu trời nước này, nhằm tiết kiệm nguồn cung nhiên liệu.[50] Vào tháng 7 năm 1945, Nhật Bản có 1,156,000 thùng (US barrels)

**Chunk 5** — `doc_id`: `doc0194` | `score`: `0.5172` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...đảo Honshū bởi Tập đoàn quân số 1, số 8 và số 10 của Hoa Kỳ, cũng như Quân đoàn Khối Thịnh vượng chung (Commonwealth Corps) gồm các sư đoàn của Úc, Anh và Canada. Ngày mục tiêu được chọn để cho phép Olympic hoàn thành các mục tiêu của mình, để quân đội được tái triển khai từ châu Âu và để mùa đông Nhật Bản qua đi.[11]

---

## 7. `nq_test211` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** đội Eagles đã thi đấu trong một trận Super Bowl lần gần nhất vào khi nào
- **Câu hỏi gốc:** when did the eagles last play in a superbowl
- **Đáp án chuẩn (`ground_truth`):** 2017 season
- **Tài liệu đích (`target_doc_ids`):** `doc0010`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Philadelphia Eagles thi đấu trong một trận Super Bowl lần gần nhất vào ngày 12 tháng 2 năm 2023, tại Super Bowl LVII.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán không được nguồn truy xuất hỗ trợ, vì nguồn này chỉ đề cập đến tối đa mùa giải 2017, khiến dự đoán không trung thực với ngữ cảnh. Hơn nữa, dự đoán cũng không khớp với đáp án chuẩn được cung cấp là mùa giải 2017.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Ngày 12 tháng 2 năm 2023
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Eagles thi đấu trong một trận Super Bowl lần gần nhất vào mùa giải 2017 của họ (Super Bowl LII).
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Ngày 12 tháng 2 năm 2023

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0010` | `score`: `0.7418` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Đội Eagles vượt trội hoàn toàn so với phần còn lại của NFC và đã chứng minh điều đó ngay từ đầu. Sở hữu hàng công mạnh mẽ với sự góp mặt của McNabb, Owens và Brian Westbrook, cùng hàng thủ đầy uy lực được dẫn dắt bởi các cầu thủ Pro Bowl gồm Trotter, Brian Dawkins, Lito Sheppard và Michael Lewis, họ đã càn quét các đối thủ trên hành trình khởi đầu mùa giải với thành tích 13–1. Sau khi cho các cầu thủ đá chính nghỉ ngơi ở hai trận cuối, Eagles với thành tích 13–3 đã bay cao vượt qua Minnesota Vikings và Atlanta Falcons tại vòng play-off, giành vé dự Super Bowl XXXIX ở Jacksonville đối đầu với nhà đương kim vô địch New England Patriots. Trận đấu diễn ra vô cùng quyết liệt, nhưng Eagles đã để thua 24–21, khép lại mùa giải kỳ diệu của mình khi chỉ còn cách mục tiêu tối thượng đúng một lần ghi điểm.

**Chunk 2** — `doc_id`: `doc0010` | `score`: `0.7379` | ✅ `[CHỨA ĐÁP ÁN]`
> ...vô địch New England Patriots. Trận đấu diễn ra vô cùng quyết liệt, nhưng Eagles đã để thua 24–21, khép lại mùa giải kỳ diệu của mình khi chỉ còn cách mục tiêu tối thượng đúng một lần ghi điểm. Mùa giải này được xem là mùa giải thành công nhất của đội bóng cho đến trước mùa giải 2017 khi họ vô địch Super Bowl LII.

**Chunk 3** — `doc_id`: `doc0137` | `score`: `0.5429` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Theo phần ghi chú đi kèm đĩa CD tuyển tập các ca khúc hay nhất năm 2003 của họ, bài hát này được sáng tác khi Carrack, Capaldi và Schmit đang lên kế hoạch thành lập một ban nhạc cùng Don Felder và Max Carl vào cuối thập niên 1980 hoặc đầu thập niên 1990.[3] Ban nhạc có tên tạm thời là Malibu Men's Choir.[4] Dự án này không bao giờ thành hiện thực, vì vậy Schmit đã đề xuất bài hát cho album tái hợp của Eagles. Theo Felder, họ đã gửi băng thu thử cho người quản lý của Eagles là Irving Azoff, nhưng ông đã từ chối vì cho rằng bài hát chưa đủ hay.[5] Felder cảm thấy thật trớ trêu khi sau này Eagles lại thu âm một trong những bài hát từng bị từ chối đó.[6]

**Chunk 4** — `doc_id`: `doc0014` | `score`: `0.5306` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> "Love Will Keep Us Alive" là một bài hát do Jim Capaldi, Paul Carrack và Peter Vale sáng tác, được sản xuất bởi ban nhạc Eagles, Elliot Scheiner và Rob Jacobs. Ca khúc được Eagles biểu diễn lần đầu vào năm 1994, trong chuyến lưu diễn tái hợp "Hell Freezes Over" của họ, với phần hát chính do tay bass Timothy B. Schmit thể hiện.

**Chunk 5** — `doc_id`: `doc0058` | `score`: `0.5237` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Sanders chơi bóng bầu dục Mỹ chủ yếu ở vị trí hậu vệ biên (cornerback), đồng thời kiêm vai trò trả bóng phát bóng (kick returner), trả bóng đá phạt (punt returner) và thỉnh thoảng là tiền đạo bắt bóng (wide receiver). Ông thi đấu tại Giải Bóng bầu dục Quốc gia (NFL) cho các đội Atlanta Falcons, San Francisco 49ers, Dallas Cowboys, Washington Redskins và Baltimore Ravens, giành chức vô địch Super Bowl cùng cả 49ers lẫn Cowboys. Là một cầu thủ sân ngoài (outfielder) trong môn bóng chày, ông thi đấu chuyên nghiệp cho New York Yankees, Atlanta Braves, Cincinnati Reds và San Francisco Giants, và tham dự World Series 1992 cùng Braves. Ông theo học tại Đại học Bang Florida (Florida State University), nơi ông hai lần được vinh danh All-American ở môn bóng bầu dục, đồng thời cũng chơi bóng chày và thi đấu điền kinh.

---

## 8. `nq_test2579` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** sông Irk bắt nguồn và kết thúc ở đâu
- **Câu hỏi gốc:** where does the river irk start and finish
- **Đáp án chuẩn (`ground_truth`):** east of Royton *(aliases: the east of Royton)*
- **Tài liệu đích (`target_doc_ids`):** `doc0013`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Sông Irk bắt nguồn gần Royton (cụ thể là tại khu vực Công viên Đồng quê Tandle Hill) và kết thúc tại hợp lưu với sông Irwell ở trung tâm thành phố Manchester.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.70` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán trả lời đúng nơi con sông bắt nguồn và kết thúc, khớp với đáp án chuẩn và văn bản gốc. Tuy nhiên, nó bao gồm các chi tiết không được nguồn truy xuất hỗ trợ (cụ thể là đề cập đến "Tandle Hill Country Park"), điều này làm giảm điểm trung thực của câu trả lời.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Nó bắt nguồn gần Tandle Hill, Royton, và đổ vào sông Irwell ở trung tâm thành phố Manchester.
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Nó bắt nguồn ở phía đông Royton và kết thúc tại trung tâm thành phố Manchester, nơi nó hợp lưu với sông Irwell.
- **Answer Refinement** (EM = `1.00` | Faithfulness = `0.90` | Correctness = `1.00`): Sông Irk bắt nguồn ở phía đông Royton, thuộc Greater Manchester, và chảy về hướng tây qua Chadderton, Middleton và Blackley trước khi hợp lưu với sông Irwell ở trung tâm thành phố Manchester.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0013` | `score`: `0.6758` | ✅ `[CHỨA ĐÁP ÁN]`
> Nó bắt nguồn ở phía đông Royton và chảy về phía tây qua Chadderton, Middleton và Blackley trước khi hợp lưu với sông Irwell ở trung tâm thành phố Manchester.

**Chunk 2** — `doc_id`: `doc0078` | `score`: `0.5115` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Vùng Lưỡi liềm Màu mỡ (Fertile Crescent) bao gồm Lưỡng Hà (Mesopotamia), vùng đất nằm trong và xung quanh lưu vực sông Tigris và sông Euphrates; cùng vùng Levant, bờ biển phía đông của biển Địa Trung Hải. Các quốc gia ngày nay có phần lãnh thổ đáng kể nằm trong vùng Lưỡi liềm Màu mỡ gồm Iraq, Syria, Lebanon, Cyprus (Síp), Jordan, Israel, Palestine, Egypt (Ai Cập), cũng như phần rìa đông nam của Thổ Nhĩ Kỳ và các vùng rìa phía tây của Iran.[1][2]

**Chunk 3** — `doc_id`: `doc0092` | `score`: `0.5111` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trong nửa đầu năm 1349, Cái Chết Đen lan về phía bắc. Một mặt trận thứ hai mở ra khi bệnh dịch theo đường tàu thủy cập bến cửa sông Humber, từ đó lan ra cả phía nam và phía bắc.[35] Vào tháng 5, dịch bệnh tới York, và trong những tháng mùa hè tháng 6, tháng 7 và tháng 8, nó tàn phá miền bắc.[36] Một số hạt phía bắc, như Durham và Cumberland, từng là nạn nhân của các cuộc xâm nhập bạo lực từ người Scotland, và do đó đặc biệt dễ bị tổn thương trước sự tàn phá của bệnh dịch.[37] Bệnh dịch ít độc lực hơn vào những tháng mùa đông và lây lan chậm hơn.[38] Cái Chết Đen ở Anh đã tồn tại qua mùa đông năm 1348–49, nhưng sang mùa đông năm sau thì suy yếu, và đến tháng 12 năm 1349 tình hình dần trở lại trạng thái tương đối bình thường.[39] Căn bệnh này đã mất khoảng 500

**Chunk 4** — `doc_id`: `doc0092` | `score`: `0.5005` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ... vào mùa đông năm sau nó đã dịu xuống, và đến tháng 12 năm 1349 tình hình dần trở lại tương đối bình thường.[39] Dịch bệnh đã mất khoảng 500 ngày để lan khắp cả nước.[40]

**Chunk 5** — `doc_id`: `doc0067` | `score`: `0.4951` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Xa lộ Lincoln (Lincoln Highway) là một trong những tuyến đường cao tốc xuyên lục địa đầu tiên dành cho ô tô đi qua Hợp chúng quốc Hoa Kỳ.[1] Được doanh nhân người Indiana là Carl G. Fisher lên ý tưởng vào năm 1912 và chính thức khánh thành vào ngày 31 tháng 10 năm 1913, Xa lộ Lincoln chạy từ bờ biển này sang bờ biển khác, từ Quảng trường Thời đại (Times Square) ở thành phố New York về phía tây đến Công viên Lincoln (Lincoln Park) ở San Francisco, ban đầu đi qua 13 tiểu bang: New York, New Jersey, Pennsylvania, Ohio, Indiana, Illinois, Iowa, Nebraska, Colorado, Wyoming, Utah, Nevada và California. Năm 1915, đoạn "Colorado Loop" bị loại bỏ, và đến năm 1928, một đợt điều chỉnh tuyến đường đã chuyển hướng Xa lộ Lincoln đi qua mũi phía bắc của Tây Virginia. Do đó, có tổng cộng 14 tiểu bang, 128 quận và hơn 700 thành phố, thị trấn và làng mạc mà tuyến xa lộ này từng đi qua trong lịch sử của mình.

---

## 9. `nq_test22` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** mùa mới nhất của keeping up with the kardashians
- **Câu hỏi gốc:** latest season on keeping up with the kardashians
- **Đáp án chuẩn (`ground_truth`):** fourteen *(aliases: 14)*
- **Tài liệu đích (`target_doc_ids`):** `doc0015`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Mùa mới nhất và cũng là mùa cuối cùng của Keeping Up with the Kardashians là Mùa 20, phát sóng vào năm 2021.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán nêu rằng Mùa 20 là mùa mới nhất, điều này không được Nguồn truy xuất được cung cấp hỗ trợ (nguồn chỉ đề cập đến mười bốn mùa) và cũng không khớp với Đáp án chuẩn (mười bốn).

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): 20
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): 14
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): 20

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0015` | `score`: `0.7186` | ✅ `[CHỨA ĐÁP ÁN]`
> Tính đến ngày 10 tháng 12 năm 2017 (2017-12-10), 205 tập gốc của Keeping Up with the Kardashians đã được phát sóng, khép lại mười bốn mùa.

**Chunk 2** — `doc_id`: `doc0089` | `score`: `0.5609` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mùa thứ năm dự kiến sẽ bắt đầu phát sóng vào ngày 1 tháng 12 năm 2017, sau khi Marvel's Inhumans phát sóng xong các tập của mình, và kéo dài trong 22 tập.

**Chunk 3** — `doc_id`: `doc0080` | `score`: `0.5528` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mùa thứ mười chín của loạt phim Law & Order: Special Victims Unit ra mắt vào ngày 27 tháng 9 năm 2017.

**Chunk 4** — `doc_id`: `doc0035` | `score`: `0.5329` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> That '70s Show là một bộ phim hài tình huống (sitcom) lịch sử truyền hình của Mỹ, phát sóng lần đầu trên kênh Fox từ ngày 23 tháng 8 năm 1998 đến ngày 18 tháng 5 năm 2006. Loạt phim xoay quanh cuộc sống của một nhóm bạn tuổi thiếu niên sống tại thị trấn hư cấu Point Place, Wisconsin từ ngày 17 tháng 5 năm 1976 đến ngày 31 tháng 12 năm 1979.[1]

**Chunk 5** — `doc_id`: `doc0075` | `score`: `0.5186` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Lost in Space là một loạt phim truyền hình khoa học viễn tưởng của Mỹ, được tái hiện từ loạt phim cùng tên năm 1965 (bản thân loạt phim đó cũng được phóng tác từ tiểu thuyết năm 1812 The Swiss Family Robinson), theo chân những chuyến phiêu lưu của một gia đình những người khai phá không gian tiên phong khi con tàu của họ đi chệch hướng. Phim do Matt Sazama và Burk Sharpless viết kịch bản, gồm mười tập do Legendary Television, Synthesis Entertainment, Clickety-Clack Productions và Applebox Entertainment sản xuất, với Zack Estrin đảm nhận vai trò điều hành sản xuất (showrunner). Netflix phát hành loạt phim vào ngày 13 tháng 4 năm 2018.[1]

---

## 10. `nq_test1225` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** khi nào giải đấu ncaa trở nên quan trọng hơn giải nit
- **Câu hỏi gốc:** when did the ncaa tournament became more important than the nit
- **Đáp án chuẩn (`ground_truth`):** By the mid-1980s
- **Tài liệu đích (`target_doc_ids`):** `doc0017`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Giải đấu NCAA trở nên quan trọng hơn giải NIT trong thập niên 1970. Một bước ngoặt mang tính quyết định đã diễn ra vào năm 1970 khi NCAA cấm các đội tham gia cả hai giải đấu, buộc các đội bóng hàng đầu phải chọn giải NCAA làm điểm đến chính sau mùa giải. Sự chuyển dịch này càng được củng cố thêm nhờ việc NCAA mở rộng lên 32 đội vào năm 1975 và sự gia tăng phủ sóng truyền hình toàn quốc trong suốt thập kỷ đó.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán cho rằng sự chuyển dịch diễn ra vào thập niên 1970 và trích dẫn các sự kiện lịch sử (như lệnh cấm năm 1970 và việc mở rộng năm 1975) vốn không hề xuất hiện ở bất kỳ đâu trong các nguồn truy xuất được cung cấp. Hơn nữa, dự đoán mâu thuẫn trực tiếp với đáp án chuẩn, vốn nêu rằng quá trình chuyển đổi này hoàn tất vào giữa thập niên 1980.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): 1970
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Đầu thập niên 1950

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0017` | `score`: `0.7622` | ✅ `[CHỨA ĐÁP ÁN]`
> Làm trầm trọng thêm tình hình, để cắt giảm chi phí, giải NIT đã chuyển các vòng đầu ra khỏi Madison Square Garden vào năm 1977, tổ chức các trận đấu tại sân nhà của các đội cho đến những vòng sau. Điều này càng làm tổn hại đến uy tín của NIT, vừa khiến sự quan tâm đối với giải mang tính cục bộ theo vùng, vừa đẩy giải ra bên lề khi làm giảm sự gắn kết với Madison Square Garden.[40] Đến giữa thập niên 1980, quá trình chuyển đổi của giải thành một giải đấu hạng hai dành cho các đội yếu hơn đã hoàn tất.[40]

**Chunk 2** — `doc_id`: `doc0144` | `score`: `0.5553` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Giải đua hàng đầu của NASCAR là NASCAR Grand National Series đã tìm được nguồn tài trợ từ R.J. Reynolds Tobacco Company (RJR) vào đầu thập niên 1970, sau lệnh cấm quảng cáo thuốc lá trên truyền hình tại Hoa Kỳ. "Winston Cup" trở thành tên gọi của giải đấu, và sau đó một số giải khu vực khác thuộc NASCAR cũng được công ty thuốc lá này tài trợ (ví dụ như giải "Winston West"). Vào giữa thập niên 1970, một số chặng đua bắt đầu được phát sóng một phần trên truyền hình, thường là trong chương trình tạp kỹ thể thao Wide World of Sports của đài ABC. Dù Winston không thể chạy quảng cáo thương mại, tên của họ vẫn xuất hiện khắp màn ảnh truyền hình trong suốt các chặng đua.

**Chunk 3** — `doc_id`: `doc0170` | `score`: `0.5429` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trước thập niên 1970, phần lớn hoạt động quảng cáo thuốc lá là hợp pháp tại Hoa Kỳ và hầu hết các quốc gia châu Âu. Tại Hoa Kỳ, trong những năm 1950 và 1960, các thương hiệu thuốc lá thường xuyên tài trợ cho các chương trình truyền hình — nổi bật nhất là To Tell the Truth và I've Got a Secret.

**Chunk 4** — `doc_id`: `doc0217` | `score`: `0.5428` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Kể từ lần đầu tiên màu sơn tài trợ Đỏ, Vàng và Trắng của thương hiệu Gold Leaf thuộc Imperial Tobacco xuất hiện tại giải Monaco Grand Prix năm 1968,[92] các đội đua, tay đua và trường đua của Formula One (F1) trong nhiều năm đã phụ thuộc nặng nề vào nguồn hậu thuẫn tài chính từ các nhà tài trợ, và kể từ khi Gold Leaf gia nhập, ngành công nghiệp thuốc lá đã đóng vai trò chủ chốt trong việc tài trợ cho môn thể thao này suốt nhiều thập kỷ.[93] Năm 1976, Tây Đức khởi đầu xu hướng cấm tài trợ thuốc lá trong các giải đua xe, tiếp theo là Vương quốc Anh vào năm 1984, bắt đầu từ các chặng đua lớn và cấm nốt các hình thức tài trợ còn lại trong những năm sau đó. Năm 1992, Pháp cũng làm điều tương tự.[94] Khi luật chống hút thuốc bắt đầu siết chặt ở nhiều nơi trên thế giới, F1 lại càng trở thành một cơ hội quan trọng hơn để quảng bá các thương hiệu thuốc lá.

**Chunk 5** — `doc_id`: `doc0205` | `score`: `0.5375` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ... "có tầm quan trọng quốc tế" mà "nhiều khả năng sẽ dẫn đến việc sự kiện không được tổ chức tại Úc" nếu quảng cáo thuốc lá bị cấm. Một điều khoản trong Đạo luật cấm các sự kiện nộp đơn xin miễn trừ sau ngày 1 tháng 10 năm 2000, trừ khi trước đó đã được cấp phép miễn trừ. Đến năm 2006, điều này dẫn đến việc chỉ còn hai sự kiện đủ điều kiện – giải Australian Motorcycle Grand Prix và giải Australian Formula One Grand Prix. Một điều khoản tiếp theo đã tước bỏ quyền của Bộ trưởng trong việc cấp bất kỳ miễn trừ nào cho bất kỳ sự kiện nào diễn ra sau ngày 1 tháng 10 năm 2006: do đó, giải Australian Grand Prix năm 2007 không còn bất kỳ hình thức quảng cáo thuốc lá nào.

---

## 11. `nq_test3153` — [LỖI RETRIEVAL — MISS]

- **Câu hỏi (Tiếng Việt):** các sự kiện trong câu chuyện diễn ra ở đâu về mặt địa lý
- **Câu hỏi gốc:** where do the events in the story take place geographically
- **Đáp án chuẩn (`ground_truth`):** Persia
- **Tài liệu đích (`target_doc_ids`):** `doc0019`
- **Retrieval (`dense`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Bối cảnh địa lý phụ thuộc vào từng câu chuyện cụ thể:
* **The Great Gatsby:** West Egg, Long Island, New York.
* **Câu chuyện về Paul (Six Degrees of Separation):** Khu Upper East Side, thành phố New York.
* **Thank You for Your Service:** Kansas.
* **Tài liệu 3:** Bối cảnh của câu chuyện không được nêu rõ, chỉ cung cấp các địa điểm quay phim (Arizona và California).
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Độ trung thực (Faithfulness) là 1.0 vì dự đoán rút ra chính xác toàn bộ thông tin trực tiếp từ các tài liệu truy xuất được cung cấp. Độ chính xác (Correctness) là 0.0 vì dự đoán không xác định được đáp án chuẩn là Ba Tư (Persia).

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Vui lòng nêu rõ bạn đang đề cập đến câu chuyện nào, vì bối cảnh địa lý hoàn toàn phụ thuộc vào từng tác phẩm.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): West Egg trên đảo Long Island
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Bối cảnh địa lý phụ thuộc vào từng câu chuyện cụ thể: *Six Degrees of Separation* lấy bối cảnh ở khu Upper East Side của thành phố New York; *The Great Gatsby* lấy bối cảnh ở West Egg, Long Island; tác phẩm được mô tả trong Tài liệu 3 được quay tại Tucson, Arizona và Burbank, California; và câu chuyện trong Tài liệu 5 lấy bối cảnh tại Kansas.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0026` | `score`: `0.5801` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...kỹ năng. Vẻ ngoài thu hút của anh sớm khiến gia đình Kittredge cho anh ở nhờ, cho vay tiền và cảm thấy mãn nguyện trước những lời khen ngợi của anh dành cho lối sống xa hoa của họ. Màn kịch của Paul tiếp tục cho đến khi anh đưa một trai bao về nhà, khiến cảnh túng quẫn thật sự của anh bị phơi bày. Gia đình Kittredge bàng hoàng đuổi anh đi khi sự thật lộ ra rằng họ chỉ là những nạn nhân mới nhất trong trò lừa gạt mà Paul đã dùng để lấy lòng và bước chân vào nhiều gia đình thượng lưu dọc khu Upper East Side. Những mánh khóe của Paul trở thành giai thoại trong giới thượng lưu, những câu chuyện truyền miệng được đem ra bàn tán rôm rả tại các bữa tiệc cocktail của họ. Cuối cùng, Paul lại để lại ảnh hưởng sâu sắc lên rất nhiều người từng tiếp xúc với anh, gắn kết họ lại với nhau qua trải nghiệm chung đó.

**Chunk 2** — `doc_id`: `doc0094` | `score`: `0.5774` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> The Great Gatsby là tiểu thuyết năm 1925 của nhà văn Mỹ F. Scott Fitzgerald, xoay quanh một nhóm nhân vật sống tại thị trấn hư cấu West Egg trên hòn đảo Long Island trù phú vào mùa hè năm 1922. Câu chuyện chủ yếu xoay quanh nhà triệu phú trẻ bí ẩn Jay Gatsby cùng niềm đam mê viển vông và nỗi ám ảnh của anh dành cho người đẹp từng là tiểu thư thượng lưu Daisy Buchanan. Được xem là kiệt tác để đời của Fitzgerald, The Great Gatsby khai thác các chủ đề về sự suy đồi, chủ nghĩa lý tưởng, sự kháng cự trước thay đổi, biến động xã hội và lối sống xa hoa quá độ, khắc họa chân dung Kỷ nguyên Jazz (Jazz Age) hay Thập niên 20 sôi động (Roaring Twenties) — tác phẩm từng được ví như một câu chuyện cảnh tỉnh về Giấc mơ Mỹ.[1][2]

**Chunk 3** — `doc_id`: `doc0064` | `score`: `0.5545` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Toàn bộ các cảnh quay ngoại cảnh đều được thực hiện tại Old Tucson Studios ở Arizona và tại Công viên Quốc gia Saguaro gần đó, mặc dù trong một vài tập sau này có một số cảnh quay ở California và (trong mùa 3) tại Rừng Quốc gia Coronado ở phía nam Tucson. Các cảnh nội thất thường được quay tại phim trường truyền hình NBC ở Burbank, Los Angeles.[1]

**Chunk 4** — `doc_id`: `doc0095` | `score`: `0.5539` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Lấy bối cảnh tại Long Island trù phú năm 1922, The Great Gatsby mang đến một bức tranh lịch sử xã hội mang tính phê phán về nước Mỹ trong Thập niên 20 sôi động (Roaring Twenties) thông qua câu chuyện hư cấu của mình. Kỷ nguyên đó — nổi tiếng với sự thịnh vượng kinh tế chưa từng có, sự phát triển của nhạc jazz và văn hóa flapper, các công nghệ truyền thông mới (phim ảnh, phát thanh, âm nhạc thu âm) tạo nên một nền văn hóa đại chúng thực thụ; cùng nạn buôn lậu rượu và các hoạt động tội phạm khác — được khắc họa một cách đầy thuyết phục trong tiểu thuyết của Fitzgerald.

**Chunk 5** — `doc_id`: `doc0053` | `score`: `0.5395` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Sau 15 tháng trải qua chiến trường khốc liệt tại Iraq, người lính dày dạn huân chương Adam Schumann (Miles Teller) trở về quê nhà ở Kansas bên người vợ hết mực yêu thương là Saskia (Haley Bennett). Adam và Saskia có hai con nhỏ, một cô con gái và một cậu con trai sơ sinh chào đời khi Adam vẫn còn đang làm nhiệm vụ ở nước ngoài. Adam mắc hội chứng rối loạn căng thẳng sau sang chấn (PTSD), biểu hiện qua những cơn ác mộng và hồi tưởng ám ảnh thường xuyên, khiến vợ anh phải thuyết phục anh tìm sự giúp đỡ từ Bộ Cựu chiến binh vốn đang quá tải. Anh cũng nhận được sự an ủi từ hai người bạn từng chiến đấu cùng ở Iraq sống gần đó: Solo Aeiti (Beulah Koale), một người Mỹ gốc Samoa, và Billy Waller (Joe Cole) — người đã tự sát ngay trước mặt vị hôn thê của mình (Erin Darke) sau khi phát hiện cô đã lấy hết tiền bạc cùng đứa con của hai người và bỏ rơi anh.

---

## 12. `nq_test1730` — [LỖI RETRIEVAL — MISS]

- **Câu hỏi (Tiếng Việt):** Than đá tạo ra bao nhiêu năng lượng tại Hoa Kỳ?
- **Câu hỏi gốc:** how much energy does coal produce in the us
- **Đáp án chuẩn (`ground_truth`):** 16.5 quadrillion BTUs *(aliases: 30.4%)*
- **Tài liệu đích (`target_doc_ids`):** `N/A`
- **Retrieval (`dense`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Tính đến năm 2023, các nhà máy nhiệt điện than tại Hoa Kỳ đã sản xuất khoảng 665 tỷ kilowatt-giờ (kWh) điện năng, chiếm khoảng 16% tổng sản lượng điện quy mô tiện ích công cộng. Xét về tổng mức tiêu thụ năng lượng sơ cấp, than đá chiếm khoảng 8,1 triệu tỷ đơn vị nhiệt Anh (Btu). Đây là mức sụt giảm dài hạn đáng kể so với năm 2008, khi than đá cung cấp khoảng 48% lượng điện của Hoa Kỳ, chủ yếu do nguồn cung khí đốt tự nhiên gia tăng và sự phát triển của các nguồn năng lượng tái tạo.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán hoàn toàn dựa vào kiến thức bên ngoài và không được nguồn truy xuất được cung cấp hỗ trợ, vì nguồn này không chứa các số liệu thống kê năm 2023 được trích dẫn. Ngoài ra, các giá trị trong dự đoán (8,1 triệu tỷ BTU, 16%) không khớp với số liệu thực tế chuẩn là 16,5 triệu tỷ BTU (30,4%).

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Khoảng 665 tỷ kilowatt-giờ (kWh) mỗi năm, tương đương khoảng 16% tổng sản lượng điện quy mô tiện ích công cộng của Hoa Kỳ.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Vào năm 2023, than đá chiếm khoảng 16% tổng sản lượng điện quy mô tiện ích công cộng tại Hoa Kỳ.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0028` | `score`: `0.7217` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Do sự xuất hiện của khí đá phiến, mức tiêu thụ than đá đã giảm từ năm 2009.[13][6] Trong quý đầu tiên của năm 2012, việc sử dụng than đá để phát điện giảm mạnh hơn nữa, giảm 21% so với mức năm 2011. Theo Cơ quan Thông tin Năng lượng Hoa Kỳ (U.S. Energy Information Administration), công suất 27 gigawatt từ các tổ máy phát điện chạy than dự kiến sẽ ngừng hoạt động tại 175 nhà máy nhiệt điện than trong giai đoạn từ năm 2012 đến năm 2016.[14] Khí đốt tự nhiên ghi nhận mức tăng tương ứng, tăng thêm một phần ba so với năm 2011.[15] Tỷ trọng của than đá trong sản lượng điện giảm xuống còn chỉ hơn 36%.[15] Việc sử dụng than tiếp tục giảm nhanh đến hết tháng 11 năm 2015 với tỷ trọng khoảng 33,6%.[16]

**Chunk 2** — `doc_id`: `doc0039` | `score`: `0.5226` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trước sự kiện này, chưa có hiện tượng nhật thực nào có thể quan sát được trên toàn bộ phần đất liền liên tục của Hoa Kỳ kể từ ngày 8 tháng 6 năm 1918; và kể từ nhật thực tháng 2 năm 1979 mới lại có hiện tượng nhật thực toàn phần quan sát được từ một nơi nào đó trên đất liền Hoa Kỳ.[6] Đường đi của vùng nhật thực toàn phần quét qua 14 tiểu bang, và phần còn lại của Hoa Kỳ quan sát được nhật thực một phần.[6] Diện tích đường đi của vùng nhật thực toàn phần chiếm khoảng 16 phần trăm diện tích Hoa Kỳ,[7] với phần lớn diện tích này nằm trên đại dương chứ không phải đất liền. Vùng bóng của sự kiện bắt đầu bao phủ đất liền tại bờ biển Oregon dưới dạng nhật thực một phần vào lúc 4:05 chiều UTC (9:05 sáng PDT), với pha nhật thực toàn phần bắt đầu tại đó vào lúc 5:16 chiều UTC (10:16 sáng PDT); phạm vi bao phủ đất liền của nhật thực toàn phần kết thúc dọc theo bờ biển South Carolina vào khoảng 6:44 chiều UTC (2:44 chiều

**Chunk 3** — `doc_id`: `doc0048` | `score`: `0.5132` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Ví dụ, tại Hoa Kỳ, một đơn vị đồ uống tiêu chuẩn chứa khoảng 14 gam cồn.[1] Lượng này tương ứng với một ly bia 12 ounce chất lỏng Mỹ (350 ml), một ly rượu vang 12% dung tích 5 ounce chất lỏng Mỹ (150 ml), hoặc một ly rượu mạnh 1,5 ounce chất lỏng Mỹ (44 ml).[2][n 1]

**Chunk 4** — `doc_id`: `doc0070` | `score`: `0.5119` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tu chính án thứ Mười (Tu chính án X) của Hiến pháp Hoa Kỳ, thuộc Tuyên ngôn Nhân quyền (Bill of Rights), được phê chuẩn vào ngày 15 tháng 12 năm 1791.[1] Tu chính án này thể hiện nguyên tắc chủ nghĩa liên bang và quyền của các tiểu bang, qua đó ủng hộ chặt chẽ toàn bộ cấu trúc của Hiến pháp ban đầu của Hợp chúng quốc Hoa Kỳ, bằng cách quy định rằng chính phủ liên bang chỉ nắm giữ những quyền hạn được Hiến pháp Hoa Kỳ giao phó. Mọi quyền hạn còn lại đều được dành cho các tiểu bang hoặc người dân.

**Chunk 5** — `doc_id`: `doc0109` | `score`: `0.5090` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Năm 1964, báo cáo Smoking and Health: Report of the Advisory Committee to the Surgeon General of the United States (Hút thuốc và Sức khỏe: Báo cáo của Ủy ban Cố vấn gửi Tổng Y sĩ Hoa Kỳ) được công bố. Báo cáo dựa trên hơn 7000 bài báo khoa học cho thấy mối liên hệ giữa việc sử dụng thuốc lá với bệnh ung thư và các bệnh khác. Báo cáo này đã dẫn đến các đạo luật yêu cầu dán nhãn cảnh báo trên các sản phẩm thuốc lá và hạn chế quảng cáo thuốc lá. Khi những quy định này bắt đầu có hiệu lực, hoạt động tiếp thị thuốc lá trở nên tinh vi hơn, và một số quảng cáo được thiết kế để thu hút trẻ em, đặc biệt là những quảng cáo có hình ảnh nhân vật Joe Camel, dẫn đến sự gia tăng nhận thức và tỷ lệ bắt đầu hút thuốc ở trẻ em.[16] Tuy nhiên, các biện pháp hạn chế đã có tác động đến tỷ lệ bỏ thuốc ở người trưởng thành, với mức độ sử dụng giảm đến mức tính đến năm 2004, gần một nửa số người Mỹ từng hút thuốc đã bỏ thuốc.[17]

---

## 13. `nq_test2200` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** sasuke bao nhiêu tuổi khi gia tộc của cậu qua đời
- **Câu hỏi gốc:** how old was sasuke when his clan died
- **Đáp án chuẩn (`ground_truth`):** seven
- **Tài liệu đích (`target_doc_ids`):** `doc0037`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Sasuke Uchiha 7 tuổi khi gia tộc của cậu bị chính anh trai mình là Itachi Uchiha thảm sát.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán nêu chính xác rằng Sasuke đã 7 tuổi, khớp với đáp án chuẩn và được hỗ trợ trực tiếp bởi tài liệu doc0037 trong nguồn truy xuất.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): 7
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Bảy
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): 7

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0037` | `score`: `0.7871` | ✅ `[CHỨA ĐÁP ÁN]`
> ...những chuyển động ở tốc độ siêu phàm.[46][47] Sau này người ta mới tiết lộ rằng Sasuke là người sống sót duy nhất của gia tộc Uchiha từng rất hùng mạnh ở Konohagakure. Ở tuổi lên bảy, cậu đã sống sót sau vụ thảm sát gia tộc do anh trai mình là Itachi gây ra; Itachi tha mạng cho Sasuke vì cho rằng cậu không đáng để giết.[48] Sasuke tìm kiếm những đối thủ chiến đấu mạnh mẽ để tự khẳng định rằng sức mạnh của mình đang ngày càng tăng lên.[49]

**Chunk 2** — `doc_id`: `doc0037` | `score`: `0.7444` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Sasuke được giới thiệu ở chương thứ ba của bộ manga Naruto với tư cách là một ninja trẻ tuổi được phân vào Đội 7 cùng với Naruto Uzumaki và Sakura Haruno.[43] Bộ ba này được huấn luyện dưới sự hướng dẫn của Kakashi Hatake.[44] Mặc dù Sasuke khá khép kín và khó gần, cậu dần bắt đầu quan tâm đến Naruto và Sakura.[45] Trong một nhiệm vụ, Sasuke đã thức tỉnh Sharingan — năng lực huyết kế giới hạn của gia tộc cậu giúp nhìn thấu ảo thuật — cho phép cậu học theo những chuyển động gần như không thể nhận thấy với tốc độ siêu phàm.[46][47] Sau này người ta tiết lộ rằng Sasuke là người sống sót duy nhất của gia tộc Uchiha từng rất hùng mạnh ở Konohagakure.

**Chunk 3** — `doc_id`: `doc0084` | `score`: `0.5341` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Độ tuổi trung vị khi nhậm chức tổng thống là 55 tuổi 3 tháng. Đây cũng là độ tuổi của Lyndon B. Johnson vào thời điểm ông tuyên thệ nhậm chức. Người trẻ tuổi nhất đảm nhận chức vụ này là Theodore Roosevelt, người trở thành tổng thống ở tuổi 42 năm, 322 ngày sau vụ ám sát William McKinley; người lớn tuổi nhất là Donald Trump, ở tuổi 70 năm, 220 ngày khi nhậm chức. Người trẻ tuổi nhất được bầu làm tổng thống là John F. Kennedy, ở tuổi 43 năm, 163 ngày vào ngày bầu cử; người lớn tuổi nhất là Ronald Reagan, ở tuổi 73 năm, 274 ngày vào thời điểm ông đắc cử nhiệm kỳ thứ hai.

**Chunk 4** — `doc_id`: `doc0054` | `score`: `0.5254` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trẻ tập đi (toddler) là trẻ từ 12 đến 36 tháng tuổi.[1][2][3] Những năm tháng tập đi là giai đoạn phát triển mạnh mẽ về nhận thức, cảm xúc và xã hội. Từ này bắt nguồn từ "to toddle", nghĩa là đi lại chập chững, giống như một đứa trẻ ở độ tuổi này.[4]

**Chunk 5** — `doc_id`: `doc0177` | `score`: `0.5079` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Những người dưới mặt đất kể lại rằng họ nhìn thấy một "pika" (ピカ) — một tia chớp sáng chói — tiếp theo là tiếng "don" (ドン) — một tiếng nổ vang dội.[143] Khoảng 70.000–80.000 người, tức khoảng 30% dân số Hiroshima, đã thiệt mạng do vụ nổ và trận bão lửa sau đó,[144][145] và khoảng 70.000 người khác bị thương.[146] Có thể có tới 20.000 quân nhân Nhật Bản đã thiệt mạng.[147] Các cuộc khảo sát của Hoa Kỳ ước tính rằng 4,7 dặm vuông (12 km2) của thành phố đã bị phá hủy. Giới chức Nhật Bản xác định rằng 69% số tòa nhà ở Hiroshima bị phá hủy và 6–7% khác bị hư hại.[148]

---

## 14. `nq_test2894` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** ai là cơ thủ bi-a vĩ đại nhất mọi thời đại
- **Câu hỏi gốc:** who was the greatest pool player of all time
- **Đáp án chuẩn (`ground_truth`):** Efren Manalang Reyes
- **Tài liệu đích (`target_doc_ids`):** `doc0040`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Mặc dù không có sự đồng thuận khách quan tuyệt đối, Efren "The Magician" Reyes được các nhà phân tích, người hâm mộ và các cơ thủ chuyên nghiệp công nhận rộng rãi là cơ thủ bi-a vĩ đại nhất mọi thời đại nhờ sự toàn diện, thiên tài chiến thuật và thành công ở nhiều nội dung thi đấu khác nhau. Những cơ thủ huyền thoại khác, chẳng hạn như Willie Mosconi và Ralph Greenleaf, cũng thường xuyên được nhắc đến là vĩ đại nhất, đặc biệt khi tiêu chí được giới hạn ở các nội dung cụ thể như bi-a thẳng (straight pool) hoặc sự thống trị lịch sử trong các thời kỳ trước.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.60` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định đúng Efren Reyes là cơ thủ bi-a vĩ đại nhất mọi thời đại, khớp trực tiếp với đáp án chuẩn. Tuy nhiên, xét về tính trung thực, mặc dù các phát biểu về Efren Reyes được tài liệu doc0040 hỗ trợ, những chi tiết đề cập đến Willie Mosconi và Ralph Greenleaf không có trong các nguồn truy xuất được cung cấp.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Willie Mosconi
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Efren Reyes
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Efren Reyes được xem rộng rãi là cơ thủ bi-a vĩ đại nhất mọi thời đại nhờ thành công chưa từng có của ông, bao gồm hơn 70 danh hiệu quốc tế và việc trở thành cơ thủ đầu tiên giành chức vô địch thế giới ở hai nội dung bi-a khác nhau.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0040` | `score`: `0.7392` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...nhà vô địch, hai lần vô địch World Pool League và 14 lần vô địch Derby City Classic – bao gồm kỷ lục chưa từng có với năm danh hiệu Master of the Table. Bằng việc đánh bại Earl Strickland tại giải đấu Color of Money lần đầu tiên vào năm 1996, Reyes đã mang về giải thưởng tiền mặt lớn nhất cho một giải đơn lẻ trong lịch sử bi-a.[1] Nhiều nhà phân tích, người hâm mộ cùng các cơ thủ đương đại và cựu cơ thủ coi Reyes là cơ thủ bi-a vĩ đại nhất mọi thời đại.[2][3]

**Chunk 2** — `doc_id`: `doc0040` | `score`: `0.6572` | ✅ `[CHỨA ĐÁP ÁN]`
> Efren Manalang Reyes, OLD, PLH (sinh ngày 26 tháng 8 năm 1954), biệt danh "The Magician" (Ảo thuật gia) và "Bata", là một cơ thủ bi-a chuyên nghiệp người Philippines. Với hơn 70 danh hiệu quốc tế, Reyes là cơ thủ đầu tiên giành chức vô địch thế giới ở hai nội dung bi-a khác nhau. Trong số vô vàn danh hiệu của mình, Reyes từng bốn lần vô địch World Eight-ball Champion, vô địch WPA World Nine-ball Champion năm 1999, ba lần vô địch US Open, hai lần vô địch World Pool League và 14 lần vô địch Derby City Classic – bao gồm kỷ lục chưa từng có với năm danh hiệu Master of the Table.

**Chunk 3** — `doc_id`: `doc0025` | `score`: `0.5046` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Cốt truyện của bộ phim được lấy cảm hứng từ câu chuyện có thật của David Hampton, một kẻ lừa đảo và trộm cắp đã thuyết phục được nhiều người vào thập niên 1980 rằng hắn là con trai của nam diễn viên Sidney Poitier. Nhà biên kịch John Guare là bạn của Inger McCabe Elliott và chồng bà là Osborn Elliott. Vào tháng 10 năm 1983, Hampton đến căn hộ của gia đình Elliott ở New York và họ cho phép hắn ngủ qua đêm. Sáng hôm sau, Inger phát hiện Hampton đang nằm trên giường cùng một người đàn ông khác và sau đó đã gọi cảnh sát. Vợ chồng nhà Elliott kể lại câu chuyện này cho Guare nghe và nhiều năm sau, nó đã truyền cảm hứng để ông viết nên vở kịch.[4][5]

**Chunk 4** — `doc_id`: `doc0141` | `score`: `0.5004` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Các nhà tài trợ thuốc lá lớn khác trong môn thể thao này từ thập niên 1980 đến thập niên 2000 bao gồm Players Ltd., KOOL và Hollywood. Các công ty thuốc lá không khói cũng tài trợ cho một số đội đua, với việc Foyt có mối liên kết lâu dài với Copenhagen, và Skoal cũng xuất hiện trên các xe đua trong thập niên 1980.

**Chunk 5** — `doc_id`: `doc0044` | `score`: `0.4933` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Cool Hand Luke là một bộ phim chính kịch về nhà tù của Mỹ phát hành năm 1967 do Stuart Rosenberg đạo diễn,[3] có sự tham gia diễn xuất chính của Paul Newman và George Kennedy trong một màn trình diễn đoạt giải Oscar. Newman vào vai nhân vật chính Luke, một tù nhân tại trại giam ở Florida từ chối khuất phục trước hệ thống cai trị.

---

## 15. `nq_test429` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** bối cảnh thời gian của tác phẩm The Turn of the Screw diễn ra khi nào
- **Câu hỏi gốc:** when does the turn of the screw take place
- **Đáp án chuẩn (`ground_truth`):** 1898
- **Tài liệu đích (`target_doc_ids`):** `doc0043`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Câu chuyện của *The Turn of the Screw* diễn ra vào giữa thập niên 1890, kéo dài từ mùa hè đến cuối mùa thu tại một điền trang nông thôn tên là Bly, tọa lạc ở Essex, Anh.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.30`
- **Lý do Judge chấm:** Tính trung thực: Nguồn truy xuất được cung cấp chỉ đề cập đến năm xuất bản (1898) của *The Turn of the Screw* và không chứa thông tin nào về thời điểm hay địa điểm diễn ra câu chuyện (giữa thập niên 1890, Bly, Essex).
Tính chính xác: Dự đoán nêu là "giữa thập niên 1890" thay vì mốc thời gian thực tế chuẩn là "1898", mặc dù có chỉ ra một thập kỷ gần tương đồng.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Vào giữa thế kỷ 19, trong thời kỳ Victoria.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.50`): Câu chuyện diễn ra vào cuối thế kỷ 19, cụ thể là vào giữa thập niên 1890.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0043` | `score`: `0.7272` | ✅ `[CHỨA ĐÁP ÁN]`
> The Turn of the Screw, được xuất bản lần đầu vào năm 1898, là một tiểu thuyết ngắn (novella) do Henry James sáng tác. Câu chuyện, thuộc thể loại gothic và truyện ma, lần đầu tiên xuất hiện dưới dạng đăng nhiều kỳ trên tạp chí Collier's Weekly (27 tháng 1 – 16 tháng 4 năm 1898). Vào tháng 10 năm 1898, tác phẩm được in trong cuốn sách The Two Magics do Macmillan xuất bản tại Thành phố New York và Heinemann xuất bản tại London.

**Chunk 2** — `doc_id`: `doc0094` | `score`: `0.5539` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> The Great Gatsby là tiểu thuyết năm 1925 của nhà văn Mỹ F. Scott Fitzgerald, xoay quanh một nhóm nhân vật sống tại thị trấn hư cấu West Egg trên hòn đảo Long Island trù phú vào mùa hè năm 1922. Câu chuyện chủ yếu xoay quanh nhà triệu phú trẻ bí ẩn Jay Gatsby cùng niềm đam mê viển vông và nỗi ám ảnh của anh dành cho người đẹp từng là tiểu thư thượng lưu Daisy Buchanan. Được xem là kiệt tác để đời của Fitzgerald, The Great Gatsby khai thác các chủ đề về sự suy đồi, chủ nghĩa lý tưởng, sự kháng cự trước thay đổi, biến động xã hội và lối sống xa hoa quá độ, khắc họa chân dung Kỷ nguyên Jazz (Jazz Age) hay Thập niên 20 sôi động (Roaring Twenties) — tác phẩm từng được ví như một câu chuyện cảnh tỉnh về Giấc mơ Mỹ.[1][2]

**Chunk 3** — `doc_id`: `doc0035` | `score`: `0.5415` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> That '70s Show là một bộ phim hài tình huống (sitcom) lịch sử truyền hình của Mỹ, phát sóng lần đầu trên kênh Fox từ ngày 23 tháng 8 năm 1998 đến ngày 18 tháng 5 năm 2006. Loạt phim xoay quanh cuộc sống của một nhóm bạn tuổi thiếu niên sống tại thị trấn hư cấu Point Place, Wisconsin từ ngày 17 tháng 5 năm 1976 đến ngày 31 tháng 12 năm 1979.[1]

**Chunk 4** — `doc_id`: `doc0095` | `score`: `0.5335` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Lấy bối cảnh tại Long Island trù phú năm 1922, The Great Gatsby mang đến một bức tranh lịch sử xã hội mang tính phê phán về nước Mỹ trong Thập niên 20 sôi động (Roaring Twenties) thông qua câu chuyện hư cấu của mình. Kỷ nguyên đó — nổi tiếng với sự thịnh vượng kinh tế chưa từng có, sự phát triển của nhạc jazz và văn hóa flapper, các công nghệ truyền thông mới (phim ảnh, phát thanh, âm nhạc thu âm) tạo nên một nền văn hóa đại chúng thực thụ; cùng nạn buôn lậu rượu và các hoạt động tội phạm khác — được khắc họa một cách đầy thuyết phục trong tiểu thuyết của Fitzgerald.

**Chunk 5** — `doc_id`: `doc0092` | `score`: `0.5271` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trong nửa đầu năm 1349, Cái Chết Đen lan về phía bắc. Một mặt trận thứ hai mở ra khi bệnh dịch theo đường tàu thủy cập bến cửa sông Humber, từ đó lan ra cả phía nam và phía bắc.[35] Vào tháng 5, dịch bệnh tới York, và trong những tháng mùa hè tháng 6, tháng 7 và tháng 8, nó tàn phá miền bắc.[36] Một số hạt phía bắc, như Durham và Cumberland, từng là nạn nhân của các cuộc xâm nhập bạo lực từ người Scotland, và do đó đặc biệt dễ bị tổn thương trước sự tàn phá của bệnh dịch.[37] Bệnh dịch ít độc lực hơn vào những tháng mùa đông và lây lan chậm hơn.[38] Cái Chết Đen ở Anh đã tồn tại qua mùa đông năm 1348–49, nhưng sang mùa đông năm sau thì suy yếu, và đến tháng 12 năm 1349 tình hình dần trở lại trạng thái tương đối bình thường.[39] Căn bệnh này đã mất khoảng 500

---

## 16. `nq_test2531` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** những đặc điểm đặc trưng của động vật được phân loại là động vật có xương sống bao gồm
- **Câu hỏi gốc:** distinctive characteristics of animals classified as vertebrates include
- **Đáp án chuẩn (`ground_truth`):** backbones *(aliases: have a vertebral column)*
- **Tài liệu đích (`target_doc_ids`):** `N/A`
- **Retrieval (`dense`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Những đặc điểm đặc trưng của động vật được phân loại là động vật có xương sống bao gồm sự hiện diện của **cột sống** (vertebral column/xương sống) bảo vệ tủy sống, **hộp sọ** (cranium) chứa não bộ, **hệ thần kinh trung ương phức tạp**, **bộ xương trong** (endoskeleton) cấu tạo từ xương hoặc sụn, **hệ tuần hoàn kín** với tim nhiều ngăn, **các hệ cơ quan chuyên hóa** (như hệ hô hấp, tiêu hóa và bài tiết), và sự hình thành các **tế bào mào thần kinh** (neural crest cells) trong giai đoạn phôi thai.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định đúng cột sống (xương sống) theo yêu cầu của đáp án chuẩn. Tuy nhiên, không có thông tin nào trong dự đoán được rút ra từ hoặc được hỗ trợ bởi nguồn truy xuất đã cung cấp, vốn bao gồm các tài liệu hoàn toàn không liên quan.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Một cột sống, một hộp sọ và một bộ xương trong.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `1.00`): Những đặc điểm đặc trưng của động vật được phân loại là động vật có xương sống bao gồm sự hiện diện của cột sống (xương sống) hoặc dây sống (notochord), dây thần kinh lưng rỗng, khe mang (pharyngeal slits) và đuôi sau hậu môn ở một giai đoạn nào đó trong quá trình phát triển của chúng.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0147` | `score`: `0.5090` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> cơ quan kế hoạch hóa của chính phủ. Một hệ thống tương tự được gọi là "kinh tế thị trường định hướng xã hội chủ nghĩa" đã hình thành ở Việt Nam sau công cuộc Đổi Mới năm 1986. Hệ thống này thường được mô tả là "chủ nghĩa tư bản nhà nước" thay vì chủ nghĩa xã hội thị trường bởi vì không có mức độ tự quản đáng kể nào của người lao động trong các doanh nghiệp, bởi vì các doanh nghiệp nhà nước giữ lại lợi nhuận thay vì phân phối cho lực lượng lao động hoặc chính phủ, và bởi vì nhiều doanh nghiệp hoạt động trên thực tế như các doanh nghiệp tư nhân. Lợi nhuận này không tài trợ cho cổ tức xã hội để mang lại lợi ích cho toàn dân, cũng không thuộc về người lao động của các doanh nghiệp đó.

**Chunk 2** — `doc_id`: `doc0169` | `score`: `0.5082` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Chủ nghĩa tư bản phúc lợi (welfare capitalism) đề cập đến một nền kinh tế tư bản chủ nghĩa bao gồm các chính sách công ủng hộ việc cung cấp rộng rãi các dịch vụ phúc lợi xã hội. Cơ chế kinh tế này bao gồm một thị trường tự do và sự chiếm ưu thế của các doanh nghiệp thuộc sở hữu tư nhân trong nền kinh tế, nhưng nhà nước cung cấp các dịch vụ phúc lợi phổ cập nhằm nâng cao quyền tự chủ của cá nhân và tối đa hóa sự bình đẳng. Các ví dụ về chủ nghĩa tư bản phúc lợi đương đại bao gồm mô hình chủ nghĩa tư bản Bắc Âu (Nordic model) thịnh hành ở Bắc Âu.[8]

**Chunk 3** — `doc_id`: `doc0113` | `score`: `0.5068` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Chủ nghĩa tư bản Anglo-Saxon đề cập đến hình thức chủ nghĩa tư bản chiếm ưu thế ở các quốc gia nói tiếng Anh và tiêu biểu là nền kinh tế Hoa Kỳ. Nó đối lập với các mô hình chủ nghĩa tư bản châu Âu như mô hình thị trường xã hội lục địa và mô hình Bắc Âu. Chủ nghĩa tư bản Anglo-Saxon chỉ một chế độ chính sách kinh tế vĩ mô và cấu trúc thị trường vốn phổ biến ở các nền kinh tế nói tiếng Anh. Trong số những đặc điểm này là mức thuế suất thấp, thị trường tài chính cởi mở hơn, mức độ bảo vệ thị trường lao động thấp hơn và một nhà nước phúc lợi ít hào phóng hơn, tránh các cơ chế thương lượng tập thể thường thấy trong các mô hình chủ nghĩa tư bản ở châu Âu lục địa và Bắc Âu.[9]

**Chunk 4** — `doc_id`: `doc0038` | `score`: `0.5066` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Thespis là một người hát các bài tụng ca dithyramb (những bài ca về các câu chuyện thần thoại có điệp khúc hợp xướng). Ông được ghi nhận là người đã giới thiệu một phong cách mới, trong đó một ca sĩ hoặc diễn viên thể hiện lời thoại của từng nhân vật riêng lẻ trong câu chuyện, phân biệt giữa các nhân vật bằng cách sử dụng các mặt nạ khác nhau.

**Chunk 5** — `doc_id`: `doc0027` | `score`: `0.5031` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tương tự như các Viên chức chủ tọa của Lok Sabha và Rajya Sabha, Hội đồng Lập pháp (Legislative Assembly) và Hội đồng Lập pháp Thượng viện (Legislative Council) cũng có các Viên chức chủ tọa. Hội đồng Lập pháp có Chủ tịch (Speaker) và Phó Chủ tịch (Deputy Speaker), còn Hội đồng Lập pháp Thượng viện có Chủ tịch (Chairman) và Phó Chủ tịch (Deputy Chairman). Họ được bầu từ trong số các thành viên của Viện.

---

## 17. `nq_test1108` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** truyền hình xuất hiện ở mỹ khi nào
- **Câu hỏi gốc:** when did television come out in the us
- **Đáp án chuẩn (`ground_truth`):** 928, *(aliases: uly 2, 1928,)*
- **Tài liệu đích (`target_doc_ids`):** `doc0050`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `False` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Truyền hình tại Hoa Kỳ xuất hiện theo từng giai đoạn: các buổi phát sóng thử nghiệm bắt đầu vào ngày 2 tháng 7 năm 1928, với giấy phép đài phát sóng đầu tiên được cấp cho C. F. Jenkins. Công nghệ này sau đó được giới thiệu tới công chúng tại Hội chợ Thế giới New York năm 1939, và hoạt động phát sóng truyền hình thương mại chính thức được cấp phép bắt đầu vào ngày 1 tháng 7 năm 1941.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.50` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định đúng ngày 2 tháng 7 năm 1928 là ngày bắt đầu, khớp với đáp án chuẩn. Tuy nhiên, dù mốc năm 1928 và C. F. Jenkins được doc0050 hỗ trợ, các chi tiết về Hội chợ Thế giới New York năm 1939 và ngày 1 tháng 7 năm 1941 lại không có trong các nguồn truy xuất được cung cấp, làm giảm điểm độ trung thực của dự đoán.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Truyền hình lần đầu tiên được giới thiệu tại Hoa Kỳ ở Hội chợ Thế giới New York năm 1939, và hoạt động phát sóng thương mại chính thức bắt đầu vào ngày 1 tháng 7 năm 1941.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Ngày 2 tháng 7 năm 1928
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.75` | Correctness = `1.00`): Hoạt động phát sóng truyền hình công cộng tại Hoa Kỳ bắt đầu dưới dạng thử nghiệm vào ngày 2 tháng 7 năm 1928, với dịch vụ phát sóng theo lịch trình định kỳ đầu tiên từ đài W3XK ở Wheaton, Maryland. Hoạt động phát sóng truyền hình thương mại định kỳ tại Hoa Kỳ bắt đầu muộn hơn, vào năm 1939.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0050` | `score`: `0.7052` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> P>Dịch vụ truyền hình theo lịch trình định kỳ đầu tiên tại Hoa Kỳ bắt đầu vào ngày 2 tháng 7 năm 1928, sớm hơn Vương quốc Anh mười lăm tháng. Ủy ban Phát thanh Liên bang (Federal Radio Commission) đã cấp phép cho C. F. Jenkins phát sóng từ đài thử nghiệm W3XK ở Wheaton, Maryland, một vùng ngoại ô của Washington, D.C. Trong ít nhất mười tám tháng đầu tiên, các hình ảnh bóng đen 48 dòng từ phim điện ảnh đã được phát sóng, mặc dù bắt đầu từ mùa hè năm 1929 ông thỉnh thoảng phát sóng ở chế độ nửa sắc (halftones).[149][150]

**Chunk 2** — `doc_id`: `doc0170` | `score`: `0.5858` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trước thập niên 1970, phần lớn hoạt động quảng cáo thuốc lá là hợp pháp tại Hoa Kỳ và hầu hết các quốc gia châu Âu. Tại Hoa Kỳ, trong những năm 1950 và 1960, các thương hiệu thuốc lá thường xuyên tài trợ cho các chương trình truyền hình — nổi bật nhất là To Tell the Truth và I've Got a Secret.

**Chunk 3** — `doc_id`: `doc0035` | `score`: `0.5529` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> That '70s Show là một bộ phim hài tình huống (sitcom) lịch sử truyền hình của Mỹ, phát sóng lần đầu trên kênh Fox từ ngày 23 tháng 8 năm 1998 đến ngày 18 tháng 5 năm 2006. Loạt phim xoay quanh cuộc sống của một nhóm bạn tuổi thiếu niên sống tại thị trấn hư cấu Point Place, Wisconsin từ ngày 17 tháng 5 năm 1976 đến ngày 31 tháng 12 năm 1979.[1]

**Chunk 4** — `doc_id`: `doc0144` | `score`: `0.5465` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Giải đua hàng đầu của NASCAR là NASCAR Grand National Series đã tìm được nguồn tài trợ từ R.J. Reynolds Tobacco Company (RJR) vào đầu thập niên 1970, sau lệnh cấm quảng cáo thuốc lá trên truyền hình tại Hoa Kỳ. "Winston Cup" trở thành tên gọi của giải đấu, và sau đó một số giải khu vực khác thuộc NASCAR cũng được công ty thuốc lá này tài trợ (ví dụ như giải "Winston West"). Vào giữa thập niên 1970, một số chặng đua bắt đầu được phát sóng một phần trên truyền hình, thường là trong chương trình tạp kỹ thể thao Wide World of Sports của đài ABC. Dù Winston không thể chạy quảng cáo thương mại, tên của họ vẫn xuất hiện khắp màn ảnh truyền hình trong suốt các chặng đua.

**Chunk 5** — `doc_id`: `doc0201` | `score`: `0.5434` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Những lời kêu gọi hạn chế quảng cáo đầu tiên xuất hiện vào năm 1962 từ Hiệp hội Y khoa Hoàng gia (Royal College of Physicians), cơ quan đã nêu bật các vấn đề sức khỏe và khuyến nghị ban hành luật nghiêm ngặt hơn đối với việc bán và quảng cáo các sản phẩm thuốc lá. Năm 1971, một thỏa thuận giữa chính phủ và ngành công nghiệp thuốc lá đã dẫn đến việc đưa các cảnh báo sức khỏe lên tất cả bao thuốc lá. Tất cả quảng cáo thuốc lá điếu trên truyền hình đã bị cấm vào ngày 1 tháng 8 năm 1965, mặc dù quảng cáo thuốc lá sợi và xì gà vẫn tiếp tục cho đến năm 1991.[56][57]

---

## 18. `nq_test2284` — [LỖI RETRIEVAL — MISS]

- **Câu hỏi (Tiếng Việt):** ai là nghệ sĩ được nghe nhiều nhất trên spotify
- **Câu hỏi gốc:** who is the most played artist on spotify
- **Đáp án chuẩn (`ground_truth`):** Justin Bieber *(aliases: Ed Sheeran)*
- **Tài liệu đích (`target_doc_ids`):** `N/A`
- **Retrieval (`dense`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Câu trả lời tùy thuộc vào tiêu chí cụ thể: **The Weeknd** hiện là nghệ sĩ có lượng người nghe hàng tháng cao nhất trên Spotify, trong khi **Taylor Swift** là nghệ sĩ được phát trực tuyến nhiều nhất mọi thời đại xét theo tổng lượt phát tích lũy trên toàn bộ danh mục âm nhạc của cô.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Nguồn truy xuất không chứa bất kỳ thông tin nào về Spotify hoặc các nghệ sĩ được đề cập trong dự đoán, dẫn đến điểm trung thực là 0.0. Dự đoán nêu tên The Weeknd và Taylor Swift, không khớp với đáp án thực tế chuẩn là Justin Bieber (hoặc Ed Sheeran), dẫn đến điểm chính xác là 0.0.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): The Weeknd
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): The Weeknd

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0071` | `score`: `0.5358` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> "Make You Feel My Love" là một ca khúc do Bob Dylan sáng tác, nằm trong album Time Out of Mind (1997) của ông. Ca khúc lần đầu tiên được phát hành thương mại bởi Billy Joel với tựa đề "To Make You Feel My Love", trước khi phiên bản của Dylan ra mắt vào cuối năm đó. Kể từ đó, bài hát đã được nhiều nghệ sĩ hát lại và gặt hái thành công thương mại cho các nghệ sĩ thu âm như Adele, Garth Brooks, Bryan Ferry, Kelly Clarkson và Ane Brun. Hai bản hát lại của ca khúc này (một của Garth Brooks và một của Trisha Yearwood) đã xuất hiện trong nhạc phim của bộ phim năm 1998 Hope Floats.[1] Sau đó Dylan cũng phát hành bài hát này dưới dạng đĩa đơn.

**Chunk 2** — `doc_id`: `doc0085` | `score`: `0.5069` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Đã có 62 cuộc thi được tổ chức, với một người chiến thắng mỗi năm ngoại trừ cuộc thi năm 1969 có bốn nước đồng hạng nhất. Hai mươi bảy quốc gia khác nhau đã từng giành chiến thắng tại cuộc thi. Thụy Sĩ chiến thắng cuộc thi đầu tiên vào năm 1956. Quốc gia có số lần chiến thắng cao nhất là Ireland, với bảy lần. Người duy nhất từng chiến thắng nhiều hơn một lần với tư cách nghệ sĩ biểu diễn là Johnny Logan của Ireland, người đã thể hiện ca khúc "What's Another Year" năm 1980 và "Hold Me Now" năm 1987. Logan cũng là một trong năm nhạc sĩ duy nhất từng viết nhiều hơn một ca khúc chiến thắng ("Hold Me Now" năm 1987 và "Why Me?" năm 1992 do Linda Martin trình bày).[3] Thành tích đặc biệt này giúp Logan trở thành người duy nhất sở hữu ba chiến thắng tại Eurovision, với tư cách ca sĩ, nhạc sĩ hoặc cả hai.

**Chunk 3** — `doc_id`: `doc0138` | `score`: `0.5060` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> "Can't Help Falling in Love" là một bản pop ballad do ca sĩ người Mỹ Elvis Presley thu âm bản gốc và được phát hành bởi Gladys Music, công ty xuất bản của Presley. Ca khúc do Hugo Peretti, Luigi Creatore và George David Weiss sáng tác.[2] Giai điệu bài hát dựa trên "Plaisir d'amour",[4] một bản tình ca nổi tiếng của Jean-Paul-Égide Martini (1784). Bài hát đã xuất hiện trong bộ phim năm 1961 của Presley mang tên Blue Hawaii. Trong bốn thập kỷ tiếp theo, ca khúc đã được nhiều nghệ sĩ khác thu âm lại, bao gồm Tom Smothers, nhóm nhạc pop Thụy Điển A-Teens, và nhóm nhạc reggae Anh UB40 với phiên bản năm 1993 từng đứng đầu các bảng xếp hạng tại Hoa Kỳ và Vương quốc Anh.

**Chunk 4** — `doc_id`: `doc0213` | `score`: `0.5055` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trước khi các chiết áp chỉnh vị trí âm thanh (pan pot) ra đời, "một công tắc ba nấc được sử dụng để phân bổ kênh âm thanh sang đầu ra bên trái, đầu ra bên phải, hoặc cả hai (chính giữa)".[4] Phổ biến trên các bảng xếp hạng Billboard suốt giữa và cuối thập niên 1960, những ví dụ điển hình bao gồm ca khúc "Strawberry Fields Forever" của The Beatles và "Purple Haze" của Jimi Hendrix.[5] Trong bài "A Day In The Life" của The Beatles, giọng hát của Lennon được chuyển hẳn sang bên phải ở hai khổ đầu tiên, sang khổ thứ ba được chuyển vào giữa rồi sang hẳn bên trái, và chuyển sang bên trái ở khổ cuối cùng, trong khi ở đoạn chuyển tiếp (bridge) giọng hát của McCartney được chuyển hẳn sang bên phải.[6][7]

**Chunk 5** — `doc_id`: `doc0102` | `score`: `0.5041` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> "Fishin' in the Dark" là một ca khúc do Wendy Waldman và Jim Photoglo sáng tác và được nhóm nhạc đồng quê Mỹ The Nitty Gritty Dirt Band thu âm. Bài hát được phát hành vào tháng 6 năm 1987 như đĩa đơn thứ hai trích từ album Hold On của họ.[1] Ca khúc đã đạt vị trí quán quân trên các bảng xếp hạng nhạc đồng quê của Hoa Kỳ và Canada. Đây là đĩa đơn quán quân thứ ba của ban nhạc trên các bảng xếp hạng nhạc đồng quê Hoa Kỳ và là đĩa đơn thứ hai tại Canada. Sau khi được phát hành dưới dạng tải kỹ thuật số, ca khúc đã bán được hơn một triệu bản kỹ thuật số tính đến năm 2015.[2] Bài hát được hiệp hội RIAA chứng nhận đĩa Bạch kim vào ngày 12 tháng 9 năm 2014.[3]

---

## 19. `nq_test65` — [LỖI RETRIEVAL — MISS]

- **Câu hỏi (Tiếng Việt):** trụ sở chính phủ được chuyển đến tòa nhà quốc hội (Capitol) khi nào
- **Câu hỏi gốc:** when was the seat moved to the capitol
- **Đáp án chuẩn (`ground_truth`):** November 17, 1800 *(aliases: 1800, December 1800)*
- **Tài liệu đích (`target_doc_ids`):** `N/A`
- **Retrieval (`dense`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Các tài liệu được cung cấp không chứa thông tin về thời điểm trụ sở được chuyển đến tòa nhà quốc hội (capitol).
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán phản ánh trung thực việc nguồn truy xuất không chứa thông tin liên quan để trả lời câu hỏi. Tuy nhiên, vì không đưa ra được ngày tháng thực tế chuẩn nên dự đoán này không chính xác.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `1.00` | Faithfulness = `N/A` | Correctness = `1.00`): Ngày 17 tháng 11 năm 1800
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `1.00` | Faithfulness = `0.00` | Correctness = `1.00`): Quốc hội Hoa Kỳ họp phiên đầu tiên tại Tòa nhà Quốc hội Hoa Kỳ (U.S. Capitol) vào ngày 17 tháng 11 năm 1800.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0099` | `score`: `0.5696` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Công trình ban đầu được hoàn thành vào năm 691 CN theo lệnh của Khalip Umayyad Abd al-Malik trong cuộc Nội chiến Hồi giáo lần thứ hai (Second Fitna), được xây dựng trên nền ngôi đền La Mã thờ thần Jupiter Capitolinus, vốn trước đó lại được xây trên nền Đền thờ Do Thái thứ hai bị phá hủy trong Cuộc vây hãm Jerusalem của người La Mã năm 70 CN. Mái vòm nguyên thủy bị sập vào năm 1015 và được xây dựng lại vào năm 1022–23. Đền Vòm Đá (Dome of the Rock) về cốt lõi là một trong những công trình kiến trúc Hồi giáo lâu đời nhất còn tồn tại.[2]

**Chunk 2** — `doc_id`: `doc0012` | `score`: `0.5393` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tọa lạc tại Madison, cách tòa nhà nghị viện tiểu bang khoảng một dặm, khuôn viên chính của trường đại học nằm một phần trên eo đất giữa Hồ Mendota và Hồ Monona. Khuôn viên chính bao gồm 933 mẫu Anh (378 ha) đất, trong khi toàn bộ khuôn viên, bao gồm các trạm nghiên cứu trên khắp tiểu bang, có diện tích hơn 10.600 mẫu Anh (4.290 ha). Khuôn viên trung tâm được quy hoạch theo bố cục đô thị phần lớn trùng khớp với mạng lưới đường phố của thành phố Madison, ngoại trừ Bệnh viện và Phòng khám Đại học Wisconsin ở vùng ngoại ô, cùng Khoa Tâm thần học & Phòng khám tại khu nghiên cứu West Side. Vườn ươm Đại học Wisconsin–Madison (University of Wisconsin–Madison Arboretum), một khu vực trình diễn các hệ sinh thái bản địa, nằm ở phía tây thành phố Madison.

**Chunk 3** — `doc_id`: `doc0087` | `score`: `0.5245` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Bộ An ninh Nội địa Hoa Kỳ (Department of Homeland Security) được thành lập vào ngày 25 tháng 11 năm 2002 theo Đạo luật An ninh Nội địa năm 2002. Bộ này được lập ra nhằm hợp nhất các tổ chức thuộc nhánh hành pháp Hoa Kỳ liên quan đến "an ninh nội địa" vào một cơ quan cấp Nội các duy nhất. 22 cơ quan sau đây đã được sáp nhập vào bộ mới:[32]

**Chunk 4** — `doc_id`: `doc0070` | `score`: `0.5197` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tu chính án thứ Mười (Tu chính án X) của Hiến pháp Hoa Kỳ, thuộc Tuyên ngôn Nhân quyền (Bill of Rights), được phê chuẩn vào ngày 15 tháng 12 năm 1791.[1] Tu chính án này thể hiện nguyên tắc chủ nghĩa liên bang và quyền của các tiểu bang, qua đó ủng hộ chặt chẽ toàn bộ cấu trúc của Hiến pháp ban đầu của Hợp chúng quốc Hoa Kỳ, bằng cách quy định rằng chính phủ liên bang chỉ nắm giữ những quyền hạn được Hiến pháp Hoa Kỳ giao phó. Mọi quyền hạn còn lại đều được dành cho các tiểu bang hoặc người dân.

**Chunk 5** — `doc_id`: `doc0092` | `score`: `0.5177` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ... vào mùa đông năm sau nó đã dịu xuống, và đến tháng 12 năm 1349 tình hình dần trở lại tương đối bình thường.[39] Dịch bệnh đã mất khoảng 500 ngày để lan khắp cả nước.[40]

---

## 20. `nq_test3043` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** sloan xuất hiện trong grey's anatomy khi nào
- **Câu hỏi gốc:** when does sloan come into grey's anatomy
- **Đáp án chuẩn (`ground_truth`):** season two
- **Tài liệu đích (`target_doc_ids`):** `doc0059`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.60` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Mark Sloan xuất hiện lần đầu trong *Grey's Anatomy* ở Mùa 2, Tập 18, có tựa đề "Yesterday."
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.60` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định đúng Mùa 2, khớp với Đáp án chuẩn. Tuy nhiên, số tập cụ thể (Tập 18) và tên tập ("Yesterday") không được đề cập trong Nguồn truy xuất, khiến phần đó của dự đoán không trung thực với ngữ cảnh.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Mark Sloan xuất hiện lần đầu ở Mùa 2, Tập 18 ("Yesterday").
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Mùa hai
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.50` | Correctness = `1.00`): Mark Sloan xuất hiện lần đầu trong Grey's Anatomy ở Mùa 2, Tập 18, có tựa đề "Yesterday."

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0059` | `score`: `0.6382` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...bạn của Addison, bác sĩ phẫu thuật chỉnh hình Callie Torres (Sara Ramirez), và phát triển tình bạn với bạn gái của Derek, bác sĩ nội trú Meredith Grey (Ellen Pompeo). Người ta tiết lộ rằng sau khi Derek rời New York, Mark và Addi...

**Chunk 2** — `doc_id`: `doc0059` | `score`: `0.6308` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...bị từ chối và Derek cũng không đồng ý nối lại tình bạn của họ. Mark trở lại trong mùa ba theo lời yêu cầu lúc say của Addison, nhưng cô lại từ chối anh một lần nữa khi tỉnh táo. Không nản lòng, Mark bán phòng khám tư thành công của mình (nơi anh từng điều hành chung với Derek) và tiếp quản chương trình phẫu thuật thẩm mỹ tại Bệnh viện Seattle Grace. Trong cơn mê man vì morphine của Meredith, Mark phát hiện ra biệt danh McSteamy mà cô đặt cho anh trong chuyến đi đầu tiên của anh tới Seattle khi anh cố gắng giành lại Addison và tình bạn của Derek. Sau này người ta tiết lộ rằng vào một thời điểm nào đó Mark đã ngủ với tất cả các chị em gái của Derek. Mark có một mối tình chớp nhoáng với bạn của Addison, bác sĩ phẫu thuật chỉnh hình Callie Torres (Sara Ramirez), và phát triển tình bạn với bạn gái của Derek, bác sĩ nội trú Meredith Grey (Ellen Pompeo).

**Chunk 3** — `doc_id`: `doc0059` | `score`: `0.6245` | ✅ `[CHỨA ĐÁP ÁN]`
> Mark xuất hiện lần đầu trong mùa hai, được giới thiệu là một bác sĩ tai mũi họng rất được kính trọng chuyên sâu về phẫu thuật thẩm mỹ và là bạn thân thời thơ ấu của bác sĩ phẫu thuật thần kinh Derek Shepherd (Patrick Dempsey). Trong lần xuất hiện đầu tiên, anh tán tỉnh Meredith Grey, và Derek đã đấm vào mặt anh. Derek giải thích rằng Mark đã ngoại tình với vợ mình là Addison (Kate Walsh) khi họ đang sống ở New York. Mark tới Seattle với ý định thuyết phục Addison quay lại với mình, nhưng lời đề nghị của anh bị từ chối và Derek không đồng ý nối lại tình bạn của họ. Mark trở lại trong mùa ba theo lời yêu cầu lúc say của Addison, nhưng cô lại từ chối anh một lần nữa khi tỉnh táo.

**Chunk 4** — `doc_id`: `doc0073` | `score`: `0.5996` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Năm 2005, cô được chọn vào vai diễn đột phá trong loạt phim Grey's Anatomy của đài ABC, thủ vai Tiến sĩ Addison Montgomery, người vợ ly thân của Derek Shepherd ("Dr. McDreamy", do Patrick Dempsey thủ vai).

**Chunk 5** — `doc_id`: `doc0030` | `score`: `0.5692` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...cho một số lần xuất hiện với tư cách khách mời bắt đầu từ ngày 27 tháng 10 năm 1992. Brown rời đi vào ngày 5 tháng 11 năm 1992 và xuất hiện trở lại trong một tập vào ngày 23 tháng 12 năm 1992. Cô tiếp tục xuất hiện từ ngày 7 đến 14 tháng 1 năm 1993, từ ngày 19 tháng 2 năm 1993 đến ngày 2 tháng 3 năm 1993, ngày 11 tháng 10 năm 1993, từ ngày 19 đến 27 tháng 10 năm 1993, ngày 12 tháng 1 năm 1994, và từ ngày 28 tháng 2 năm 1995 cho đến ngày 2 tháng 3 năm 1995.

---

## 21. `nq_test2381` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** mất bao lâu để xây dựng đại kim tự tháp ai cập
- **Câu hỏi gốc:** how long did it take to build the great pyramid of egypt
- **Đáp án chuẩn (`ground_truth`):** 20-year period
- **Tài liệu đích (`target_doc_ids`):** `doc0060, doc0061`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.60` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Việc xây dựng Đại Kim tự tháp Giza ước tính mất từ 20 đến 27 năm. Trong khi các ghi chép lịch sử, chẳng hạn như của Herodotus, thường nêu khoảng thời gian 20 năm, các học giả hiện đại thường kéo dài ước tính này để tính đến công tác chuẩn bị mặt bằng quy mô lớn và những thách thức hậu cần trong việc khai thác và đặt hàng triệu khối đá cần thiết cho công trình.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.30` | Correctness = `0.80`
- **Lý do Judge chấm:** Dự đoán có đề cập đến khoảng thời gian 20 năm có trong cả đáp án chuẩn và các nguồn truy xuất. Tuy nhiên, dự đoán dựa nhiều vào kiến thức bên ngoài không được nguồn truy xuất hỗ trợ, chẳng hạn như giới hạn trên 27 năm, việc nhắc đến Herodotus và các giải thích của học giả hiện đại, điều này làm giảm điểm độ trung thực của nó.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.85`): Khoảng 20 đến 27 năm.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.80`): 10 đến 20 năm
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.85`): Hầu hết các nhà Ai Cập học tin rằng Đại Kim tự tháp được xây dựng trong khoảng thời gian từ 10 đến 20 năm.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0060` | `score`: `0.7376` | ✅ `[CHỨA ĐÁP ÁN]`
> Dựa trên một dấu hiệu trong phòng bên trong ghi tên nhóm thợ và một dẫn chiếu tới Pharaoh Khufu thuộc Vương triều thứ Tư của Ai Cập, các nhà Ai Cập học tin rằng kim tự tháp được xây dựng làm lăng mộ trong khoảng thời gian từ 10 đến 20 năm, kết thúc vào khoảng năm 2560 TCN. Với chiều cao ban đầu là 146,5 mét (481 feet), Đại Kim tự tháp là công trình nhân tạo cao nhất thế giới trong hơn 3.800 năm. Ban đầu, Đại Kim tự tháp được phủ bằng các viên đá ốp đá vôi tạo thành bề mặt ngoài nhẵn mịn; những gì nhìn thấy ngày nay là phần lõi bên dưới. Một số viên đá ốp từng bao phủ công trình vẫn có thể được nhìn thấy xung quanh phần chân tháp. Đã có nhiều giả thuyết khoa học và giả thuyết thay thế khác nhau về kỹ thuật xây dựng Đại Kim tự tháp.

**Chunk 2** — `doc_id`: `doc0061` | `score`: `0.7227` | ✅ `[CHỨA ĐÁP ÁN]`
> Các nhà Ai Cập học tin rằng kim tự tháp này được xây dựng làm lăng mộ cho pharaoh Ai Cập thuộc Vương triều thứ Tư là Khufu (thường được Hy Lạp hóa thành "Cheops") và được thi công trong khoảng thời gian 20 năm. Tể tướng của Khufu, Hemiunu (còn gọi là Hemon), được một số người cho là kiến trúc sư của Đại Kim tự tháp.[2] Người ta cho rằng, khi xây dựng, Đại Kim tự tháp ban đầu cao 280 cubit Hoàng gia Ai Cập (146.5 mét (480.6 ft)), nhưng do xói mòn và thiếu mất phần đỉnh chóp (pyramidion), chiều cao hiện tại của nó là 138.8 mét (455.4 ft). Mỗi cạnh đáy dài 440 cubit, tức 230.4 mét (755.9 ft). Khối lượng của kim tự tháp ước tính khoảng 5.9 triệu tấn. Thể tích, bao gồm cả gò đất đá bên trong, vào khoảng 2,500,000 mét khối (88,000,000 ft khối).[3]

**Chunk 3** — `doc_id`: `doc0060` | `score`: `0.6508` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...trình vẫn có thể được nhìn thấy xung quanh phần chân tháp. Đã có nhiều giả thuyết khoa học và giả thuyết thay thế khác nhau về kỹ thuật xây dựng Đại Kim tự tháp. Hầu hết các giả thuyết xây dựng được chấp nhận đều dựa trên ý tưởng rằng công trình được xây bằng cách di chuyển các tảng đá khổng lồ từ mỏ đá rồi kéo và nâng chúng vào đúng vị trí.

**Chunk 4** — `doc_id`: `doc0099` | `score`: `0.5515` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Công trình ban đầu được hoàn thành vào năm 691 CN theo lệnh của Khalip Umayyad Abd al-Malik trong cuộc Nội chiến Hồi giáo lần thứ hai (Second Fitna), được xây dựng trên nền ngôi đền La Mã thờ thần Jupiter Capitolinus, vốn trước đó lại được xây trên nền Đền thờ Do Thái thứ hai bị phá hủy trong Cuộc vây hãm Jerusalem của người La Mã năm 70 CN. Mái vòm nguyên thủy bị sập vào năm 1015 và được xây dựng lại vào năm 1022–23. Đền Vòm Đá (Dome of the Rock) về cốt lõi là một trong những công trình kiến trúc Hồi giáo lâu đời nhất còn tồn tại.[2]

**Chunk 5** — `doc_id`: `doc0092` | `score`: `0.5308` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ... vào mùa đông năm sau nó đã dịu xuống, và đến tháng 12 năm 1349 tình hình dần trở lại tương đối bình thường.[39] Dịch bệnh đã mất khoảng 500 ngày để lan khắp cả nước.[40]

---

## 22. `nq_test1173` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** trung quốc trong tiếng trung được gọi là zhongguo có nghĩa là
- **Câu hỏi gốc:** china in chinese is called zhongguo which means
- **Đáp án chuẩn (`ground_truth`):** Central States
- **Tài liệu đích (`target_doc_ids`):** `doc0066`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** "Zhongguo" (中国) là từ ghép của các chữ *zhōng* (中), nghĩa là "giữa" hoặc "trung tâm", và *guó* (国), nghĩa là "nhà nước" hoặc "quốc gia", dịch theo nghĩa đen là "Quốc gia Trung tâm" (Central State) hoặc "Vương quốc ở giữa" (Middle Kingdom).
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.90` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định đúng ý nghĩa là "Central State" (khớp với Đáp án chuẩn "Central States"). Dự đoán gần như được văn bản truy xuất hỗ trợ hoàn toàn, chỉ có cụm từ "Middle Kingdom" là phần bổ sung từ bên ngoài không được đề cập rõ ràng trong doc0066.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.90`): Vương quốc ở giữa (Middle Kingdom)
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.90`): quốc gia trung tâm hoặc quốc gia ở giữa
- **Answer Refinement** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): "Zhongguo" (中國) được cấu tạo từ các chữ "zhōng" (ở giữa hoặc trung tâm) và "guó" (nhà nước hoặc quốc gia). Về mặt lịch sử, thuật ngữ này dùng để chỉ các "Quốc gia Trung tâm" (Central States), đại diện cho một vùng lõi có bản sắc văn hóa riêng biệt tập trung quanh thung lũng sông Hoàng Hà, đối lập với các vùng ngoại vi xung quanh.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0066` | `score`: `0.7573` | ✅ `[CHỨA ĐÁP ÁN]`
> Zhōngguó là tên gọi gốc Hán phổ biến nhất dành cho Trung Quốc trong thời hiện đại. Lần xuất hiện đầu tiên của 中國 trên một hiện vật là vào thời Tây Chu trên một chiếc bình nghi lễ có tên là Hà tôn (He zun).[2] Từ này được tạo thành bằng cách kết hợp chữ zhōng (中) có nghĩa là "trung tâm" hoặc "ở giữa", và guó (國/国), biểu thị "nhà nước" hoặc "các quốc gia"; trong cách dùng đương đại là "quốc gia". Trước khi nhà Tần thống nhất Trung Quốc, "Zhongguo" dùng để chỉ "Các quốc gia Trung tâm" (Central States); hàm ý của nó là vị thế ưu việt của một vùng lõi có văn hóa riêng biệt, tập trung ở thung lũng sông Hoàng Hà, phân biệt với vùng ngoại vi của các bộ lạc.[3] Tuy nhiên, trong các giai đoạn sau đó, "Zhongguo" không còn được sử dụng theo nghĩa này nữa.

**Chunk 2** — `doc_id`: `doc0066` | `score`: `0.7007` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...lấy trung tâm là thung lũng sông Hoàng Hà, để phân biệt với các vùng ngoại vi của các bộ lạc.[3] Tuy nhiên, trong các thời kỳ sau đó, "Trung Quốc" (Zhongguo) không được dùng theo nghĩa này. Tên các triều đại được dùng để gọi nhà nước ở Trung Hoa thời đế chế, và các khái niệm về quốc gia tách biệt khỏi triều đại cầm quyền ít được hiểu rõ.[1] Thay vào đó, đất nước được gọi theo tên của triều đại, chẳng hạn như "triều Hán" (Hanchao 漢朝), "triều Đường" (Tangchao 唐朝), "Đại Minh" (Daming 大明), "Đại Thanh" (Daqing 大清), tùy từng thời kỳ. Cho đến thế kỷ 19, khi hệ thống quốc tế bắt đầu đòi hỏi một ngôn ngữ pháp lý chung, vẫn chưa có nhu cầu về một tên gọi cố định hay duy nhất.[4]

**Chunk 3** — `doc_id`: `doc0140` | `score`: `0.5842` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tại Cộng hòa Nhân dân Trung Hoa, mô hình kinh tế này được trình bày như một "giai đoạn sơ khai của chủ nghĩa xã hội" nhằm giải thích sự chiếm ưu thế của các phương thức quản lý tư bản chủ nghĩa và các hình thức tổ chức doanh nghiệp ở cả khu vực nhà nước và ngoài nhà nước.

**Chunk 4** — `doc_id`: `doc0147` | `score`: `0.5800` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Sau các cải cách năm 1978, Cộng hòa Nhân dân Trung Hoa đã phát triển mô hình mà nước này gọi là "kinh tế thị trường xã hội chủ nghĩa", trong đó phần lớn nền kinh tế thuộc sở hữu nhà nước, với các doanh nghiệp nhà nước được tổ chức dưới dạng công ty cổ phần mà nhiều cơ quan chính phủ nắm giữ cổ phần chi phối thông qua hệ thống cổ đông. Giá cả được ấn định bởi một hệ thống giá tự do là chủ yếu và các doanh nghiệp nhà nước không chịu sự quản lý vi mô từ cơ quan kế hoạch của chính phủ. Một hệ thống tương tự được gọi là "kinh tế thị trường định hướng xã hội chủ nghĩa" đã xuất hiện tại Việt Nam sau công cuộc cải cách Đổi Mới năm 1986.

**Chunk 5** — `doc_id`: `doc0218` | `score`: `0.5513` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mô hình chủ nghĩa tư bản Đông Á có sự tham gia mạnh mẽ của đầu tư nhà nước, và trong một số trường hợp bao gồm cả các doanh nghiệp nhà nước. Nhà nước đóng vai trò tích cực trong việc thúc đẩy phát triển kinh tế thông qua trợ cấp, hỗ trợ các "doanh nghiệp đầu tàu quốc gia" (national champions) và mô hình tăng trưởng dựa vào xuất khẩu. Việc thực thi thực tế của mô hình này khác nhau tùy theo từng quốc gia. Tên gọi này đã được áp dụng cho các nền kinh tế của Singapore, Nhật Bản, Đài Loan, Hàn Quốc và Cộng hòa Nhân dân Trung Hoa.

---

## 23. `nq_test2508` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** trung tâm nghiên cứu khoa học tiên tiến jawaharlal nehru cơ sở jakkur
- **Câu hỏi gốc:** jawaharlal nehru centre for advanced scientific research jakkur campus
- **Đáp án chuẩn (`ground_truth`):** Jakkur, Bangalore, India
- **Tài liệu đích (`target_doc_ids`):** `doc0068`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Trung tâm Nghiên cứu Khoa học Tiên tiến Jawaharlal Nehru (JNCASR) là một viện nghiên cứu tự chủ đa ngành và là cơ sở giáo dục được công nhận tương đương đại học (deemed-to-be-university) tọa lạc tại Jakkur, Bengaluru, Ấn Độ. Được thành lập bởi Bộ Khoa học và Công nghệ (DST) thuộc Chính phủ Ấn Độ nhằm kỷ niệm 100 năm ngày sinh của Pandit Jawaharlal Nehru, viện chuyên thực hiện nghiên cứu cơ bản trong các lĩnh vực tiên phong của khoa học và kỹ thuật. Khuôn viên tại Jakkur có các phòng thí nghiệm nghiên cứu tiên tiến, các đơn vị học thuật (như Đơn vị Hóa học và Vật lý Vật liệu và Đơn vị Sinh học Tiến hóa và Tích hợp) cùng các khu nội trú. Dù chủ yếu là một trung tâm học thuật và nghiên cứu hạn chế người ra vào, viện vẫn tham gia các hoạt động tiếp cận cộng đồng và tổ chức các hội nghị khoa học.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.40` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định chính xác địa điểm (Jakkur, Bengaluru/Bangalore, Ấn Độ), khớp với Ground Truth. Tuy nhiên, xét về tính trung thực (faithfulness), một số chi tiết trong dự đoán (như việc là cơ sở được công nhận tương đương đại học, các đơn vị cụ thể như Hóa học và Vật lý Vật liệu, khu nội trú và các hoạt động tiếp cận cộng đồng) không được nguồn truy xuất hỗ trợ.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.80`): Bengaluru, Karnataka, Ấn Độ
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Trung tâm Nghiên cứu Khoa học Tiên tiến Jawaharlal Nehru là một viện nghiên cứu đa ngành tọa lạc tại Jakkur, Bangalore, Ấn Độ.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.90` | Correctness = `1.00`): Trung tâm Nghiên cứu Khoa học Tiên tiến Jawaharlal Nehru (JNCASR) là một viện nghiên cứu đa ngành tọa lạc tại Jakkur, Bangalore, Karnataka, Ấn Độ.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0068` | `score`: `0.8744` | ✅ `[CHỨA ĐÁP ÁN]`
> Trung tâm Nghiên cứu Khoa học Tiên tiến Jawaharlal Nehru (JNCASR) là một viện nghiên cứu đa ngành tọa lạc tại Jakkur, Bangalore, Ấn Độ. Viện được thành lập bởi Bộ Khoa học và Công nghệ thuộc Chính phủ Ấn Độ nhằm kỷ niệm 100 năm ngày sinh của Pandit Jawaharlal Nehru.

**Chunk 2** — `doc_id`: `doc0012` | `score`: `0.5539` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Công viên nghiên cứu Side. Vườn ươm Đại học Wisconsin–Madison (University of Wisconsin–Madison Arboretum), một khu vực trình diễn các hệ sinh thái bản địa, nằm ở phía tây của Madison. Khuôn viên chính bao gồm nhiều tòa nhà được thiết kế hoặc giám sát bởi các kiến trúc sư J.T.W. Jennings và Arthur Peabody. Trung tâm của đời sống sinh viên trong khuôn viên trường là Memorial Union. Năm 2011, Travel+Leisure đã xếp khuôn viên Madison vào danh sách một trong những khuôn viên đại học đẹp nhất tại Hoa Kỳ.[69]

**Chunk 3** — `doc_id`: `doc0012` | `score`: `0.5344` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tọa lạc tại Madison, cách tòa nhà nghị viện tiểu bang khoảng một dặm, khuôn viên chính của trường đại học nằm một phần trên eo đất giữa Hồ Mendota và Hồ Monona. Khuôn viên chính bao gồm 933 mẫu Anh (378 ha) đất, trong khi toàn bộ khuôn viên, bao gồm các trạm nghiên cứu trên khắp tiểu bang, có diện tích hơn 10.600 mẫu Anh (4.290 ha). Khuôn viên trung tâm được quy hoạch theo bố cục đô thị phần lớn trùng khớp với mạng lưới đường phố của thành phố Madison, ngoại trừ Bệnh viện và Phòng khám Đại học Wisconsin ở vùng ngoại ô, cùng Khoa Tâm thần học & Phòng khám tại khu nghiên cứu West Side. Vườn ươm Đại học Wisconsin–Madison (University of Wisconsin–Madison Arboretum), một khu vực trình diễn các hệ sinh thái bản địa, nằm ở phía tây thành phố Madison.

**Chunk 4** — `doc_id`: `doc0060` | `score`: `0.5089` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...trình vẫn có thể được nhìn thấy xung quanh phần chân tháp. Đã có nhiều giả thuyết khoa học và giả thuyết thay thế khác nhau về kỹ thuật xây dựng Đại Kim tự tháp. Hầu hết các giả thuyết xây dựng được chấp nhận đều dựa trên ý tưởng rằng công trình được xây bằng cách di chuyển các tảng đá khổng lồ từ mỏ đá rồi kéo và nâng chúng vào đúng vị trí.

**Chunk 5** — `doc_id`: `doc0134` | `score`: `0.5056` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Vào mùa xuân năm 1948, Ủy ban Thương vong Bom nguyên tử (ABCC) được thành lập theo chỉ thị tổng thống của Truman gửi tới Viện Hàn lâm Khoa học Quốc gia – Hội đồng Nghiên cứu Quốc gia nhằm tiến hành các cuộc điều tra về những tác động muộn của bức xạ đối với những người sống sót tại Hiroshima và Nagasaki.[260]

---

## 24. `nq_test1717` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** kỳ họp đầu tiên của Liên đoàn Hồi giáo (Muslim League) được tổ chức ở đâu
- **Câu hỏi gốc:** where was held the first session of muslim league
- **Đáp án chuẩn (`ground_truth`):** Dhaka, Bangladesh *(aliases: Lucknow)*
- **Tài liệu đích (`target_doc_ids`):** `doc0069`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Kỳ họp đầu tiên của Liên đoàn Hồi giáo Toàn Ấn (All-India Muslim League) được tổ chức tại Dhaka (khi đó được viết là Dacca).
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.80` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định chính xác địa điểm là Dhaka, khớp với Ground Truth. Về tính trung thực, mặc dù văn bản xác nhận hội nghị thành lập diễn ra tại Dhaka, nhưng ghi chú trong ngoặc đơn "(khi đó được viết là Dacca)" không được đề cập trong ngữ cảnh truy xuất.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Dhaka
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Dhaka
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Dhaka

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0069` | `score`: `0.6721` | ✅ `[CHỨA ĐÁP ÁN]`
> Việc thành lập một đảng chính trị Subhan ở cấp quốc gia được coi là thiết yếu vào năm 1901. Giai đoạn đầu tiên của quá trình thành lập là cuộc họp diễn ra tại Lucknow vào tháng 9 năm 1906, với sự tham gia của các đại diện từ khắp Ấn Độ. Quyết định xem xét lại việc thành lập đảng chính trị Hồi giáo toàn Ấn đã được thông qua và các thủ tục tiếp theo được hoãn lại cho đến cuộc họp kế tiếp của Hội nghị Giáo dục Muhammadan Toàn Ấn (All India Muhammadan Educational Conference). Phái đoàn Simla (Simla Deputation) đã xem xét lại vấn đề này vào tháng 10 năm 1906 và quyết định xây dựng các mục tiêu của đảng nhân dịp cuộc họp thường niên của Hội nghị Giáo dục; sau đó được dự kiến tổ chức tại Dhaka. Trong khi đó, Nawab Salimullah Khan đã công bố một kế hoạch chi tiết, qua đó ông đề xuất đặt tên cho đảng là Liên minh Hồi giáo Toàn Ấn (All-India Muslim Confederacy).

**Chunk 2** — `doc_id`: `doc0069` | `score`: `0.6451` | ✅ `[CHỨA ĐÁP ÁN]`
> ...tại Dhaka. Trong khi đó, Nawab Salimullah Khan đã công bố một kế hoạch chi tiết, qua đó ông đề xuất đặt tên cho đảng là Liên minh Hồi giáo Toàn Ấn (All-India Muslim Confederacy). Căn cứ theo các quyết định đã được thông qua trước đó tại cuộc họp ở Lucknow và sau đó ở Simla, cuộc họp thường niên của Hội nghị Giáo dục Muhammadan Toàn Ấn (All-India Muhammadan Educational Conference) đã được tổ chức tại Dhaka, kéo dài từ ngày 27 tháng 12 đến ngày 30 tháng 12 năm 1906. Cuộc họp do cả Nawab Waqar-ul-Mulk và Nawab Muhasan-ul-Mulk (Thư ký của Hội nghị Giáo dục Muhammaden) chủ trì; trong đó ông đã giải thích các mục tiêu của tổ chức và nhấn mạnh sự đoàn kết của người Hồi giáo dưới ngọn cờ của một hiệp hội.[12] Đề xuất này được Nawab Salimullah Khan chính thức đưa ra và được Hakim Ajmal Khan, M... ủng hộ

**Chunk 3** — `doc_id`: `doc0042` | `score`: `0.5401` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Clay sinh ra và lớn lên tại Louisville, Kentucky, và bắt đầu tập luyện quyền anh nghiệp dư khi mới 12 tuổi. Ở tuổi 18, ông giành huy chương vàng ở hạng cân dưới nặng (light heavyweight) tại Thế vận hội Mùa hè 1960 ở Rome và chuyển sang thi đấu chuyên nghiệp vào cuối năm đó. Ở tuổi 22 vào năm 1964, ông giành các danh hiệu hạng nặng WBA, WBC và danh hiệu hạng nặng kế vị trực tiếp (lineal) từ tay Sonny Liston trong một cú lội ngược dòng chấn động. Sau đó, Clay cải sang đạo Hồi và đổi tên từ Cassius Clay — cái tên mà ông gọi là "tên nô lệ" — thành Muhammad Ali. Ông đã trở thành tấm gương về lòng tự hào chủng tộc cho người Mỹ gốc Phi và tinh thần kháng cự sự thống trị của người da trắng trong Phong trào Dân quyền.[11][12]

**Chunk 4** — `doc_id`: `doc0027` | `score`: `0.5111` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tương tự như các Viên chức chủ tọa của Lok Sabha và Rajya Sabha, Hội đồng Lập pháp (Legislative Assembly) và Hội đồng Lập pháp Thượng viện (Legislative Council) cũng có các Viên chức chủ tọa. Hội đồng Lập pháp có Chủ tịch (Speaker) và Phó Chủ tịch (Deputy Speaker), còn Hội đồng Lập pháp Thượng viện có Chủ tịch (Chairman) và Phó Chủ tịch (Deputy Chairman). Họ được bầu từ trong số các thành viên của Viện.

**Chunk 5** — `doc_id`: `doc0196` | `score`: `0.4918` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Vào tháng 3, Brown nổi lên như ứng cử viên dẫn đầu trong cuộc bầu cử lãnh đạo đảng, khi đã bán được hơn 40.000 trong tổng số 70.000 thẻ đảng viên của đảng.[42][43][44][45] Trong suốt chiến dịch tranh cử, Brown đã thành công trong việc thu hút nhiều thành viên mới gia nhập đảng, nhiều người trong số đó xuất thân từ các cộng đồng dân tộc thiểu số.[46] Bốn cuộc đua giành quyền lãnh đạo trước đó đều thuộc về những người bán được nhiều thẻ đảng viên nhất.[47]

---

## 25. `nq_test2350` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** các quyền hạn không được hiến pháp trao cho chính phủ liên bang sẽ thuộc về ai
- **Câu hỏi gốc:** to whom do the powers not given to the federal government by the constitution go
- **Đáp án chuẩn (`ground_truth`):** the states or the people
- **Tài liệu đích (`target_doc_ids`):** `doc0070`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Theo Tu chính án thứ Mười của Hiến pháp Hoa Kỳ, các quyền hạn không được Hiến pháp trao cho chính phủ liên bang, cũng như không bị Hiến pháp cấm đối với các Bang, sẽ được bảo lưu cho từng Bang tương ứng, hoặc cho nhân dân.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán trả lời chính xác câu hỏi dựa trực tiếp trên nguồn truy xuất được cung cấp (doc0070) và hoàn toàn trùng khớp với ground truth.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Thuộc về từng bang tương ứng, hoặc thuộc về nhân dân.
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Các bang hoặc nhân dân.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.90` | Correctness = `1.00`): Các quyền hạn không được Hiến pháp trao cho Hợp chúng quốc Hoa Kỳ, cũng như không bị Hiến pháp cấm đối với các Bang, được bảo lưu cho từng Bang tương ứng, hoặc cho nhân dân.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0070` | `score`: `0.7614` | ✅ `[CHỨA ĐÁP ÁN]`
> Tu chính án thứ Mười (Tu chính án X) của Hiến pháp Hoa Kỳ, thuộc Tuyên ngôn Nhân quyền (Bill of Rights), được phê chuẩn vào ngày 15 tháng 12 năm 1791.[1] Tu chính án này thể hiện nguyên tắc chủ nghĩa liên bang và quyền của các tiểu bang, qua đó ủng hộ chặt chẽ toàn bộ cấu trúc của Hiến pháp ban đầu của Hợp chúng quốc Hoa Kỳ, bằng cách quy định rằng chính phủ liên bang chỉ nắm giữ những quyền hạn được Hiến pháp Hoa Kỳ giao phó. Mọi quyền hạn còn lại đều được dành cho các tiểu bang hoặc người dân.

**Chunk 2** — `doc_id`: `doc0051` | `score`: `0.5497` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trong chính quyền, thuật ngữ thẩm quyền (authority) thường được dùng thay thế cho quyền lực (power). Tuy nhiên, ý nghĩa của chúng khác nhau: trong khi quyền lực được định nghĩa là "khả năng gây ảnh hưởng khiến ai đó làm điều mà họ vốn sẽ không làm", thì thẩm quyền đề cập đến yêu sách về tính chính danh, sự biện minh và quyền thực thi quyền lực đó. Ví dụ, mặc dù một đám đông có quyền lực để trừng phạt một tên tội phạm, chẳng hạn như bằng cách hành hình không qua xét xử (lynching), những người tin vào pháp quyền cho rằng chỉ có tòa án mới có thẩm quyền trừng phạt tội phạm một cách hợp pháp theo đúng quy định của pháp luật.

**Chunk 3** — `doc_id`: `doc0133` | `score`: `0.5325` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...dụ, Contreras v. City of Los Angeles (656 F.2d 1267, 9th Cir. 1981); U.S. v. Commonwealth of Virginia (569 F.2d 1300, 4th Cir. 1978); và Waisome v. Port Authority (948 F.2d 1370, 1376, 2d Cir. 1991)).

**Chunk 4** — `doc_id`: `doc0007` | `score`: `0.5213` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...các vùng lãnh thổ phía Tây vốn vẫn có thể được mô tả là thuộc La Mã. Các bộ tộc man di xâm lược đã thiết lập quyền lực riêng của họ trên phần lớn khu vực của Đế chế Tây La Mã. Dù tính chính danh của đế chế này còn tồn tại thêm nhiều thế kỷ nữa và ảnh hưởng văn hóa của nó vẫn còn đến ngày nay, Đế chế Tây La Mã không bao giờ còn đủ sức mạnh để trỗi dậy trở lại.

**Chunk 5** — `doc_id`: `doc0205` | `score`: `0.5099` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Năm 1992, Đạo luật Cấm Quảng cáo Thuốc lá năm 1992 (Tobacco Advertising Prohibition Act 1992) đã nghiêm cấm rõ ràng hầu hết mọi hình thức quảng cáo thuốc lá tại Úc, bao gồm cả việc các thương hiệu thuốc lá tài trợ cho các sự kiện thể thao hoặc văn hóa khác. Các hợp đồng hiện hành vẫn được tôn trọng, do đó các sự kiện thể thao và văn hóa trong nước được phép duy trì tài trợ doanh nghiệp cho đến hết thời hạn, nhưng không còn được phép ký kết hợp đồng tài trợ mới hay gia hạn các hợp đồng hiện có. Vì vậy, đến năm 1998, tất cả các hợp đồng tài trợ trong nước đều đã tự động hết hiệu lực. Tuy nhiên, Đạo luật trao cho Bộ trưởng Liên bang phụ trách Y tế và Người cao tuổi quyền cấp miễn trừ cho các sự kiện "có tầm quan trọng quốc tế" mà "có khả năng dẫn đến việc sự kiện không được tổ chức tại Úc" nếu quảng cáo thuốc lá bị cấm.

---

## 26. `nq_test256` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** ngày quyền lợi người tiêu dùng thế giới được tổ chức vào khi nào
- **Câu hỏi gốc:** when is the world consumer right day celebrated
- **Đáp án chuẩn (`ground_truth`):** 15 March every year *(aliases: 15 March)*
- **Tài liệu đích (`target_doc_ids`):** `doc0072`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Ngày Quyền lợi Người tiêu dùng Thế giới được tổ chức hằng năm vào ngày 15 tháng 3.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán trả lời chính xác câu hỏi, hoàn toàn trùng khớp với ground truth và được hỗ trợ trực tiếp bởi doc0072 trong nguồn truy xuất.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): 15 tháng 3
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): 15 tháng 3
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): 15 tháng 3

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0072` | `score`: `0.8053` | ✅ `[CHỨA ĐÁP ÁN]`
> Ngày Quyền lợi Người tiêu dùng Thế giới được tổ chức vào ngày 15 tháng 3 hằng năm.[7] Chủ đề cho năm 2018 là Thị trường Kỹ thuật số Công bằng hơn (Fairer Digital Marketplaces). Tổ chức Người tiêu dùng Quốc tế (Consumers International) đang kêu gọi: 1. Quyền truy cập internet công bằng và an toàn cho hơn một nửa dân số thế giới vẫn chưa được kết nối mạng. 2. Hành động chống lại các hành vi lừa đảo và gian lận. 3. Bảo vệ người tiêu dùng nói chung tốt hơn trên môi trường trực tuyến.

**Chunk 2** — `doc_id`: `doc0169` | `score`: `0.5117` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Chủ nghĩa tư bản phúc lợi (welfare capitalism) đề cập đến một nền kinh tế tư bản chủ nghĩa bao gồm các chính sách công ủng hộ việc cung cấp rộng rãi các dịch vụ phúc lợi xã hội. Cơ chế kinh tế này bao gồm một thị trường tự do và sự chiếm ưu thế của các doanh nghiệp thuộc sở hữu tư nhân trong nền kinh tế, nhưng nhà nước cung cấp các dịch vụ phúc lợi phổ cập nhằm nâng cao quyền tự chủ của cá nhân và tối đa hóa sự bình đẳng. Các ví dụ về chủ nghĩa tư bản phúc lợi đương đại bao gồm mô hình chủ nghĩa tư bản Bắc Âu (Nordic model) thịnh hành ở Bắc Âu.[8]

**Chunk 3** — `doc_id`: `doc0170` | `score`: `0.5057` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trước thập niên 1970, phần lớn hoạt động quảng cáo thuốc lá là hợp pháp tại Hoa Kỳ và hầu hết các quốc gia châu Âu. Tại Hoa Kỳ, trong những năm 1950 và 1960, các thương hiệu thuốc lá thường xuyên tài trợ cho các chương trình truyền hình — nổi bật nhất là To Tell the Truth và I've Got a Secret.

**Chunk 4** — `doc_id`: `doc0201` | `score`: `0.5043` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Những lời kêu gọi hạn chế quảng cáo đầu tiên xuất hiện vào năm 1962 từ Hiệp hội Y khoa Hoàng gia (Royal College of Physicians), cơ quan đã nêu bật các vấn đề sức khỏe và khuyến nghị ban hành luật nghiêm ngặt hơn đối với việc bán và quảng cáo các sản phẩm thuốc lá. Năm 1971, một thỏa thuận giữa chính phủ và ngành công nghiệp thuốc lá đã dẫn đến việc đưa các cảnh báo sức khỏe lên tất cả bao thuốc lá. Tất cả quảng cáo thuốc lá điếu trên truyền hình đã bị cấm vào ngày 1 tháng 8 năm 1965, mặc dù quảng cáo thuốc lá sợi và xì gà vẫn tiếp tục cho đến năm 1991.[56][57]

**Chunk 5** — `doc_id`: `doc0001` | `score`: `0.5014` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Hồng vệ binh (tiếng Trung giản thể: 红卫兵; tiếng Trung phồn thể: 紅衛兵; bính âm: Hóng Wèibīng) là một phong trào xã hội bán quân sự quần chúng của học sinh, sinh viên do Mao Trạch Đông huy động vào năm 1966 và 1967, trong thời kỳ Cách mạng Văn hóa.[1] Theo một thủ lĩnh Hồng vệ binh, mục tiêu của phong trào như sau:

---

## 27. `nq_test366` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** ai đóng vai addison shepherd trong grey's anatomy
- **Câu hỏi gốc:** who plays addison shepherd on grey's anatomy
- **Đáp án chuẩn (`ground_truth`):** Kathleen Erin Walsh
- **Tài liệu đích (`target_doc_ids`):** `N/A`
- **Retrieval (`dense`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Nhân vật Addison Montgomery (Addison Shepherd) trong *Grey's Anatomy* do Kate Walsh thủ vai.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Dự đoán xác định chính xác Kate Walsh (tên đầy đủ là Kathleen Erin Walsh) là nữ diễn viên đóng vai Addison Shepherd/Montgomery, và thông tin này được hỗ trợ trực tiếp bởi doc0073 và doc0059 trong nguồn truy xuất.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Kate Walsh
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Kate Walsh
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Kate Walsh

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0073` | `score`: `0.7497` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Năm 2005, cô được chọn vào vai diễn đột phá trong loạt phim Grey's Anatomy của đài ABC, thủ vai Tiến sĩ Addison Montgomery, người vợ ly thân của Derek Shepherd ("Dr. McDreamy", do Patrick Dempsey thủ vai).

**Chunk 2** — `doc_id`: `doc0059` | `score`: `0.6326` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mark xuất hiện lần đầu trong mùa hai, được giới thiệu là một bác sĩ tai mũi họng rất được kính trọng chuyên sâu về phẫu thuật thẩm mỹ và là bạn thân thời thơ ấu của bác sĩ phẫu thuật thần kinh Derek Shepherd (Patrick Dempsey). Trong lần xuất hiện đầu tiên, anh tán tỉnh Meredith Grey, và Derek đã đấm vào mặt anh. Derek giải thích rằng Mark đã ngoại tình với vợ mình là Addison (Kate Walsh) khi họ đang sống ở New York. Mark tới Seattle với ý định thuyết phục Addison quay lại với mình, nhưng lời đề nghị của anh bị từ chối và Derek không đồng ý nối lại tình bạn của họ. Mark trở lại trong mùa ba theo lời yêu cầu lúc say của Addison, nhưng cô lại từ chối anh một lần nữa khi tỉnh táo.

**Chunk 3** — `doc_id`: `doc0059` | `score`: `0.6264` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...bạn của Addison, bác sĩ phẫu thuật chỉnh hình Callie Torres (Sara Ramirez), và phát triển tình bạn với bạn gái của Derek, bác sĩ nội trú Meredith Grey (Ellen Pompeo). Người ta tiết lộ rằng sau khi Derek rời New York, Mark và Addi...

**Chunk 4** — `doc_id`: `doc0059` | `score`: `0.5625` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...bị từ chối và Derek cũng không đồng ý nối lại tình bạn của họ. Mark trở lại trong mùa ba theo lời yêu cầu lúc say của Addison, nhưng cô lại từ chối anh một lần nữa khi tỉnh táo. Không nản lòng, Mark bán phòng khám tư thành công của mình (nơi anh từng điều hành chung với Derek) và tiếp quản chương trình phẫu thuật thẩm mỹ tại Bệnh viện Seattle Grace. Trong cơn mê man vì morphine của Meredith, Mark phát hiện ra biệt danh McSteamy mà cô đặt cho anh trong chuyến đi đầu tiên của anh tới Seattle khi anh cố gắng giành lại Addison và tình bạn của Derek. Sau này người ta tiết lộ rằng vào một thời điểm nào đó Mark đã ngủ với tất cả các chị em gái của Derek. Mark có một mối tình chớp nhoáng với bạn của Addison, bác sĩ phẫu thuật chỉnh hình Callie Torres (Sara Ramirez), và phát triển tình bạn với bạn gái của Derek, bác sĩ nội trú Meredith Grey (Ellen Pompeo).

**Chunk 5** — `doc_id`: `doc0199` | `score`: `0.5441` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Lloyd cũng có sự nghiệp truyền hình nổi bật không kém, từng giành hai giải Primetime Emmy nhờ vai diễn Jim Ignatowski trong loạt phim hài Taxi (1978–1983). Ông giành giải Emmy thứ ba cho vai diễn khách mời năm 1992 trong Road to Avonlea.[2] Ông cũng tham gia lồng tiếng rất nhiều cho các chương trình hoạt hình, nổi bật nhất là lồng tiếng cho nhân vật The Hacker trong loạt phim Cyberchase của PBS Kids (2002–nay) và nhân vật The Woodsman trong loạt phim ngắn Over The Garden Wall của Cartoon Network (2015). Vai diễn đầu tiên trong số đó đã mang về cho ông hai đề cử giải Daytime Emmy.

---

## 28. `nq_test1298` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** Leo Dalton đã chết như thế nào trong Silent Witness?
- **Câu hỏi gốc:** how did leo dalton die in silent witness
- **Đáp án chuẩn (`ground_truth`):** in an explosion
- **Tài liệu đích (`target_doc_ids`):** `doc0074`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Leo Dalton đã qua đời trong tập đầu tiên của Mùa 16 phim *Silent Witness*, có tựa đề "Change" (Phần 2). Ông đã hy sinh tính mạng bằng cách lái một chiếc xe chứa bom ra khỏi khu vực đông dân cư để ngăn chặn thương vong hàng loạt; quả bom đã phát nổ khi ông vẫn còn ở trong xe, dẫn đến cái chết của ông.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.30` | Correctness = `1.00`
- **Lý do Judge chấm:** Câu trả lời dự đoán xác định đúng rằng ông đã chết trong một vụ nổ (từ một quả bom phát nổ), hoàn toàn khớp với đáp án chuẩn. Tuy nhiên, phần lớn thông tin chi tiết được nêu trong câu trả lời dự đoán (tên tập phim, lái xe đi nơi khác để ngăn thương vong, v.v.) không được nguồn truy xuất hỗ trợ, vì nguồn chỉ nêu rằng ông bị thiệt mạng trong một vụ nổ ở mùa thứ mười sáu.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `1.00` | Faithfulness = `N/A` | Correctness = `1.00`): Leo Dalton đã chết trong một vụ nổ sau khi chọn ở lại để kích nổ, ngăn chặn một tên khủng bố cho nổ bom tại khu vực công cộng.
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Ông đã thiệt mạng trong một vụ nổ.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): 

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0074` | `score`: `0.6589` | ✅ `[CHỨA ĐÁP ÁN]`
> Trong mùa thứ mười lăm, Tiến sĩ Cunningham rời đi để nhận một vị trí tại Thành phố New York. Người thay thế ông là chuyên gia pháp y Jack Hodgson (David Caves) và trợ lý Clarissa Mullery (Liz Carr). Trong mùa thứ mười sáu, Tiến sĩ Dalton thiệt mạng trong một vụ nổ. Người thay thế ông, Tiến sĩ Thomas Chamberlain (Richard Lintern), được giới thiệu vào đầu mùa thứ mười bảy.

**Chunk 2** — `doc_id`: `doc0053` | `score`: `0.5338` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Sau 15 tháng trải qua chiến trường khốc liệt tại Iraq, người lính dày dạn huân chương Adam Schumann (Miles Teller) trở về quê nhà ở Kansas bên người vợ hết mực yêu thương là Saskia (Haley Bennett). Adam và Saskia có hai con nhỏ, một cô con gái và một cậu con trai sơ sinh chào đời khi Adam vẫn còn đang làm nhiệm vụ ở nước ngoài. Adam mắc hội chứng rối loạn căng thẳng sau sang chấn (PTSD), biểu hiện qua những cơn ác mộng và hồi tưởng ám ảnh thường xuyên, khiến vợ anh phải thuyết phục anh tìm sự giúp đỡ từ Bộ Cựu chiến binh vốn đang quá tải. Anh cũng nhận được sự an ủi từ hai người bạn từng chiến đấu cùng ở Iraq sống gần đó: Solo Aeiti (Beulah Koale), một người Mỹ gốc Samoa, và Billy Waller (Joe Cole) — người đã tự sát ngay trước mặt vị hôn thê của mình (Erin Darke) sau khi phát hiện cô đã lấy hết tiền bạc cùng đứa con của hai người và bỏ rơi anh.

**Chunk 3** — `doc_id`: `doc0057` | `score`: `0.5222` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Để tận dụng sự chú ý của công chúng dành cho cô, FBI quyết định biến Gracie thành "gương mặt đại diện" mới của FBI. Bị tổn thương sau khi bạn trai — đồng thời là đặc vụ Eric Matthews (người bị điều chuyển đến Miami) — chia tay, cô đồng ý với quyết định điều chuyển công tác mới.

**Chunk 4** — `doc_id`: `doc0081` | `score`: `0.5086` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Bernard Hill (sinh ngày 17 tháng 12 năm 1944) là một diễn viên điện ảnh, sân khấu và truyền hình người Anh. Ông được biết đến qua vai diễn Yosser Hughes, một 'người đàn ông cứng rắn' đầy trắc trở với cuộc đời đang tan vỡ trong bộ phim truyền hình đột phá thập niên 1980 Boys from the Blackstuff của Alan Bleasdale, và gần đây hơn là vai Công tước xứ Norfolk trong tác phẩm chuyển thể của BBC từ tiểu thuyết Wolf Hall của Dame Hilary Mantel. Ông cũng nổi tiếng với các vai diễn trong những bộ phim bom tấn, bao gồm Thuyền trưởng Edward Smith trong Titanic, Vua Théoden trong bộ ba phim The Lord of the Rings và Luther Plunkitt, Giám ngục Nhà tù San Quentin trong bộ phim True Crime của Clint Eastwood.

**Chunk 5** — `doc_id`: `doc0154` | `score`: `0.5054` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mẹ của Lloyd, nhà từ thiện Ruth Lapham Lloyd, qua đời năm 1984 ở tuổi 88. Những người con còn sống của bà vào thời điểm đó ngoài Christopher gồm có Donald L. Mygatt, Antoinette L. Mygatt Lucas, Samuel Lloyd III, Ruth Lloyd Scott Ax và Adele L. Kinney.[32] Cháu trai của Lloyd, Sam Lloyd, nổi tiếng nhất với vai luật sư Ted Buckland trong loạt phim Scrubs.

---

## 29. `nq_test54` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** mùa mới của phim Lost in Space khi nào ra mắt
- **Câu hỏi gốc:** when does the new season of lost in space come out
- **Đáp án chuẩn (`ground_truth`):** April 13, 2018
- **Tài liệu đích (`target_doc_ids`):** `doc0075, doc0076`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Sẽ không có mùa mới nào của *Lost in Space* được phát hành. Loạt phim đã chính thức khép lại ở mùa thứ ba, phát hành trên Netflix vào ngày 1 tháng 12 năm 2021.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán hoàn toàn dựa vào kiến thức bên ngoài không có trong nguồn truy xuất, khiến câu trả lời không trung thực với ngữ cảnh. Câu trả lời cũng không khớp với ngày thực tế là ngày 13 tháng 4 năm 2018.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Sẽ không có mùa mới; *Lost in Space* đã kết thúc ở mùa thứ ba, phát hành vào ngày 1 tháng 12 năm 2021.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): Tôi không biết.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Sẽ không có mùa mới nào của Lost in Space; loạt phim đã kết thúc ở mùa thứ ba, phát hành trên Netflix vào ngày 1 tháng 12 năm 2021.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0075` | `score`: `0.7469` | ✅ `[CHỨA ĐÁP ÁN]`
> Lost in Space là một loạt phim truyền hình khoa học viễn tưởng của Mỹ, được tái hiện từ loạt phim cùng tên năm 1965 (bản thân loạt phim đó cũng được phóng tác từ tiểu thuyết năm 1812 The Swiss Family Robinson), theo chân những chuyến phiêu lưu của một gia đình những người khai phá không gian tiên phong khi con tàu của họ đi chệch hướng. Phim do Matt Sazama và Burk Sharpless viết kịch bản, gồm mười tập do Legendary Television, Synthesis Entertainment, Clickety-Clack Productions và Applebox Entertainment sản xuất, với Zack Estrin đảm nhận vai trò điều hành sản xuất (showrunner). Netflix phát hành loạt phim vào ngày 13 tháng 4 năm 2018.[1]

**Chunk 2** — `doc_id`: `doc0089` | `score`: `0.5677` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mùa thứ năm dự kiến sẽ bắt đầu phát sóng vào ngày 1 tháng 12 năm 2017, sau khi Marvel's Inhumans phát sóng xong các tập của mình, và kéo dài trong 22 tập.

**Chunk 3** — `doc_id`: `doc0080` | `score`: `0.5509` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mùa thứ mười chín của loạt phim Law & Order: Special Victims Unit ra mắt vào ngày 27 tháng 9 năm 2017.

**Chunk 4** — `doc_id`: `doc0076` | `score`: `0.5407` | ✅ `[CHỨA ĐÁP ÁN]`
> Loạt phim được phát hành vào ngày 13 tháng 4 năm 2018 trên Netflix.[1] Vào ngày 31 tháng 3 năm 2018, tập đầu tiên của loạt phim đã được chiếu độc quyền tại sự kiện Awesome Con ở Washington, D.C., tiếp theo là buổi hỏi đáp với các đạo diễn điều hành kiêm biên kịch của loạt phim là Matt Sazama & Burk Sharpless.[19]

**Chunk 5** — `doc_id`: `doc0064` | `score`: `0.5141` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Toàn bộ các cảnh quay ngoại cảnh đều được thực hiện tại Old Tucson Studios ở Arizona và tại Công viên Quốc gia Saguaro gần đó, mặc dù trong một vài tập sau này có một số cảnh quay ở California và (trong mùa 3) tại Rừng Quốc gia Coronado ở phía nam Tucson. Các cảnh nội thất thường được quay tại phim trường truyền hình NBC ở Burbank, Los Angeles.[1]

---

## 30. `nq_test2962` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** vùng Lưỡi liềm Màu mỡ (Fertile Crescent) nằm giữa hai vùng nước nào
- **Câu hỏi gốc:** the fertile crescent is located between what two bodies of water
- **Đáp án chuẩn (`ground_truth`):** Tigris and Euphrates rivers *(aliases: Tigris, Euphrates)*
- **Tài liệu đích (`target_doc_ids`):** `doc0078`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Vùng Lưỡi liềm Màu mỡ (Fertile Crescent) nằm giữa vịnh Ba Tư (Persian Gulf) và biển Địa Trung Hải.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán khẳng định vùng Lưỡi liềm Màu mỡ nằm giữa vịnh Ba Tư và biển Địa Trung Hải. Vịnh Ba Tư không hề được nhắc đến ở bất kỳ đâu trong nguồn truy xuất, khiến câu trả lời không trung thực với văn bản được cung cấp. Hơn nữa, đáp án chuẩn xác định sông Tigris và sông Euphrates là hai vùng nước đó, vì vậy dự đoán không chính xác so với đáp án chuẩn.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): vịnh Ba Tư và biển Địa Trung Hải
- **Standard RAG** (EM = `1.00` | Faithfulness = `0.80` | Correctness = `0.70`): sông Tigris và sông Euphrates cùng biển Địa Trung Hải
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Vùng Lưỡi liềm Màu mỡ (Fertile Crescent) nằm giữa vịnh Ba Tư (Persian Gulf) và biển Địa Trung Hải.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0078` | `score`: `0.7239` | ✅ `[CHỨA ĐÁP ÁN]`
> Vùng Lưỡi liềm Màu mỡ (Fertile Crescent) bao gồm Lưỡng Hà (Mesopotamia), vùng đất nằm trong và xung quanh lưu vực sông Tigris và sông Euphrates; cùng vùng Levant, bờ biển phía đông của biển Địa Trung Hải. Các quốc gia ngày nay có phần lãnh thổ đáng kể nằm trong vùng Lưỡi liềm Màu mỡ gồm Iraq, Syria, Lebanon, Cyprus (Síp), Jordan, Israel, Palestine, Egypt (Ai Cập), cũng như phần rìa đông nam của Thổ Nhĩ Kỳ và các vùng rìa phía tây của Iran.[1][2]

**Chunk 2** — `doc_id`: `doc0019` | `score`: `0.5125` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Sách Esther, trong tiếng Do Thái còn được gọi là "Cuộn Sách" (Megillah), là một cuốn sách thuộc phần thứ ba (Ketuvim, "Các Tác phẩm") của kinh Tanakh Do Thái giáo (Kinh Thánh tiếng Do Thái) và trong Cựu Ước của Cơ Đốc giáo. Đây là một trong năm Cuộn Sách (Megillot) trong Kinh Thánh tiếng Do Thái. Sách kể lại câu chuyện về một phụ nữ Do Thái ở Ba Tư, tên khai sinh là Hadassah nhưng được biết đến với tên Esther, người đã trở thành hoàng hậu Ba Tư và ngăn chặn một cuộc diệt chủng nhắm vào dân tộc mình. Câu chuyện này là cốt lõi của lễ hội Purim của người Do Thái, trong đó sách được đọc to hai lần: một lần vào buổi tối và một lần nữa vào sáng hôm sau. Sách Esther và Nhã Ca (Song of Songs) là những cuốn sách duy nhất trong Kinh Thánh tiếng Do Thái không nhắc đến Thiên Chúa một cách rõ ràng.[2]

**Chunk 3** — `doc_id`: `doc0013` | `score`: `0.5119` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Nó bắt nguồn ở phía đông Royton và chảy về phía tây qua Chadderton, Middleton và Blackley trước khi hợp lưu với sông Irwell ở trung tâm thành phố Manchester.

**Chunk 4** — `doc_id`: `doc0066` | `score`: `0.5107` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...lấy trung tâm là thung lũng sông Hoàng Hà, để phân biệt với các vùng ngoại vi của các bộ lạc.[3] Tuy nhiên, trong các thời kỳ sau đó, "Trung Quốc" (Zhongguo) không được dùng theo nghĩa này. Tên các triều đại được dùng để gọi nhà nước ở Trung Hoa thời đế chế, và các khái niệm về quốc gia tách biệt khỏi triều đại cầm quyền ít được hiểu rõ.[1] Thay vào đó, đất nước được gọi theo tên của triều đại, chẳng hạn như "triều Hán" (Hanchao 漢朝), "triều Đường" (Tangchao 唐朝), "Đại Minh" (Daming 大明), "Đại Thanh" (Daqing 大清), tùy từng thời kỳ. Cho đến thế kỷ 19, khi hệ thống quốc tế bắt đầu đòi hỏi một ngôn ngữ pháp lý chung, vẫn chưa có nhu cầu về một tên gọi cố định hay duy nhất.[4]

**Chunk 5** — `doc_id`: `doc0034` | `score`: `0.5048` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Các vùng lãnh thổ hiện tại của Afghanistan, Bangladesh, Bhutan, Maldives, Nepal, Ấn Độ, Pakistan và Sri Lanka tạo nên khu vực Nam Á.[7] Hiệp hội Hợp tác Khu vực Nam Á (SAARC) là một tổ chức hợp tác kinh tế trong khu vực được thành lập vào năm 1985 và bao gồm cả tám quốc gia cấu thành Nam Á.[8]

---

## 31. `nq_test1642` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** khi nào mùa mới của law and order svu phát sóng
- **Câu hỏi gốc:** when does the new season of law and order svu come on
- **Đáp án chuẩn (`ground_truth`):** September 27, 2017
- **Tài liệu đích (`target_doc_ids`):** `doc0080`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Mùa mới (Mùa 26) của Law & Order: Special Victims Unit dự kiến ra mắt vào thứ Năm, ngày 3 tháng 10 năm 2024, lúc 9:00 tối giờ miền Đông (ET) trên kênh NBC.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán cung cấp thông tin về Mùa 26 vào năm 2024, điều này không được nguồn truy xuất hỗ trợ (nguồn chỉ đề cập đến Mùa 19 ra mắt vào ngày 27 tháng 9 năm 2017) và cũng không khớp với đáp án chuẩn.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Các ngày thứ Năm lúc 9 giờ tối giờ ET / 8 giờ tối giờ miền Trung (9/8c) trên kênh NBC
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Ngày 27 tháng 9 năm 2017
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Law & Order: SVU hiện đang ở mùa thứ 26, ra mắt vào ngày 3 tháng 10 năm 2024, và phát sóng các tập mới vào các ngày thứ Năm lúc 9:00 tối giờ miền Đông (ET) trên kênh NBC.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0080` | `score`: `0.7503` | ✅ `[CHỨA ĐÁP ÁN]`
> Mùa thứ mười chín của loạt phim Law & Order: Special Victims Unit ra mắt vào ngày 27 tháng 9 năm 2017.

**Chunk 2** — `doc_id`: `doc0191` | `score`: `0.5510` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mùa thứ tư của Chicago Fire, một loạt phim truyền hình chính kịch của Mỹ với nhà sản xuất điều hành Dick Wolf cùng các nhà sản xuất Derek Haas, Michael Brandt và Matt Olmstead, đã được đài NBC đặt hàng vào ngày 5 tháng 2 năm 2015,[1] ra mắt vào ngày 13 tháng 10 năm 2015 và kết thúc vào ngày 17 tháng 5 năm 2016.[2] Mùa phim gồm 23 tập.[3]

**Chunk 3** — `doc_id`: `doc0089` | `score`: `0.5429` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Mùa thứ năm dự kiến sẽ bắt đầu phát sóng vào ngày 1 tháng 12 năm 2017, sau khi Marvel's Inhumans phát sóng xong các tập của mình, và kéo dài trong 22 tập.

**Chunk 4** — `doc_id`: `doc0015` | `score`: `0.5226` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Tính đến ngày 10 tháng 12 năm 2017 (2017-12-10), 205 tập gốc của Keeping Up with the Kardashians đã được phát sóng, khép lại mười bốn mùa.

**Chunk 5** — `doc_id`: `doc0204` | `score`: `0.5075` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Cục Quản lý Đường cao tốc Liên bang (Federal Highway Administration) đã ban hành một báo cáo vào tháng 10 năm 2011 chỉ định công trình thay thế cầu Tappan Zee sẽ là một cây cầu đôi hai nhịp. Cây cầu mới hiện đang được xây dựng cách cây cầu hiện hữu vài yard về phía bắc và sẽ kết nối với các đường dẫn cao tốc hiện có của tuyến New York State Thruway (I-87/I-287) ở cả hai bờ sông.[10] Việc xây dựng bắt đầu đúng kế hoạch trong tháng 10 năm 2013,[11][12] với mục tiêu hoàn thành vào năm 2017.[13] Sau một số chậm trễ, dự án hiện dự kiến sẽ hoàn thành trước ngày 15 tháng 6 năm 2018,[14] với chi phí 3,98 tỷ USD.[15]

---

## 32. `nq_test1925` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** Thông tin nào được hiển thị dưới dạng văn bản thuần (clear text) từ phần tiêu đề FTP?
- **Câu hỏi gốc:** what information is displayed in clear text from the ftp header
- **Đáp án chuẩn (`ground_truth`):** all transmissions
- **Tài liệu đích (`target_doc_ids`):** `doc0082`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Thông tin được hiển thị dưới dạng văn bản thuần từ các phiên truyền tải FTP bao gồm tên người dùng, mật khẩu, các câu lệnh và dữ liệu đang được truyền tải.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `0.90`
- **Lý do Judge chấm:** Câu trả lời dự đoán hoàn toàn trung thực với nguồn truy xuất. Trong khi đáp án chuẩn nêu ngắn gọn là "tất cả các phiên truyền tải", câu trả lời dự đoán diễn giải chi tiết hơn bằng các thành phần cụ thể được đề cập trong văn bản (tên người dùng, mật khẩu, các câu lệnh và dữ liệu được truyền tải), do đó hoàn toàn chính xác và đúng đắn.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.30`): Tên người dùng và mật khẩu
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.90`): Tên người dùng, mật khẩu, các câu lệnh và dữ liệu.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.90`): FTP truyền tải tên người dùng, mật khẩu, các câu lệnh và dữ liệu dưới dạng văn bản thuần, do giao thức này vốn không hỗ trợ sẵn mã hóa.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0082` | `score`: `0.7089` | ✅ `[CHỨA ĐÁP ÁN]`
> FTP không mã hóa lưu lượng của mình; mọi phiên truyền tải đều ở dạng văn bản thuần, và tên người dùng, mật khẩu, các câu lệnh cũng như dữ liệu đều có thể bị đọc bởi bất kỳ ai có khả năng bắt gói tin (sniffing) trên mạng.[2][17] Vấn đề này phổ biến ở nhiều đặc tả Giao thức Internet (như SMTP, Telnet, POP và IMAP) được thiết kế trước khi các cơ chế mã hóa như TLS hoặc SSL ra đời.[4]

**Chunk 2** — `doc_id`: `doc0170` | `score`: `0.5066` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Trước thập niên 1970, phần lớn hoạt động quảng cáo thuốc lá là hợp pháp tại Hoa Kỳ và hầu hết các quốc gia châu Âu. Tại Hoa Kỳ, trong những năm 1950 và 1960, các thương hiệu thuốc lá thường xuyên tài trợ cho các chương trình truyền hình — nổi bật nhất là To Tell the Truth và I've Got a Secret.

**Chunk 3** — `doc_id`: `doc0105` | `score`: `0.5063` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...50 phút, tiêu tốn nhiên liệu và khiến máy bay liên tục đối mặt với hệ thống phòng thủ dày đặc quanh Kokura, nhưng pháo thủ ném bom vẫn không thể thả bom bằng quan sát trực tiếp. Đến lượt bay ném bom thứ ba, hỏa lực phòng không Nhật Bản đã bắn áp sát, và Thiếu úy Jacob Beser, người đang theo dõi thông tin liên lạc của Nhật Bản, đã báo cáo có hoạt động trên các băng tần vô tuyến điều phối máy bay tiêm kích của Nhật.[197]

**Chunk 4** — `doc_id`: `doc0217` | `score`: `0.5028` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> 4] Khi các đạo luật chống hút thuốc bắt đầu thắt chặt tại nhiều nơi trên thế giới, F1 trở thành một cơ hội thậm chí còn quan trọng hơn để quảng bá các thương hiệu thuốc lá. Kỹ năng đàm phán của ban lãnh đạo F1 (đặc biệt là Bernie Ecclestone) đã giúp F1 đạt được một số ngoại lệ khỏi các quy định tại nhiều khu vực pháp lý.[94] Tuy nhiên, hiện nay đã có lệnh cấm quảng cáo toàn diện ở châu Âu, và các xe đua không được phép hiển thị bất kỳ liên kết nào với các công ty thuốc lá. Kết quả là quảng cáo thuốc lá bắt đầu rút khỏi F1. Năm 2000, WilliamsF1 trở thành đội đua lớn đầu tiên thi đấu mà không có tài trợ thuốc lá,[95] và sau đó McLaren cũng thay thế thương hiệu West và không còn nhà tài trợ thuốc lá nào nữa. Renault đã chấm dứt hợp đồng với Mild...

**Chunk 5** — `doc_id`: `doc0205` | `score`: `0.5007` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ... "có tầm quan trọng quốc tế" mà "nhiều khả năng sẽ dẫn đến việc sự kiện không được tổ chức tại Úc" nếu quảng cáo thuốc lá bị cấm. Một điều khoản trong Đạo luật cấm các sự kiện nộp đơn xin miễn trừ sau ngày 1 tháng 10 năm 2000, trừ khi trước đó đã được cấp phép miễn trừ. Đến năm 2006, điều này dẫn đến việc chỉ còn hai sự kiện đủ điều kiện – giải Australian Motorcycle Grand Prix và giải Australian Formula One Grand Prix. Một điều khoản tiếp theo đã tước bỏ quyền của Bộ trưởng trong việc cấp bất kỳ miễn trừ nào cho bất kỳ sự kiện nào diễn ra sau ngày 1 tháng 10 năm 2006: do đó, giải Australian Grand Prix năm 2007 không còn bất kỳ hình thức quảng cáo thuốc lá nào.

---

## 33. `nq_test294` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi (Tiếng Việt):** ai là người đàn ông lớn tuổi nhất được bầu làm tổng thống Hoa Kỳ
- **Câu hỏi gốc:** who was the oldest man elected president of usa
- **Đáp án chuẩn (`ground_truth`):** Ronald Reagan *(aliases: Donald Trump)*
- **Tài liệu đích (`target_doc_ids`):** `doc0084`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Joe Biden
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán 'Joe Biden' không được nguồn truy xuất hỗ trợ, vì nguồn nêu rõ Ronald Reagan là người lớn tuổi nhất được bầu làm tổng thống. Hơn nữa, dự đoán không khớp với đáp án chuẩn được cung cấp.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Joe Biden
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Ronald Reagan
- **Answer Refinement** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Ronald Reagan

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0084` | `score`: `0.7815` | ✅ `[CHỨA ĐÁP ÁN]`
> Độ tuổi trung vị khi nhậm chức tổng thống là 55 tuổi 3 tháng. Đây cũng là độ tuổi của Lyndon B. Johnson vào thời điểm ông tuyên thệ nhậm chức. Người trẻ tuổi nhất đảm nhận chức vụ này là Theodore Roosevelt, người trở thành tổng thống ở tuổi 42 năm, 322 ngày sau vụ ám sát William McKinley; người lớn tuổi nhất là Donald Trump, ở tuổi 70 năm, 220 ngày khi nhậm chức. Người trẻ tuổi nhất được bầu làm tổng thống là John F. Kennedy, ở tuổi 43 năm, 163 ngày vào ngày bầu cử; người lớn tuổi nhất là Ronald Reagan, ở tuổi 73 năm, 274 ngày vào thời điểm ông đắc cử nhiệm kỳ thứ hai.

**Chunk 2** — `doc_id`: `doc0032` | `score`: `0.5500` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Người đứng đầu cơ quan hành pháp của bang West Virginia là thống đốc bang West Virginia, được bầu với nhiệm kỳ bốn năm cùng thời điểm với các cuộc bầu cử tổng thống. Thống đốc tuyên thệ nhậm chức vào tháng 1 ngay sau cuộc bầu cử tháng 11. Một thống đốc chỉ có thể phục vụ tối đa hai nhiệm kỳ liên tiếp. Một thống đốc có thể tranh cử nhiệm kỳ thứ ba, nhưng phải có một cuộc bầu cử xen giữa. Ứng cử viên đảng Dân chủ Jim Justice đã đắc cử thống đốc vào năm 2016, đánh bại Bill Cole trong cuộc tổng tuyển cử.

**Chunk 3** — `doc_id`: `doc0097` | `score`: `0.5250` | ✅ `[CHỨA ĐÁP ÁN]`
> Năm 1984, cựu phó tổng thống và ứng cử viên tổng thống Walter Mondale, vốn bị đánh giá là ở thế yếu hơn, đã chọn Ferraro làm người liên danh tranh cử cùng mình trong cuộc bầu cử sắp tới. Ferraro trở thành người Mỹ gốc Ý duy nhất được một chính đảng lớn đề cử ở cấp quốc gia, đồng thời là người phụ nữ đầu tiên. Những kết quả thăm dò tích cực mà liên danh Mondale-Ferraro nhận được khi bà tham gia nhanh chóng phai nhạt, khi xuất hiện những câu hỏi gây bất lợi về tài chính và tài sản của bà cùng người chồng doanh nhân cũng như các bản kê khai công khai trước Quốc hội của bà. Trong cuộc tổng tuyển cử, Mondale và Ferraro đã thua áp đảo trước Tổng thống đương nhiệm Ronald Reagan và Phó Tổng thống George H. W. Bush.

**Chunk 4** — `doc_id`: `doc0098` | `score`: `0.5223` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Đã có một cuộc tranh luận phó tổng thống giữa Nữ nghị sĩ Ferraro và Phó Tổng thống George H. W. Bush. Được tổ chức vào ngày 11 tháng 10, kết quả được báo chí và các nhà sử học nhận định là nhìn chung ngang tài ngang sức;[62][91] các cử tri nữ có xu hướng cho rằng Ferraro đã thắng, trong khi nam giới lại nghiêng về Bush.[83] Tại cuộc tranh luận, Ferraro đã chỉ trích việc Reagan ban đầu từ chối ủng hộ gia hạn Đạo luật Quyền Bầu cử (Voting Rights Act).[92] Kinh nghiệm của bà cũng bị chất vấn tại cuộc tranh luận và bà được hỏi ba nhiệm kỳ của mình tại Quốc hội so với kinh nghiệm dày dặn trong chính quyền của Bush như thế nào.[92] Đáp lại một phát biểu của Bush, bà nói: "Trước hết, tôi xin nói thẳng rằng tôi gần như cảm thấy phật lòng, thưa Phó Tổng thống Bush, trước thái độ kẻ cả của ông khi cho rằng ông phải dạy tôi về chính sách đối ngoại."[62] Bà bảo vệ mạnh mẽ lập trường của mình về vấn đề phá thai, điều đã mang lại cho bà những tràng pháo tay và một...

**Chunk 5** — `doc_id`: `doc0208` | `score`: `0.5145` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Lloyd sinh ngày 22 tháng 10 năm 1938 tại Stamford, Connecticut, là con trai của Samuel R. Lloyd, Jr, một luật sư, và vợ là Ruth (nhũ danh Lapham; 1896–1984), một ca sĩ và là em gái của thị trưởng San Francisco Roger Lapham.[1][3] Ông là con út trong gia đình có bốn người con gái và ba người con trai, trong đó có một người anh tên là Samuel Lloyd, từng là diễn viên vào những năm 1950 và 1960.[4] Ông ngoại của Lloyd, Lewis Henry Lapham, là một trong những người sáng lập công ty dầu khí Texaco,[5] và Lloyd cũng là hậu duệ của những hành khách trên tàu Mayflower, bao gồm John Howland.[6] Lloyd lớn lên tại New Canaan, Connecticut.[4]

---

## 34. `nq_test1524` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** Câu chuyện Đại gia Gatsby (The Great Gatsby) diễn ra ở đâu?
- **Câu hỏi gốc:** where does the story the great gatsby take place
- **Đáp án chuẩn (`ground_truth`):** Long Island of 1922
- **Tài liệu đích (`target_doc_ids`):** `doc0095`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Câu chuyện của *The Great Gatsby* diễn ra vào mùa hè năm 1922. Bối cảnh chính là hai thị trấn hư cấu West Egg và East Egg trên đảo Long Island, bang New York. Tác phẩm cũng có nhiều địa điểm quan trọng ở Thành phố New York và "Thung lũng Tro tàn" ("Valley of Ashes"), một khu công nghiệp nằm giữa Long Island và Manhattan.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.50` | Correctness = `1.00`
- **Lý do Judge chấm:** Câu trả lời dự đoán nắm bắt đúng đáp án chuẩn khi xác định được Long Island và năm 1922. Tuy nhiên, về tính trung thực với nguồn, câu trả lời này bao gồm một số chi tiết (như East Egg, Thành phố New York và Thung lũng Tro tàn / Valley of Ashes) không được đề cập trong các nguồn truy xuất được cung cấp.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Long Island (West Egg và East Egg) và Thành phố New York, bang New York.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.90`): West Egg trên đảo Long Island
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.60` | Correctness = `1.00`): The Great Gatsby diễn ra trên đảo Long Island (cụ thể là hai thị trấn hư cấu West Egg và East Egg) và tại Thành phố New York, bang New York, vào mùa hè năm 1922.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0094` | `score`: `0.7564` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> The Great Gatsby là tiểu thuyết năm 1925 của nhà văn Mỹ F. Scott Fitzgerald, xoay quanh một nhóm nhân vật sống tại thị trấn hư cấu West Egg trên hòn đảo Long Island trù phú vào mùa hè năm 1922. Câu chuyện chủ yếu xoay quanh nhà triệu phú trẻ bí ẩn Jay Gatsby cùng niềm đam mê viển vông và nỗi ám ảnh của anh dành cho người đẹp từng là tiểu thư thượng lưu Daisy Buchanan. Được xem là kiệt tác để đời của Fitzgerald, The Great Gatsby khai thác các chủ đề về sự suy đồi, chủ nghĩa lý tưởng, sự kháng cự trước thay đổi, biến động xã hội và lối sống xa hoa quá độ, khắc họa chân dung Kỷ nguyên Jazz (Jazz Age) hay Thập niên 20 sôi động (Roaring Twenties) — tác phẩm từng được ví như một câu chuyện cảnh tỉnh về Giấc mơ Mỹ.[1][2]

**Chunk 2** — `doc_id`: `doc0095` | `score`: `0.7177` | ✅ `[CHỨA ĐÁP ÁN]`
> Lấy bối cảnh tại Long Island trù phú năm 1922, The Great Gatsby mang đến một bức tranh lịch sử xã hội mang tính phê phán về nước Mỹ trong Thập niên 20 sôi động (Roaring Twenties) thông qua câu chuyện hư cấu của mình. Kỷ nguyên đó — nổi tiếng với sự thịnh vượng kinh tế chưa từng có, sự phát triển của nhạc jazz và văn hóa flapper, các công nghệ truyền thông mới (phim ảnh, phát thanh, âm nhạc thu âm) tạo nên một nền văn hóa đại chúng thực thụ; cùng nạn buôn lậu rượu và các hoạt động tội phạm khác — được khắc họa một cách đầy thuyết phục trong tiểu thuyết của Fitzgerald.

**Chunk 3** — `doc_id`: `doc0095` | `score`: `0.6365` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...dio, âm nhạc thu âm) tạo nên một nền văn hóa đại chúng thực thụ; và nạn buôn lậu rượu cùng các hoạt động tội phạm khác được khắc họa một cách thuyết phục trong tiểu thuyết của Fitzgerald. Fitzgerald sử dụng nhiều chuyển biến xã hội của thập niên 1920 để xây dựng nên câu chuyện của Gatsby, từ những chi tiết giản dị như ô tô cho đến các chủ đề rộng lớn hơn như những ám chỉ kín đáo của Fitzgerald về văn hóa tội phạm có tổ chức — vốn là nguồn gốc khối tài sản của Gatsby.[5] Fitzgerald khắc họa xã hội phô trương của Thập niên 1920 sôi động (Roaring Twenties) bằng cách đặt cốt truyện của cuốn sách vào bối cảnh lịch sử của thời kỳ đó.[6]

**Chunk 4** — `doc_id`: `doc0026` | `score`: `0.5497` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...kỹ năng. Vẻ ngoài thu hút của anh sớm khiến gia đình Kittredge cho anh ở nhờ, cho vay tiền và cảm thấy mãn nguyện trước những lời khen ngợi của anh dành cho lối sống xa hoa của họ. Màn kịch của Paul tiếp tục cho đến khi anh đưa một trai bao về nhà, khiến cảnh túng quẫn thật sự của anh bị phơi bày. Gia đình Kittredge bàng hoàng đuổi anh đi khi sự thật lộ ra rằng họ chỉ là những nạn nhân mới nhất trong trò lừa gạt mà Paul đã dùng để lấy lòng và bước chân vào nhiều gia đình thượng lưu dọc khu Upper East Side. Những mánh khóe của Paul trở thành giai thoại trong giới thượng lưu, những câu chuyện truyền miệng được đem ra bàn tán rôm rả tại các bữa tiệc cocktail của họ. Cuối cùng, Paul lại để lại ảnh hưởng sâu sắc lên rất nhiều người từng tiếp xúc với anh, gắn kết họ lại với nhau qua trải nghiệm chung đó.

**Chunk 5** — `doc_id`: `doc0135` | `score`: `0.5258` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Bộ phim theo chân cuộc sống của các lính cứu hỏa và nhân viên y tế cấp cứu làm việc tại Sở Cứu hỏa Chicago ở trạm cứu hỏa của các đội Engine 51, Truck 81, Squad 3, Ambulance 61 và Battalion 25.

---

## 35. `nq_test2395` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi (Tiếng Việt):** Đền Đá Tảng (Dome of the Rock) được hoàn thành khi nào?
- **Câu hỏi gốc:** when was the dome of the rock completed
- **Đáp án chuẩn (`ground_truth`):** 691 CE *(aliases: in 691 CE)*
- **Tài liệu đích (`target_doc_ids`):** `doc0099`
- **Retrieval (`dense`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Đền Đá Tảng (Dome of the Rock) được hoàn thành vào năm 691–692 Công nguyên.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.80` | Correctness = `0.90`
- **Lý do Judge chấm:** Nguồn truy xuất nêu rằng công trình ban đầu được hoàn thành vào năm 691 Công nguyên, vì vậy việc thêm "–692" không hoàn toàn được văn bản cung cấp hỗ trợ. Tuy nhiên, câu trả lời đã xác định đúng năm 691 Công nguyên, khớp sát với đáp án chuẩn.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `1.00` | Faithfulness = `N/A` | Correctness = `1.00`): Năm 691 Công nguyên
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Năm 691 Công nguyên
- **Answer Refinement** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Năm 691 Công nguyên

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0099` | `score`: `0.7746` | ✅ `[CHỨA ĐÁP ÁN]`
> Công trình ban đầu được hoàn thành vào năm 691 CN theo lệnh của Khalip Umayyad Abd al-Malik trong cuộc Nội chiến Hồi giáo lần thứ hai (Second Fitna), được xây dựng trên nền ngôi đền La Mã thờ thần Jupiter Capitolinus, vốn trước đó lại được xây trên nền Đền thờ Do Thái thứ hai bị phá hủy trong Cuộc vây hãm Jerusalem của người La Mã năm 70 CN. Mái vòm nguyên thủy bị sập vào năm 1015 và được xây dựng lại vào năm 1022–23. Đền Vòm Đá (Dome of the Rock) về cốt lõi là một trong những công trình kiến trúc Hồi giáo lâu đời nhất còn tồn tại.[2]

**Chunk 2** — `doc_id`: `doc0114` | `score`: `0.5597` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Một số tòa nhà bê tông cốt thép ở Hiroshima đã được xây dựng rất kiên cố do nguy cơ động đất ở Nhật Bản, và khung kết cấu của chúng đã không bị sụp đổ mặc dù nằm khá gần tâm vụ nổ. Vì quả bom phát nổ trên không, sức nổ hướng xuống dưới nhiều hơn là sang ngang, đây là nguyên nhân chính giúp Nhà xúc tiến Công nghiệp Tỉnh (Prefectural Industrial Promotional Hall), ngày nay thường được biết đến là Vòm Genbaku (Vòm Bom nguyên tử), tồn tại. Tòa nhà này do kiến trúc sư người Séc Jan Letzel thiết kế và xây dựng, và chỉ cách tâm chấn mặt đất (ground zero) 150 m (490 ft).

**Chunk 3** — `doc_id`: `doc0060` | `score`: `0.5560` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Dựa trên một dấu hiệu trong phòng bên trong ghi tên nhóm thợ và một dẫn chiếu tới Pharaoh Khufu thuộc Vương triều thứ Tư của Ai Cập, các nhà Ai Cập học tin rằng kim tự tháp được xây dựng làm lăng mộ trong khoảng thời gian từ 10 đến 20 năm, kết thúc vào khoảng năm 2560 TCN. Với chiều cao ban đầu là 146,5 mét (481 feet), Đại Kim tự tháp là công trình nhân tạo cao nhất thế giới trong hơn 3.800 năm. Ban đầu, Đại Kim tự tháp được phủ bằng các viên đá ốp đá vôi tạo thành bề mặt ngoài nhẵn mịn; những gì nhìn thấy ngày nay là phần lõi bên dưới. Một số viên đá ốp từng bao phủ công trình vẫn có thể được nhìn thấy xung quanh phần chân tháp. Đã có nhiều giả thuyết khoa học và giả thuyết thay thế khác nhau về kỹ thuật xây dựng Đại Kim tự tháp.

**Chunk 4** — `doc_id`: `doc0060` | `score`: `0.5293` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> ...trình vẫn có thể được nhìn thấy xung quanh phần chân tháp. Đã có nhiều giả thuyết khoa học và giả thuyết thay thế khác nhau về kỹ thuật xây dựng Đại Kim tự tháp. Hầu hết các giả thuyết xây dựng được chấp nhận đều dựa trên ý tưởng rằng công trình được xây bằng cách di chuyển các tảng đá khổng lồ từ mỏ đá rồi kéo và nâng chúng vào đúng vị trí.

**Chunk 5** — `doc_id`: `doc0061` | `score`: `0.5229` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
> Các nhà Ai Cập học tin rằng kim tự tháp này được xây dựng làm lăng mộ cho pharaoh Ai Cập thuộc Vương triều thứ Tư là Khufu (thường được Hy Lạp hóa thành "Cheops") và được thi công trong khoảng thời gian 20 năm. Tể tướng của Khufu, Hemiunu (còn gọi là Hemon), được một số người cho là kiến trúc sư của Đại Kim tự tháp.[2] Người ta cho rằng, khi xây dựng, Đại Kim tự tháp ban đầu cao 280 cubit Hoàng gia Ai Cập (146.5 mét (480.6 ft)), nhưng do xói mòn và thiếu mất phần đỉnh chóp (pyramidion), chiều cao hiện tại của nó là 138.8 mét (455.4 ft). Mỗi cạnh đáy dài 440 cubit, tức 230.4 mét (755.9 ft). Khối lượng của kim tự tháp ước tính khoảng 5.9 triệu tấn. Thể tích, bao gồm cả gò đất đá bên trong, vào khoảng 2,500,000 mét khối (88,000,000 ft khối).[3]

---

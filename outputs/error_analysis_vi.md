# Phân tích lỗi (Error Analysis)

- Tổng số câu hỏi đánh giá: **50**
- Tổng số lượt trả lời sai (`correctness == 0` hoặc `exact_match == 0`): **14**
- Chú thích highlight trong các chunk:
  - `✅ [CÓ ĐÁP ÁN]`: Chunk chứa trực tiếp thông tin trả lời câu hỏi.
  - `⚠️ [CHỈ NHẮC TỪ KHÓA]` / `⚠️ [THÔNG TIN LIÊN QUAN]`: Chunk có xuất hiện từ khóa đáp án hoặc thông tin phụ liên quan, nhưng không đủ ngữ cảnh để trả lời trực tiếp câu hỏi.
  - <mark>**Văn bản nổi bật**</mark>: Phần đáp án / từ khóa được highlight trong chunk.

---

## tc_3033 — [LỖI GENERATION]

- **Câu hỏi:** Chất phóng xạ nào đôi khi xuất hiện tự nhiên trong nước suối?
- **Đáp án chuẩn (`ground_truth`):** Radon
- **Tài liệu đích (`target_doc_ids`):** doc0004
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết. ("I do not know.")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán "I do not know" (Tôi không biết) trung thành (faithful) với nguồn truy xuất vì nguồn chỉ nhắc ngắn gọn đến radon như một hạt nhân phóng xạ (radionuclide) và không cung cấp các tên gọi khác hoặc số hiệu nguyên tử (86) được liệt kê trong đáp án chuẩn. Tuy nhiên, dự đoán hoàn toàn sai vì không cung cấp được thông tin mà đáp án chuẩn yêu cầu.

### Nguồn Retrieval đã trả về

> ⚠️ **Ghi chú:** Chunk 1 chỉ nhắc đến từ khóa `radon` trong danh sách hạt nhân phóng xạ, **không có thông tin** về việc xuất hiện trong nước suối.

**Chunk 1** — `doc_id`: `doc0004` | `chunk_id`: `doc0004_c0008` | `score`: `0.6584` — ⚠️ [CHỈ NHẮC TỪ KHÓA]
> ...các hạt nhân nguyên thủy. Những ví dụ nổi tiếng là urani và thori, nhưng cũng bao gồm các đồng vị phóng xạ tồn tại lâu dài trong tự nhiên như kali-40. Khoảng năm mươi hạt nhân phóng xạ có thời gian tồn tại ngắn hơn khác, chẳng hạn như radi và <mark>**radon**</mark>, được tìm thấy trên Trái Đất, là sản phẩm của các chuỗi phân rã bắt đầu từ các hạt nhân nguyên thủy, và các quá trình tạo sinh vũ trụ (cosmogenic) đang diễn ra, chẳng hạn như việc tạo ra cacbon-14 từ nitơ-14 bởi tia vũ trụ. Các hạt nhân phóng xạ cũng có thể được tạo ra nhân tạo trong máy gia tốc hạt hoặc lò phản ứng hạt nhân, tạo ra 650 loại trong số này có chu kỳ bán rã hơn một giờ, và hàng nghìn loại khác có chu kỳ bán rã thậm chí còn ngắn hơn. Xem danh sách các hạt nhân này để biết chi tiết, được sắp xếp theo chu kỳ bán rã.
>
> Lịch sử khám phá

**Chunk 2** — `doc_id`: `doc0004` | `chunk_id`: `doc0004_c0007` | `score`: `0.6567`
> ...(và đôi khi là ba) hạt nhân con nhỏ hơn, và thường dẫn đến việc phát ra tia gamma, neutron, hoặc các hạt khác từ những sản phẩm đó.
>
> Để xem bảng tóm tắt số lượng các hạt nhân bền và phóng xạ trong từng loại, hãy xem mục hạt nhân phóng xạ (radionuclide). Có hai mươi chín nguyên tố hóa học trên Trái Đất có tính phóng xạ. Chúng là những nguyên tố chứa ba mươi bốn hạt nhân phóng xạ có niên đại trước thời điểm hình thành hệ Mặt Trời, và được gọi là các hạt nhân nguyên thủy. Những ví dụ nổi tiếng là urani và thori, nhưng cũng bao gồm các đồng vị phóng xạ tồn tại lâu dài trong tự nhiên như kali-40.

**Chunk 3** — `doc_id`: `doc0004` | `chunk_id`: `doc0004_c0009` | `score`: `0.6449`
> ...hơn một giờ, và hàng nghìn loại khác có chu kỳ bán rã thậm chí còn ngắn hơn. Xem danh sách các hạt nhân này để biết chi tiết, được sắp xếp theo chu kỳ bán rã.
>
> Lịch sử khám phá
>
> Hiện tượng phóng xạ được khám phá vào năm 1896 bởi nhà khoa học người Pháp Henri Becquerel, khi ông làm việc với các vật liệu lân quang. Những vật liệu này phát sáng trong bóng tối sau khi tiếp xúc với ánh sáng, và ông nghi ngờ rằng ánh sáng phát ra trong ống tia âm cực bởi tia X có thể có liên quan đến hiện tượng lân quang. Ông bọc một tấm phim ảnh trong giấy đen và đặt nhiều loại muối lân quang khác nhau lên đó. Mọi kết quả đều âm tính cho đến khi ông sử dụng muối urani. Muối urani đã làm đen tấm phim mặc dù tấm phim được bọc trong giấy đen. Những bức xạ này được đặt tên là "Tia Becquerel" ("Becquerel Rays").

**Chunk 4** — `doc_id`: `doc0004` | `chunk_id`: `doc0004_c0000` | `score`: `0.6387`
> Phân rã phóng xạ, còn gọi là phân rã hạt nhân hoặc tính phóng xạ, là quá trình mà hạt nhân của một nguyên tử không bền mất năng lượng bằng cách phát ra bức xạ, bao gồm hạt alpha, hạt beta, tia gamma và electron chuyển đổi. Một vật liệu tự phát ra bức xạ như vậy được coi là có tính phóng xạ.
>
> Phân rã phóng xạ là một quá trình ngẫu nhiên (stochastic) ở cấp độ từng nguyên tử đơn lẻ, theo lý thuyết lượng tử, không thể dự đoán khi nào một nguyên tử cụ thể sẽ phân rã. Xác suất một nguyên tử nhất định sẽ phân rã không bao giờ thay đổi, tức là không phụ thuộc vào việc nguyên tử đó đã tồn tại bao lâu. Tuy nhiên, tốc độ phân rã đối với một tập hợp lớn các nguyên tử có thể được tính toán từ hằng số phân rã hoặc chu kỳ bán rã đo được của chúng. Đây là cơ sở của phương pháp định tuổi bằng đồng vị phóng xạ.

**Chunk 5** — `doc_id`: `doc0004` | `chunk_id`: `doc0004_c0013` | `score`: `0.6324`
> ...poloni và radi. Ngoại trừ tính phóng xạ của radi, sự tương đồng về mặt hóa học giữa radi và bari khiến hai nguyên tố này khó phân biệt với nhau.
>
> Nghiên cứu của Marie và Pierre Curie về tính phóng xạ là một nhân tố quan trọng trong khoa học và y học. Sau khi nghiên cứu của họ về tia Becquerel dẫn đến việc phát hiện ra cả radi và poloni, họ đã đặt ra thuật ngữ "tính phóng xạ" ("radioactivity"). Nghiên cứu của họ về các tia xuyên thấu trong urani và việc phát hiện ra radi đã mở ra một kỷ nguyên sử dụng radi để điều trị ung thư. Việc khám phá ra radi của họ có thể được xem là ứng dụng hòa bình đầu tiên của năng lượng hạt nhân và là khởi đầu của y học hạt nhân hiện đại.
>
> Những mối nguy hại sức khỏe ban đầu
>
> Mối nguy hiểm của bức xạ ion hóa do tính phóng xạ và tia X gây ra đã không được nhận thức ngay lập tức.
>
> Tia X

---

## tc_955 — [LỖI GENERATION]

- **Câu hỏi:** Sân bay quốc tế Bandar Seri Begawan nằm ở quốc gia nào?
- **Đáp án chuẩn (`ground_truth`):** Brunei
- **Tài liệu đích (`target_doc_ids`):** doc0007
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết. ("I do not know.")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán "I do not know" (Tôi không biết) là sai vì Nguồn truy xuất xác định rõ vị trí là "Vương quốc Hồi giáo Brunei" ("Sultanate of Brunei"), khớp với Đáp án chuẩn. Tuy nhiên, dự đoán được xem là trung thành (faithful) vì nó không bịa đặt (hallucinate) hoặc đưa ra bất kỳ thông tin sai lệch nào mâu thuẫn với nguồn.

### Nguồn Retrieval đã trả về

> ✅ **Ghi chú:** Chunk 1 và Chunk 3 xác định rõ Bandar Seri Begawan thuộc **Brunei** (tuy nhiên các chunk không nhắc trực tiếp tới "sân bay quốc tế").

**Chunk 1** — `doc_id`: `doc0007` | `chunk_id`: `doc0007_c0000` | `score`: `0.6773` — ✅ [CÓ ĐÁP ÁN]
> Bandar Seri Begawan hoặc (chữ Jawi: بندر سري بڬاوان ;), trước đây gọi là Thị trấn Brunei (Brunei Town), <mark>**là thủ đô và thành phố lớn nhất của Vương quốc Hồi giáo Brunei**</mark>. Bandar Seri Begawan có dân số ước tính khoảng 50.000 người, và nếu tính cả toàn bộ Quận Brunei-Muara, vùng đô thị này có dân số ước tính là 279.924 người. 
>
> Từ nguyên học
>
> Tên ban đầu của thành phố này là "Bandar Brunei" hoặc "Brunei Town" trong tiếng Anh. Năm 1967, Quốc vương Omar Ali Saifuddien III thoái vị để nhường ngôi cho con trai cả là Hassanal Bolkiah và nhận tước hiệu "Seri Begawan". Bolkiah sau đó được bổ nhiệm làm bộ trưởng quốc phòng và vào ngày 5 tháng 10 năm 1970, ông đã đổi tên thành phố để vinh danh người cha quá cố của mình. Từ "Begawan" cũng được dùng cho các vị quân chủ Brunei đã thoái vị, từ này có nguồn gốc từ tiếng Phạn mang nghĩa là "thần linh": भगवान् bhagavān.

**Chunk 2** — `doc_id`: `doc0007` | `chunk_id`: `doc0007_c0011` | `score`: `0.6691` — ⚠️ [THÔNG TIN LIÊN QUAN]
> ...Sungai Kedayan, Peramu, Saba, và Tamoi.
>
> Địa lý
>
> <mark>**Bandar Seri Begawan nằm ở tọa độ 4°53'25"B, 114°56'32"Đ, trên bờ bắc của sông Brunei**</mark>.
>
> Khí hậu
>
> <mark>**Brunei**</mark> có khí hậu rừng mưa nhiệt đới tương đối nóng và ẩm. Thành phố có lượng mưa lớn quanh năm với gió mùa Đông Bắc thổi từ tháng 12 đến tháng 3, trong khi gió mùa Đông Nam kéo dài từ khoảng tháng 6 đến tháng 10. Năm 2010, nhiệt độ trung bình của thành phố dao động từ 24 °C đến 35 °C}}, với tháng 3 là tháng nóng nhất và tháng 12 là tháng lạnh nhất.

**Chunk 3** — `doc_id`: `doc0007` | `chunk_id`: `doc0007_c0009` | `score`: `0.6629` — ✅ [CÓ ĐÁP ÁN]
> ...văn phòng tại thành phố: một đặt bên trong cung điện Istana Nurul Iman và một đặt tại đường Jalan Kumbang Pasang. 
>
> Chính quyền địa phương và định nghĩa thành phố
>
> Thành phố được điều hành bởi Cục Đô thị Bandar Seri Begawan, cơ quan ban đầu chịu trách nhiệm duy trì vệ sinh và cung cấp dịch vụ cho đô thị. Thành phố đạt quy chế thành phố vào năm 1920. 
>
> Với diện tích 100,36 km², <mark>**thành phố nằm ở quận đông dân nhất của Brunei là Quận Brunei-Muara**</mark>. Thành phố bao gồm các Mukim (đơn vị hành chính trực thuộc quận) sau: 
>
> * Kianggeh
> * Burong Pinggai Ayer
> * Sungai Kebun
> * Sungai Kedayan
> * Peramu
>
> * Saba
> * Tamoi
> * Berakas A
> * Berakas B
> * Gadong A
>
> * Gadong B
> * Kilanas
> * Kota Batu
> * Lumapas
> * Sengkurong

**Chunk 4** — `doc_id`: `doc0007` | `chunk_id`: `doc0007_c0010` | `score`: `0.6585` — ⚠️ [THÔNG TIN LIÊN QUAN]
> ...Ayer
> * Sungai Kebun
> * Sungai Kedayan
> * Peramu
>
> * Saba
> * Tamoi
> * Berakas A
> * Berakas B
> * Gadong A
>
> * Gadong B
> * Kilanas
> * Kota Batu
> * Lumapas
> * Sengkurong
>
> Tuy nhiên, 6 mukim được gọi chung là Kampong Ayer hay Làng Nổi (Water Village), bao gồm: Burong Pinggai Ayer, Sungai Kebun, Sungai Kedayan, Peramu, Saba, và Tamoi.
>
> Địa lý
>
> <mark>**Bandar Seri Begawan nằm ở tọa độ 4°53'25"B, 114°56'32"Đ, trên bờ bắc của sông Brunei**</mark>.
>
> Khí hậu

**Chunk 5** — `doc_id`: `doc0007` | `chunk_id`: `doc0007_c0001` | `score`: `0.6415` — ⚠️ [THÔNG TIN LIÊN QUAN]
> ...Từ "Begawan" cũng được dùng cho các vị quân chủ <mark>**Brunei**</mark> đã thoái vị, từ này có nguồn gốc từ tiếng Phạn mang nghĩa là "thần linh": भगवान् bhagavān. Bên cạnh đó, Seri Begawan được hiểu là "đấng được ban phước" trong tiếng Phạn. Seri xuất phát từ kính ngữ tiếng Phạn श्री Sri, còn Bandar bắt nguồn từ tiếng Ba Tư thông qua các ngôn ngữ Ấn Độ và ban đầu có nghĩa là "bến cảng" hoặc "nơi trú ẩn". Trong tiếng Mã Lai, bandar được hiểu là một "thị trấn" hoặc một "thành phố".
>
> Lịch sử

---

## tc_2816 — [LỖI GENERATION]

- **Câu hỏi:** Loài bò sát nào chỉ có hai loài, một loài sống ở sông Mississippi và loài còn lại ở Trung Quốc?
- **Đáp án chuẩn (`ground_truth`):** Cá sấu mõm ngắn (Alligator)
- **Tài liệu đích (`target_doc_ids`):** doc0011
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết ("I do not know")
- **Điểm số:** Exact Match = `0` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Nguồn truy xuất có nhắc rõ đến "alligators" (cá sấu mõm ngắn) như một phân nhóm của bộ Cá sấu (Crocodilia). Dự đoán "I do not know" đã không trích xuất được thông tin này từ nguồn, khiến nó không trung thành (unfaithful) với văn bản được cung cấp. Ngoài ra, dự đoán không khớp với đáp án chuẩn "Alligator", dẫn đến điểm correctness là 0.0.

### Nguồn Retrieval đã trả về

> ⚠️ **Ghi chú:** Chunk 3 chỉ nhắc đến từ khóa `cá sấu mõm ngắn (alligators)` trong danh sách bộ Cá sấu, **không có thông tin** về việc chỉ có hai loài hay phân bố ở sông Mississippi và Trung Quốc.

**Chunk 1** — `doc_id`: `doc0011` | `chunk_id`: `doc0011_c0001` | `score`: `0.6470`
> ...Hylonomus và Casineria. Ngoài các loài bò sát còn sinh tồn, có rất nhiều nhóm đa dạng hiện đã tuyệt chủng, trong một số trường hợp là do các sự kiện tuyệt chủng hàng loạt. Đặc biệt, sự kiện tuyệt chủng kỷ Phấn Trắng–Cổ Cận (K–Pg) đã xóa sổ thằn lằn bay (pterosaurs), thằn lằn cổ dài dưới nước (plesiosaurs), khủng long hông chim (ornithischians), và khủng long chân thằn lằn (sauropods), cũng như nhiều loài khủng long chân thú (theropods, ví dụ: tyrannosaurids và dromaeosaurids), crocodyliforms, và bộ có vảy (squamates, ví dụ: thương long mosasaurids).
>
> Các loài bò sát không phải chim hiện đại sinh sống ở mọi châu lục ngoại trừ Nam Cực (Nếu chim được xếp vào loài bò sát, thì mọi châu lục đều có loài sinh sống.) Một số phân nhóm còn sinh tồn được công nhận: Bộ Rùa (Testudines - rùa biển, rùa nước ngọt và rùa cạn), khoảng 400 loài; Bộ Đầu mỏ (Sphenodontia - nhông tuatara từ New Zealand), 1 loài; Bộ Có vảy (Squamata - thằn lằn, rắn và thằn lằn giun), hơn 9.600 loài; Bộ Cá sấu (Crocodilia - cá sấu thường (crocodiles),

**Chunk 2** — `doc_id`: `doc0011` | `chunk_id`: `doc0011_c0000` | `score`: `0.6183`
> Bò sát là một nhóm (Reptilia) động vật bốn chân bao gồm rùa, cá sấu, rắn, thằn lằn giun (amphisbaenians), thằn lằn, nhông tuatara ngày nay và các họ hàng đã tuyệt chủng của chúng. Ngành nghiên cứu các nhóm bò sát truyền thống này, trong lịch sử được kết hợp cùng với lưỡng cư hiện đại, được gọi là bò sát - lưỡng cư học (herpetology).
>
> Những loài tiền bò sát sớm nhất được biết đến xuất hiện cách đây khoảng 312 triệu năm vào kỷ Than đá, tiến hóa từ các loài động vật bốn chân giống bò sát (reptiliomorph tetrapods) bậc cao ngày càng thích nghi với đời sống trên cạn khô ráo. Một số ví dụ ban đầu bao gồm các loài giống thằn lằn như Hylonomus và Casineria. Ngoài các loài bò sát còn sinh tồn, có rất nhiều nhóm đa dạng hiện đã tuyệt chủng, trong một số trường hợp là do các sự kiện tuyệt chủng hàng loạt.

**Chunk 3** — `doc_id`: `doc0011` | `chunk_id`: `doc0011_c0002` | `score`: `0.6114` — ⚠️ [CHỈ NHẮC TỪ KHÓA]
> ...khoảng 400 loài; Bộ Đầu mỏ (Sphenodontia - nhông tuatara từ New Zealand), 1 loài; Bộ Có vảy (Squamata - thằn lằn, rắn và thằn lằn giun), hơn 9.600 loài; Bộ Cá sấu (Crocodilia - cá sấu thường (crocodiles), cá sấu Ấn Độ (gavials), cá sấu caiman, và <mark>**cá sấu mõm ngắn (alligators)**</mark>), 25 loài; và Lớp Chim (Aves), 10.000 loài. Vì một số loài bò sát có quan hệ họ hàng gần với chim hơn là với các loài bò sát khác (cá sấu có họ hàng gần với chim hơn là với thằn lằn), nhiều nhà khoa học hiện đại muốn đưa Reptilia thành một nhóm đơn ngành và do đó cũng bao gồm cả các loài chim, ngày nay gồm hơn 10.000 loài.

**Chunk 4** — `doc_id`: `doc0011` | `chunk_id`: `doc0011_c0005` | `score`: `0.6058`
> ...dài tối đa 17 mm cho đến cá sấu nước mặn, Crocodylus porosus, loài có thể đạt chiều dài 6 m và nặng hơn 1000 kg.
>
> Phân loại
>
> Lịch sử nghiên cứu
>
> Vào thế kỷ 18, ngay từ khi bắt đầu phân loại, bò sát đã được xếp chung với lưỡng cư. Linnaeus, khi nghiên cứu ở Thụy Điển vốn ít loài, nơi rắn lục thông thường và rắn cỏ thường được tìm thấy khi đang săn mồi dưới nước, đã xếp tất cả các loài bò sát và lưỡng cư vào lớp "III – Amphibia" trong tác phẩm Systema Naturæ của mình. 
> Hai thuật ngữ "bò sát" ("reptile") và "lưỡng cư" ("amphibian") phần lớn được dùng thay thế cho nhau, trong đó "reptile" (từ tiếng Latin repere, nghĩa là "bò, trườn") được người Pháp ưa chuộng hơn. Josephus Nicolaus Laurenti là người đầu tiên sử dụng chính thức thuật ngữ "Reptilia" cho một tập hợp mở rộng các loài bò sát và lưỡng cư về cơ bản tương tự như của Linnaeus.

**Chunk 5** — `doc_id`: `doc0011` | `chunk_id`: `doc0011_c0013` | `score`: `0.5995`
> ...phía sau hốc mắt. Hệ thống phân loại này được khởi xướng bởi Henry Fairfield Osborn và được hoàn thiện, phổ biến qua tác phẩm kinh điển Vertebrate Paleontology của Romer. Bốn phân lớp đó là:
> * Anapsida – không có cửa sổ thái dương – gồm cotylosaurs và Chelonia (rùa và các loài họ hàng). Phân loại này không phản ánh bằng chứng phân tử hiện đại, vốn xếp rùa vào nhóm Diapsida.
> * Synapsida – một cửa sổ thái dương thấp – gồm pelycosaurs và therapsids (những loài 'bò sát giống thú')
> * Euryapsida – một cửa sổ thái dương cao (nằm trên xương sau ổ mắt và xương vảy) – gồm protorosaurs (các loài bò sát nhỏ giống thằn lằn thời kỳ đầu) và các loài sống ở biển như sauropterygians và ngư long (ichthyosaurs), trong đó ngư long được gọi là Parapsida trong công trình của Osborn.
> * Diapsida – hai cửa sổ thái dương – hầu hết các loài bò sát, bao gồm thằn lằn, rắn, cá sấu, khủng long và thằn lằn bay (pterosaurs).

---

## tc_2265 — [LỖI GENERATION]

- **Câu hỏi:** Bác sĩ Crippen đã sát hại ai?
- **Đáp án chuẩn (`ground_truth`):** Vợ của ông ấy ("His wife")
- **Tài liệu đích (`target_doc_ids`):** doc0012
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Cora Henrietta Crippen
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** Nguồn truy xuất xác định rõ Cora Henrietta Crippen là vợ của bác sĩ Crippen. Dự đoán này rất chính xác vì nó cung cấp tên riêng cụ thể của người được mô tả trong đáp án chuẩn "His wife" (Vợ của ông ấy).

### Nguồn Retrieval đã trả về

> ✅ **Ghi chú:** Chunk 4 nêu trực tiếp đáp án (**vợ mình là Cora Henrietta Crippen**).

**Chunk 1** — `doc_id`: `doc0012` | `chunk_id`: `doc0012_c0004` | `score`: `0.7562`
> ...Gia đình Crippen cuối cùng chuyển đến số 39 Hilldrop Crescent, đường Camden, Holloway, London vào năm 1905, nơi họ nhận người thuê trọ để tăng thêm thu nhập ít ỏi của Crippen. Cora đã ngoại tình với một trong những người thuê trọ này, và đến lượt mình, Crippen đã cặp bồ với Le Neve vào năm 1908.
>
> Vụ án mạng và hậu quả
>
> Sau một bữa tiệc tại nhà họ vào ngày 31 tháng 1 năm 1910, Cora biến mất. Hawley Crippen tuyên bố rằng bà đã trở về Hoa Kỳ, và sau đó nói thêm rằng bà đã qua đời và được hỏa táng ở California. Trong khi đó, nhân tình của ông, Ethel "Le Neve" Neave, dọn vào sống ở Hilldrop Crescent và bắt đầu công khai mặc quần áo cũng như đeo trang sức của Cora.

**Chunk 2** — `doc_id`: `doc0012` | `chunk_id`: `doc0012_c0001` | `score`: `0.7409`
> ...Người ta cho rằng phần thi hài được phát hiện trong hầm nhà của ông thực chất là của một người đàn ông. Những kết luận này vẫn còn gây tranh cãi. 
>
> Thời thơ ấu và sự nghiệp
>
> Crippen sinh ra ở Coldwater, Michigan, là con của Andresse Skinner (mất năm 1909) và Myron Augustus Crippen (1827–1910), một thương gia. "Hawley Harvey Crippen", [http://www.oxforddnb.com/ Từ điển Tiểu sử Quốc gia Oxford (Oxford Dictionary of National Biography)] Crippen ban đầu theo học tại Trường Y khoa Vi lượng đồng căn Đại học Michigan và tốt nghiệp Trường Cao đẳng Y khoa Vi lượng đồng căn Cleveland vào năm 1884. Người vợ đầu của Crippen, Charlotte, qua đời vì đột quỵ vào năm 1892, và Crippen đã gửi gắm cậu con trai hai tuổi Hawley Otto cho cha mẹ mình đang sống ở California chăm sóc.

**Chunk 3** — `doc_id`: `doc0012` | `chunk_id`: `doc0012_c0015` | `score`: `0.7384`
> ...kết tội Crippen phạm tội giết người. Ông bị treo cổ bởi John Ellis, với sự hỗ trợ của William Willis, vào lúc 9 giờ sáng ngày 23 tháng 11 năm 1910 tại Nhà tù Pentonville, London.
>
> Le Neve chỉ bị truy tố với tội danh đồng lõa sau khi vụ án xảy ra và được tuyên trắng án. Bà di cư sang Hoa Kỳ vào đúng buổi sáng người tình bị hành quyết. Theo di nguyện của ông, bức ảnh của bà đã được đặt vào quan tài và chôn cất cùng ông.
>
> Mặc dù ngôi mộ của Crippen trong khuôn viên nhà tù không có bia đá đánh dấu, theo truyền miệng thì ngay sau khi ông được chôn cất, một bụi hoa hồng đã được trồng phía trên mộ. Một số người thân của ông ở Michigan đã bắt đầu vận động để đưa hài cốt của ông hồi hương về Hoa Kỳ.
>
> Những động cơ có thể dẫn đến vụ án mạng

**Chunk 4** — `doc_id`: `doc0012` | `chunk_id`: `doc0012_c0000` | `score`: `0.7378` — ✅ [CÓ ĐÁP ÁN]
> Hawley Harvey Crippen (11 tháng 9 năm 1862 – 23 tháng 11 năm 1910), thường được biết đến với tên gọi Bác sĩ Crippen, là một bác sĩ vi lượng đồng căn, chuyên gia tai mắt và người pha chế thuốc người Mỹ. <mark>**Ông bị treo cổ tại Nhà tù Pentonville vì tội sát hại vợ mình là Cora Henrietta Crippen**</mark>, và là nghi phạm đầu tiên bị bắt nhờ sự hỗ trợ của điện báo vô tuyến.
>
> Năm 2007, bằng chứng DNA đã đặt nghi vấn về danh tính thi thể được trình trước bồi thẩm đoàn, <mark>**vốn được cho là vợ của Crippen**</mark>. Người ta cho rằng phần thi hài được phát hiện trong hầm nhà của ông thực chất là của một người đàn ông. Những kết luận này vẫn còn gây tranh cãi. 
>
> Thời thơ ấu và sự nghiệp

**Chunk 5** — `doc_id`: `doc0012` | `chunk_id`: `doc0012_c0002` | `score`: `0.7278`
> ...Người vợ đầu của Crippen, Charlotte, qua đời vì đột quỵ vào năm 1892, và Crippen đã gửi gắm cậu con trai hai tuổi Hawley Otto cho cha mẹ mình đang sống ở California chăm sóc.
>
> Sau khi lấy bằng hành nghề vi lượng đồng căn, Crippen bắt đầu làm việc tại New York, nơi vào năm 1894 ông kết hôn với người vợ thứ hai, Corrine "Cora" Turner (nghệ danh: Belle Elmore), tên khai sinh là Kunigunde Mackamotski, có mẹ là người Đức và cha là người Ba Lan gốc Nga. Bà là một ca sĩ phòng trà khao khát nổi tiếng và công khai ngoại tình. Năm 1894, Crippen bắt đầu làm việc cho Dr Munyon's, một công ty dược phẩm vi lượng đồng căn. Năm 1897, Crippen và vợ chuyển đến Anh. Bằng cấp y khoa tại Mỹ của ông không đủ điều kiện để ông được phép hành nghề bác sĩ tại Vương quốc Anh.

---

## tc_2457 — [LỖI GENERATION]

- **Câu hỏi:** Tên của quần đảo gồm 1.196 hòn đảo ở Bắc Ấn Độ Dương, không có đảo nào lớn hơn năm dặm vuông là gì?
- **Đáp án chuẩn (`ground_truth`):** Maldives
- **Tài liệu đích (`target_doc_ids`):** doc0014
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết ("I do not know")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán "I do not know" (Tôi không biết) trung thành (faithful) ở mức độ không đưa ra bất kỳ thông tin bịa đặt hay sai lệch nào từ nguồn truy xuất. Tuy nhiên, nó hoàn toàn sai vì không cung cấp được đáp án cụ thể (Maldives) vốn vừa có trong đáp án chuẩn vừa được nhắc rõ ràng trong nguồn truy xuất.

### Nguồn Retrieval đã trả về

> ⚠️ **Ghi chú:** Chunk 1 và Chunk 4 có nhắc đến **Maldives** là nhóm đảo/quốc đảo ở Ấn Độ Dương, nhưng **không có thông tin** về số lượng 1.196 hòn đảo hay diện tích dưới năm dặm vuông.

**Chunk 1** — `doc_id`: `doc0014` | `chunk_id`: `doc0014_c0012` | `score`: `0.6300` — ⚠️ [CHỈ NHẮC TỪ KHÓA]
> ...các cảng thương mại trên bờ biển Sừng châu Phi và Ấn Độ vào khoảng năm 1 sau Công nguyên. Trong số các khu định cư giao thương này có Mosylon và Opone trên vùng duyên hải Biển Đỏ.
>
> Không giống như Thái Bình Dương, nơi nền văn minh của người Polynesia đã vươn tới hầu hết các hòn đảo và rạn san hô vòng xa xôi để định cư trên đó, hầu như tất cả các đảo, quần đảo và rạn san hô vòng ở Ấn Độ Dương đều không có người ở cho đến thời kỳ thuộc địa. Mặc dù có nhiều nền văn minh cổ đại ở các quốc gia ven biển châu Á và một phần châu Phi, <mark>**Maldives là nhóm đảo duy nhất ở khu vực Trung Ấn Độ Dương**</mark> nơi một nền văn minh cổ đại phát triển hưng thịnh. Tàu thuyền của người Maldives đã sử dụng Hải lưu Gió mùa Ấn Độ để đi đến các bờ biển lân cận. 

**Chunk 2** — `doc_id`: `doc0014` | `chunk_id`: `doc0014_c0016` | `score`: `0.6090`
> ...tuyến hàng hải tự do. Vương quốc Anh và Hoa Kỳ duy trì một căn cứ quân sự trên rạn san hô vòng Diego Garcia ở giữa Ấn Độ Dương.
>
> Thời kỳ đương đại 
>
> Vào ngày 26 tháng 12 năm 2004, các quốc gia xung quanh Ấn Độ Dương đã bị tàn phá bởi một trận sóng thần do trận động đất Ấn Độ Dương năm 2004 gây ra. Những con sóng đã khiến hơn 226.000 người thiệt mạng và hơn 1 triệu người mất nhà cửa.
>
> Vào cuối những năm 2000, đại dương này trở thành một điểm nóng của hoạt động cướp biển. Đến năm 2013, các cuộc tấn công ngoài khơi vùng Sừng châu Phi đã giảm dần nhờ lực lượng an ninh tư nhân hoạt động tích cực và các cuộc tuần tra của hải quân quốc tế, đặc biệt là Hải quân Ấn Độ. 
>
> Thương mại

**Chunk 3** — `doc_id`: `doc0014` | `chunk_id`: `doc0014_c0015` | `score`: `0.6068`
> ...Ấn Độ Dương, sau Hiệp ước Tordesillas với Bồ Đào Nha. Đến năm 1815, Anh trở thành cường quốc chính tại Ấn Độ Dương.
>
> Thời kỳ công nghiệp
>
> Việc khánh thành Kênh đào Suez vào năm 1869 đã khơi dậy trở lại mối quan tâm của châu Âu đối với phương Đông, nhưng không quốc gia nào thành công trong việc thiết lập thế độc tôn thương mại. Kể từ Thế chiến II, Vương quốc Anh buộc phải rút khỏi khu vực này, nhường chỗ cho Ấn Độ, Liên Xô và Hoa Kỳ. Hai nước sau đã cố gắng thiết lập quyền bá chủ bằng cách đàm phán để đặt các căn cứ hải quân. Tuy nhiên, các quốc gia đang phát triển tiếp giáp đại dương này mong muốn biến nơi đây thành một "vùng hòa bình" để họ có thể tự do sử dụng các tuyến đường hàng hải. Vương quốc Anh và Hoa Kỳ duy trì một căn cứ quân sự trên rạn san hô vòng Diego Garcia ở giữa Ấn Độ Dương.
>
> Thời kỳ đương đại 

**Chunk 4** — `doc_id`: `doc0014` | `chunk_id`: `doc0014_c0021` | `score`: `0.6035` — ⚠️ [CHỈ NHẮC TỪ KHÓA]
> ...Hambantota, Colombo và Sonadia. Điều này đã châm ngòi cho một cuộc tranh luận về những hệ lụy chiến lược của các khoản đầu tư này. 
>
> Các quốc gia và vùng lãnh thổ tiếp giáp
>
> Những hòn đảo nhỏ nằm rải rác dọc theo rìa lục địa. Các quốc đảo nằm trong đại dương này gồm Madagascar (hòn đảo lớn thứ tư thế giới), Bahrain, Comoros, <mark>**Maldives**</mark>, Mauritius, Seychelles và Sri Lanka. Quần đảo Indonesia và quốc đảo Đông Timor tiếp giáp đại dương này ở phía đông.
>
> Đi gần đúng theo chiều kim đồng hồ, các quốc gia và vùng lãnh thổ (in nghiêng) có đường bờ biển giáp Ấn Độ Dương (bao gồm Biển Đỏ và Vịnh Ba Tư) là:
>
> ; Châu Phi
>
> \*
> \*
> \*
> \*' (Pháp - FRA)
> * (Mayotte và Réunion)
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
>
> ; Châu Á
>
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*' (Vương quốc Anh - UK)
> \*
> \*
> \*
> \*
> \*
> \*
> \*
> \*' (Úc - AUS)
> \*
>
> ; Châu Úc - Á (Australasia)
> * Quần đảo Ashmore và Cartier (Úc - AUS)
> \*
> \*

**Chunk 5** — `doc_id`: `doc0014` | `chunk_id`: `doc0014_c0001` | `score`: `0.5941`
> ...Sống núi Chín Mươi Đông (Ninety East Ridge). Cần lưu ý rằng các dải điểm nóng này đã bị phá vỡ bởi các sống núi tách giãn vẫn đang hoạt động đã đề cập ở trên.
>
> Sinh vật biển
>
> Trong số các đại dương nhiệt đới, tây Ấn Độ Dương là nơi tập trung một trong những đợt nở hoa thực vật phù du lớn nhất vào mùa hè, nhờ những cơn gió mùa mạnh mẽ. Tác động của gió mùa dẫn đến hiện tượng nước trồi ven bờ và ngoài khơi mạnh mẽ, đưa các chất dinh dưỡng lên tầng nước phía trên, nơi có đủ ánh sáng cho quá trình quang hợp và sản sinh thực vật phù du. Những đợt nở hoa thực vật phù du này nuôi dưỡng hệ sinh thái biển, đóng vai trò là nền tảng của lưới thức ăn biển, và cuối cùng nuôi sống các loài cá lớn hơn. Ấn Độ Dương chiếm tỷ trọng lớn thứ hai về sản lượng đánh bắt cá ngừ có giá trị kinh tế cao nhất.

---

## tc_1735 — [LỖI GENERATION]

- **Câu hỏi:** Mike Hawthorn, một cựu vô địch thế giới đua xe Công thức 1, đã giành chiến thắng bao nhiêu chặng trong số 45 chặng đua của mình?
- **Đáp án chuẩn (`ground_truth`):** Ba ("Three")
- **Tài liệu đích (`target_doc_ids`):** doc0015
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết ("I do not know")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán "I do not know" (Tôi không biết) trung thành (faithful) với nguồn truy xuất vì văn bản được cung cấp không nêu rõ con số "ba" ("three") trong ngữ cảnh có thể trả lời câu hỏi đặt ra (chẳng hạn như tổng số chiến thắng tại giải Grand Prix). Nguồn có nhắc ông đang "chạy ở vị trí thứ ba" ("running third") và đề cập đến chiếc "Vanwall thứ ba" ("third Vanwall"), nhưng không đưa ra số lượng tương ứng với đáp án chuẩn. Do đó, dự đoán trung thành vì không bịa đặt, nhưng lại sai vì không khớp với giá trị đáp án chuẩn là "Three" (Ba).

### Nguồn Retrieval đã trả về

> ❌ **Ghi chú:** Không có chunk nào chứa đáp án (tổng số 3 chiến thắng Công thức 1 trong 45 chặng). Chunk 5 chỉ nhắc đến "chiếc Vanwall thứ ba" và "vị trí thứ ba", không phải số chặng thắng.

**Chunk 1** — `doc_id`: `doc0015` | `chunk_id`: `doc0015_c0000` | `score`: `0.7320`
> John Michael Hawthorn (10 tháng 4 năm 1929 – 22 tháng 1 năm 1959) là một tay đua ô tô người Anh. Ông trở thành tay đua vô địch thế giới Công thức 1 đầu tiên của Vương quốc Anh vào năm 1958, ngay sau đó ông tuyên bố giải nghệ, do bị ảnh hưởng sâu sắc bởi cái chết của người đồng đội và người bạn Peter Collins hai tháng trước đó tại giải Grand Prix Đức năm 1958. Hawthorn cũng từng giành chiến thắng tại giải đua 24 Hours of Le Mans năm 1955, nhưng luôn bị ám ảnh bởi sự liên quan của mình trong vụ tai nạn thảm khốc đã làm lu mờ cuộc đua đó. Hawthorn qua đời trong một vụ tai nạn giao thông sáu tháng sau khi giải nghệ; khi đó ông đang mắc một căn bệnh nan y.
>
> Thời thơ ấu

**Chunk 2** — `doc_id`: `doc0015` | `chunk_id`: `doc0015_c0001` | `score`: `0.7297`
> ...vụ tai nạn thảm khốc đã làm lu mờ cuộc đua đó. Hawthorn qua đời trong một vụ tai nạn giao thông sáu tháng sau khi giải nghệ; khi đó ông đang mắc một căn bệnh nan y.
>
> Thời thơ ấu
>
> Mike Hawthorn sinh ra ở Mexborough, West Riding of Yorkshire, Anh, là con của Leslie và Winifred (nhũ danh Symonds) Hawthorn, và theo học tại Trường Cao đẳng Ardingly, West Sussex, tiếp theo là học tại trường kỹ thuật Chelsea và thực tập tại một hãng sản xuất xe thương mại. Cha ông sở hữu Tourist Trophy Garage ở Farnham, được nhượng quyền cung cấp và bảo dưỡng nhiều thương hiệu xe hiệu suất cao bao gồm Jaguar và Ferrari. Cha ông từng đua mô tô và ủng hộ sự nghiệp đua xe của con trai; khi ông ấy cũng qua đời trong một vụ tai nạn giao thông vào năm 1954, Mike Hawthorn đã thừa kế cơ sở kinh doanh này. 
>
> Sự nghiệp đua xe

**Chunk 3** — `doc_id`: `doc0015` | `chunk_id`: `doc0015_c0018` | `score`: `0.7062`
> ...Hawthorn, nhưng Hawthorn đã từ chối. Sự từ chối của ông không phải là một hành động ích kỷ, bởi vì nếu ông thắng, tiền thưởng sẽ được chuyển cho Mlle. Delaunay, mẹ của con ông. Khi họ rời bệnh viện ở Reims, Hawthorn chỉ đá một vỏ lon bia nằm trên mặt đất; Collins đã đá trả lại. Shaw, D. (2012). One Glorious Hour: A True Story: July 1958-January 1959. D B Publishing, 2012. ISBN 9781780910437
>
> Đời tư
>
> Mike Hawthorn chưa từng kết hôn, nhưng có một người con trai, Arnaud Michael Delaunay, với một cô gái trẻ mà ông gặp ở Reims sau khi giành chiến thắng tại giải Grand Prix Pháp năm 1953. Vào thời điểm qua đời, ông đã đính hôn với người mẫu thời trang Jean Howarth, người sau này kết hôn với một tay đua khác, Innes Ireland, vào năm 1992. Nixon, C. (1991). Mon Ami Mate. Transport Bookman Publications. 400 trang. ISBN 9780851840475

**Chunk 4** — `doc_id`: `doc0015` | `chunk_id`: `doc0015_c0002` | `score`: `0.6961`
> ...từng đua mô tô và ủng hộ sự nghiệp đua xe của con trai; khi ông ấy cũng qua đời trong một vụ tai nạn giao thông vào năm 1954, Mike Hawthorn đã thừa kế cơ sở kinh doanh này. 
>
> Sự nghiệp đua xe
>
> Mike Hawthorn có màn ra mắt thi đấu trên chiếc Riley Ulster Imp đời 1934 của mình, biển số KV 9475, giành chiến thắng ở hạng mục xe thể thao 1.100 c.c. tại giải Brighton Speed Trials vào ngày 2 tháng 9 năm 1950. Năm 1951, khi lái chiếc T.T. Riley 1,5 lít, ông đã tham gia giải Motor Sport Brooklands Memorial Trophy, một cuộc thi kéo dài cả mùa giải được tổ chức tại Goodwood, và giành chiến thắng với cách biệt một điểm. Ông cũng giành chiến thắng tại giải Ulster Trophy Handicap ở Dundrod và Leinster Trophy ở Wicklow trong năm đó. 

**Chunk 5** — `doc_id`: `doc0015` | `chunk_id`: `doc0015_c0013` | `score`: `0.6888`
> ...của Moss. Trong chặng đua cuối cùng, giải Grand Prix Maroc năm 1958, Hawthorn đã lái theo chiến thuật bảo toàn nhằm giữ vị trí phía trên các đồng đội của Moss ở đội Vanwall. Xe của Brooks bị hỏng khi đang dẫn sát nút trước Hawthorn, còn Stuart Lewis-Evans trên chiếc Vanwall thứ ba đã gặp tai nạn sau một nỗ lực tuyệt vọng nhằm vượt lên qua đoàn xe và thách thức Hawthorn đang chạy ở vị trí thứ ba; Evans sau đó qua đời vì bỏng. Trong những vòng cuối, Phil Hill đang ở vị trí thứ hai đã giảm tốc độ và vẫy tay nhường Hawthorn vượt qua để giành đủ điểm đoạt chức Vô địch; đây là chức vô địch đầu tiên từng được một tay đua người Anh giành được. Bailey Skilleter, “Mike Hawthorn: Golden Boy" (PJ Publishing Ltd., ISBN 978-1-908658-06-7, 2015) 
>
> Sau khi giành danh hiệu, Hawthorn lập tức tuyên bố giải nghệ khỏi Công thức 1.

---

## qz_78 — [LỖI RETRIEVAL]

- **Câu hỏi:** Con số nào trong trò chơi Bingo đôi khi được gọi là "các loại của Heinz" (Heinz varieties)?
- **Đáp án chuẩn (`ground_truth`):** 57
- **Tài liệu đích (`target_doc_ids`):** doc0023
- **Retrieval Hit Rate (dense):** 0

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết. ("I do not know.")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Nguồn truy xuất không chứa giá trị '57' hoặc bất kỳ thông tin nào liên quan đến Đáp án chuẩn. Do đó, Dự đoán trung thành (faithful) với nguồn bằng cách không bịa đặt một câu trả lời không có trong đó. Tuy nhiên, nó bị chấm sai vì không cung cấp được giá trị của Đáp án chuẩn.

### Nguồn Retrieval đã trả về

**Chunk 1** — `doc_id`: `doc0035` | `chunk_id`: `doc0035_c0010` | `score`: `0.5669`
> ...(phát âm cổ điển nătes), vốn là danh từ số nhiều; dạng số ít, natis (mông), hiếm khi được sử dụng. Có nhiều từ thông tục dùng để chỉ bộ phận này, bao gồm:
>
> * Backside (mặt sau), posterior (phần sau), behind (phía sau) và các từ phái sinh của nó (hind-quarters, hinder hoặc từ giảm nhẹ mang tính trẻ con "heinie" (chỉ dùng ở Mỹ), đúng nghĩa là toàn bộ phần cơ thể phía sau chỗ nối chân sau và thân), rear hoặc rear-end (phần đuôi), derrière (tiếng Pháp nghĩa là "phía sau")—tất cả đều là mô tả thuần túy về vị trí, tương tự như cách dùng thiếu chính xác của từ rump (như trong 'rump roast', sau một trận đòn 'nóng rát'), thighs (đùi), upper legs (phần chân trên); các từ tương tự gồm có:
>   * Aft, stern và poop, có nguồn gốc hàng hải; trong biệt ngữ đi biển, buttocks cũng chỉ phần sau cùng của thân tàu nằm trên mớn nước và phía trước bánh lái, hòa vào phần thon đuôi (run) dưới mớn nước
>   * Caboose, ban đầu là bếp của tàu làm bằng gỗ

**Chunk 2** — `doc_id`: `doc0035` | `chunk_id`: `doc0035_c0019` | `score`: `0.5589`
> ...Fanny; vì hiếm khi có một cô Fanny sẵn lòng, nên luôn có một bức tranh, tượng gỗ hoặc đồ gốm thay thế để mông của Fanny luôn có sẵn. 
> * Fourth point of contact (điểm tiếp xúc thứ tư): trong tiếng lóng quân đội, bắt nguồn từ trình tự hạ cánh chuẩn khi nhảy dù
> * Fundament (nghĩa đen là "nền tảng", không phổ biến theo nghĩa chung này trong tiếng Anh, nhưng được dùng để chỉ mông từ năm 1297)
> * Gand hoặc Gaand: một từ phái sinh từ tiếng Hindi
> * Hams, cũng như buttocks thường ở dạng số nhiều, đặt theo tên phần thịt cắt từ vị trí tương ứng của con lợn; pressed ham dùng để chỉ hành động tụt quần khoe mông áp vào cửa sổ; brawn, một danh từ số ít bắt nguồn từ tiếng Frank chỉ giăm bông hoặc thịt quay, cũng được dùng để chỉ cả phần cơ thể nhiều cơ bắp (nhưng ở tay hoặc chân) hoặc thịt lợn rừng, đặc biệt là thịt quay
> * Hurdies: tiếng Scotland, chưa rõ nguồn gốc, cũng được dùng để chỉ toàn bộ phần mông
> * Haunches (phần hông/mông)
> \*

**Chunk 3** — `doc_id`: `doc0006` | `chunk_id`: `doc0006_c0010` | `score`: `0.5542`
> ...một công tắc hoặc núm vặn, thay vì phải đổi đàn guitar. Những cây đàn kết hợp cả bộ thu âm áp điện (piezoelectric pickups) và bộ thu âm từ tính (magnetic pickups) đôi khi được gọi là đàn guitar lai (hybrid guitars). 
>
> Các biến thể lai giữa guitar acoustic và guitar điện cũng rất phổ biến. Ngoài ra còn có những biến thể độc đáo hơn, chẳng hạn như guitar có hai, ba, hoặc hiếm khi là bốn cần đàn, đủ mọi cách bố trí dây thay thế, cần đàn không phím (hầu như chỉ dùng trên guitar bass, nhằm mô phỏng âm thanh của đàn contrabass đứng), guitar âm thanh vòm 5.1, và những loại tương tự.
>
> Guitar bảy dây và tám dây

**Chunk 4** — `doc_id`: `doc0037` | `chunk_id`: `doc0037_c0043` | `score`: `0.5503`
> ...nấm truffle Burgundy đầu tiên được tìm thấy vào tháng 7 năm 2012 tại một trang trại nấm truffle ở Waipara. Nó nặng 330 g, và được tìm thấy bởi Rosie, chú chó săn thỏ (beagle) của chủ trang trại. 
>
> Từ nguyên học 
>
> Nguồn gốc của từ truffle dường như bắt nguồn từ thuật ngữ tiếng Latin, có nghĩa là "chỗ sưng" hoặc "cục u", biến đổi thành tufer- và sinh ra các thuật ngữ khác nhau ở châu Âu: tiếng Croatia, tiếng Đan Mạch, tiếng Hà Lan, tiếng Anh là truffle, tiếng Pháp, tiếng Đức, tiếng Ý, tiếng Ba Lan, tiếng Tây Ban Nha, tiếng Thụy Điển và...
>
> Từ tiếng Đức ("khoai tây") bắt nguồn từ thuật ngữ tiếng Ý chỉ nấm truffle do những điểm tương đồng bề ngoài. Trong tiếng Bồ Đào Nha, hai từ này là từ đồng nghĩa, trong đó từ sau gần với thuật ngữ tiếng Latin hơn.
>
> Sinh học 

**Chunk 5** — `doc_id`: `doc0037` | `chunk_id`: `doc0037_c0002` | `score`: `0.5473`
> ...thường được cho là có nguồn gốc từ vi khuẩn nội cộng sinh). Nấm, động vật và thực vật là những ví dụ về các giới sinh vật thuộc nhóm sinh vật nhân thực (eukaryotes).
>
> Các ước tính về số lượng loài hiện có trên Trái Đất dao động từ 10 triệu đến 14 triệu loài, trong đó chỉ khoảng 1,2 triệu loài đã được ghi nhận. Hơn 99% tổng số loài, tương đương hơn năm tỷ loài, từng sinh sống trên Trái Đất được ước tính là đã tuyệt chủng. Vào tháng 7 năm 2016, các nhà khoa học báo cáo đã xác định được một tập hợp gồm 355 gen từ Tổ tiên chung phổ quát cuối cùng (LUCA) của mọi sinh vật sống trên Trái Đất. 
>
> Từ nguyên học 

---

## tc_881 — [LỖI GENERATION]

- **Câu hỏi:** Tên người con trai là nhà thiết kế trang phục của Terence và Shirley Conran là gì?
- **Đáp án chuẩn (`ground_truth`):** Jasper
- **Tài liệu đích (`target_doc_ids`):** doc0025
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết ("I do not know")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán trung thành (faithful) với nguồn truy xuất vì văn bản được cung cấp có chứa thông tin về Jasper Conran (một nhà thiết kế thời trang và là con trai của Shirley Conran) nhưng không chứa bất kỳ thông tin nào liên quan đến khoáng vật Jasper (đá ngọc thạch anh) hoặc các tên gọi khác của nó như được liệt kê trong đáp án chuẩn. Do đó, việc trả lời "I do not know" (Tôi không biết) là một phản hồi hợp lệ dựa trên nguồn. Tuy nhiên, dự đoán bị chấm sai vì không khớp với thông tin trong đáp án chuẩn.

#### Astute RAG
- **Đáp án LLM:** Jasper Conran
- **Điểm số:** Exact Match = `1` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán trung thành (faithful) với nguồn truy xuất vì "Jasper Conran" được nhắc đến rõ ràng trong doc0025 là con trai của Shirley Conran. Tuy nhiên, dự đoán bị chấm sai vì nó xác định một người cụ thể (một nhà thiết kế), trong khi đáp án chuẩn lại đề cập đến khoáng vật "Jasper" và các tên gọi địa chất khác nhau của nó.

### Nguồn Retrieval đã trả về

**Chunk 1** — `doc_id`: `doc0025` | `chunk_id`: `doc0025_c0001` | `score`: `0.6690`
> ...cho tờ The Observer.
>
> Cuốn Lace đã trụ 13 tuần trong danh sách Sách bán chạy nhất của New York Times, đạt vị trí cao nhất là số 6, và được chuyển thể thành một loạt phim truyền hình ngắn tập của Mỹ vào thập niên 1980.
>
> Conran theo học tại Đại học Portsmouth. Bà đã được điều trị thành công bệnh ung thư da và từng mắc hội chứng mệt mỏi mãn tính (ME). Bà là vợ cũ của nhà thiết kế, chủ nhà hàng, nhà bán lẻ và nhà văn người Anh Ngài Terence Conran và là mẹ của Sebastian Conran cùng Jasper Conran, cả hai đều là nhà thiết kế. Hai người chồng sau của bà bao gồm Kevin O'Sullivan, hiện là chồng của Victoria Glendinning. Conran có nhà ở Pháp và London, và từng sống ở Monaco trong nhiều năm. 
>
> Bà nổi tiếng với việc sáng tạo ra các câu nói "Cuộc đời quá ngắn để nhồi một cây nấm" ("Life is too short to stuff a mushroom") và "Việc đầu tiên làm trước, việc thứ hai không bao giờ làm" ("First things first, second things never").

**Chunk 2** — `doc_id`: `doc0025` | `chunk_id`: `doc0025_c0000` | `score`: `0.6501`
> Shirley Conran (sinh ngày 21 tháng 9 năm 1932) là một tiểu thuyết gia và nhà báo người Anh. 
>
> Cuộc đời và tác phẩm
>
> Conran là một tác giả có sách bán chạy nhất, với các cuốn sách bao gồm Lace và Superwoman. Bà từng là cây bút chuyên mục cho tạp chí Vanity Fair, biên tập viên mảng phụ nữ của tờ The Daily Mail và cây bút viết bài chuyên đề cho tờ The Observer.
>
> Cuốn Lace đã trụ 13 tuần trong danh sách Sách bán chạy nhất của New York Times, đạt vị trí cao nhất là số 6, và được chuyển thể thành một loạt phim truyền hình ngắn tập của Mỹ vào thập niên 1980.

**Chunk 3** — `doc_id`: `doc0025` | `chunk_id`: `doc0025_c0003` | `score`: `0.5866`
> ...Warner Brothers nhưng chưa bao giờ được sản xuất)
> *Crimson (1992)
> *Tiger Eyes (1994)
> *The Revenge (còn gọi là Revenge of Mimi Quinn, 1998)
> *The Amazing Umbrella Shop (1990)
>
> Phi hư cấu
>
> *Superwoman (1975)
> *Superwoman 2 (1977)
> *Futurewoman: How to Survive Life After Thirty (1979)
> *Superwoman in Action (1979)
> *The Magic Garden (1983)
> *Down with Superwoman: For Everyone Who Hates Housework (1990)
> *Money Stuff (2014) 
>
> Khác
>
> *Cuốn The Magic Garden đã được chuyển thể thành một chương trình máy tính và được Acornsoft phát hành cho dòng máy BBC Micro với tên gọi Shirley Conran's Magic Garden.

**Chunk 4** — `doc_id`: `doc0025` | `chunk_id`: `doc0025_c0002` | `score`: `0.5335`
> ...ở Monaco trong nhiều năm. 
>
> Bà nổi tiếng với việc sáng tạo ra các câu nói "Cuộc đời quá ngắn để nhồi một cây nấm" ("Life is too short to stuff a mushroom") và "Việc đầu tiên làm trước, việc thứ hai không bao giờ làm" ("First things first, second things never").
>
> ;Người sáng lập Maths Action
> Là một tổ chức độc lập, phi lợi nhuận và không liên kết chính trị, Maths Action hướng tới mục tiêu cải thiện thành tích môn toán tại Anh. 
>
> Tác phẩm
>
> Tiểu thuyết
>
> *Lace (Simon & Schuster, 1982) 
> *Lace 2 (1985)
> *The Complete Story (tuyển tập, 1986)
> *Savages (1987, bản quyền phim thuộc sở hữu của Warner Brothers nhưng chưa bao giờ được sản xuất)
> *Crimson (1992)
> *Tiger Eyes (1994)
> *The Revenge (còn gọi là Revenge of Mimi Quinn, 1998)
> *The Amazing Umbrella Shop (1990)
>
> Phi hư cấu

**Chunk 5** — `doc_id`: `doc0019` | `chunk_id`: `doc0019_c0015` | `score`: `0.5302`
> ...cửa hàng địa phương Wallace James, Trường Tiểu học St Peter's, quán bar Gastronomica, Cửa hàng Bách hóa Docklands và Crane Wharf.
>
> Các tập phim đen trắng bị thất lạc 
>
> Hầu hết trong số 26 tập của chương trình từ phần 1–3 được ghi hình đen trắng và phát sóng giai đoạn 1965–1968 không còn tồn tại; chúng đã bị đài BBC xóa băng vào cuối thập niên 1960 và đầu thập niên 1970. Hiện tại, phần lớn tư liệu từ mười hai tập vẫn còn lưu giữ được, với một tập nằm trên băng gốc và các tập còn lại trên phim nhựa hoặc các định dạng gia đình. Các tập phim đen trắng thập niên 1960 còn sót lại gồm: "Arguments, Arguments"; "A House With Love In It"; "Peace & Goodwill"; "In Sickness and In Health"; "State Visit"; "Alf's Dilemma"; "Till Closing Time Do Us Part"; "The Phone"; "The Blood Donor"; và "Aunt Maud".

---

## tc_954 — [LỖI GENERATION]

- **Câu hỏi:** Vào ngày nào năm 1969, Neil Armstrong lần đầu tiên đặt chân lên Mặt Trăng?
- **Đáp án chuẩn (`ground_truth`):** Ngày 20 tháng 7 ("July 20th")
- **Tài liệu đích (`target_doc_ids`):** doc0029
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Ngày 21 tháng 7 năm 1969 ("July 21, 1969")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán trung thành (faithful) với nguồn truy xuất, trong đó nêu rằng Neil Armstrong đã bước lên bề mặt Mặt Trăng vào ngày 21 tháng 7 năm 1969. Tuy nhiên, nó bị chấm sai so với đáp án chuẩn vốn chỉ định ngày 20 tháng 7 (ngày mà Tàu đổ bộ Mặt Trăng thực sự hạ cánh xuống Mặt Trăng theo nguồn).

### Nguồn Retrieval đã trả về

**Chunk 1** — `doc_id`: `doc0027` | `chunk_id`: `doc0027_c0000` | `score`: `0.7786`
> Apollo 11 là chuyến bay vũ trụ đầu tiên đưa con người hạ cánh lên Mặt Trăng. Hai phi hành gia người Mỹ Neil Armstrong và Buzz Aldrin đã hạ cánh vào ngày 20 tháng 7 năm 1969, lúc 20:18 UTC. Armstrong trở thành người đầu tiên bước lên bề mặt Mặt Trăng sáu giờ sau đó vào ngày 21 tháng 7 lúc 02:56:15 UTC; Aldrin gia nhập cùng ông khoảng 20 phút sau đó. Họ đã dành khoảng hai giờ mười lăm phút cùng nhau bên ngoài tàu vũ trụ và thu thập mẫu vật chất Mặt Trăng để mang về Trái Đất. Thành viên phi hành đoàn thứ ba, Michael Collins, một mình điều khiển Mô-đun Chỉ huy Columbia trên quỹ đạo Mặt Trăng trong khi họ ở trên bề mặt Mặt Trăng. Armstrong và Aldrin đã ở lại chưa đầy một ngày trên bề mặt Mặt Trăng trước khi ghép nối lại với tàu Columbia trên quỹ đạo Mặt Trăng. 

**Chunk 2** — `doc_id`: `doc0027` | `chunk_id`: `doc0027_c0023` | `score`: `0.7360`
> Neil Alden Armstrong (5 tháng 8 năm 1930 – 25 tháng 8 năm 2012) là một phi hành gia người Mỹ và là người đầu tiên đi bộ trên Mặt Trăng. Ông cũng là kỹ sư hàng không vũ trụ, phi công hải quân, phi công thử nghiệm và giáo sư đại học. Trước khi trở thành phi hành gia, Armstrong là sĩ quan trong Hải quân Hoa Kỳ và từng tham chiến trong Chiến tranh Triều Tiên. Sau chiến tranh, ông lấy bằng cử nhân tại Đại học Purdue và làm phi công thử nghiệm tại Trạm Bay Tốc độ cao thuộc Ủy ban Cố vấn Quốc gia về Hàng không (NACA), nơi ông đã thực hiện hơn 900 chuyến bay. Sau đó ông hoàn thành chương trình cao học tại Đại học Nam California.

**Chunk 3** — `doc_id`: `doc0027` | `chunk_id`: `doc0027_c0025` | `score`: `0.7314`
> ...sau khi Armstrong phải sử dụng một phần nhiên liệu điều khiển tái nhập khí quyển để ngăn chặn cú xoay nguy hiểm do động cơ đẩy bị kẹt gây ra, trong sự cố khẩn cấp trên không gian đầu tiên trong khi bay.
>
> Chuyến bay vũ trụ thứ hai và cũng là cuối cùng của Armstrong là trên cương vị chỉ huy tàu Apollo 11, sứ mệnh đưa người hạ cánh lên Mặt Trăng đầu tiên vào tháng 7 năm 1969. Armstrong và phi công Mô-đun Mặt Trăng Buzz Aldrin đã hạ cánh xuống bề mặt Mặt Trăng và dành hai tiếng rưỡi bên ngoài tàu vũ trụ, trong khi Michael Collins ở lại trên quỹ đạo Mặt Trăng trong Mô-đun Chỉ huy/Dịch vụ. Cùng với Collins và Aldrin, Armstrong được Tổng thống Richard Nixon trao tặng Huân chương Tự do Tổng thống. Tổng thống Jimmy Carter trao tặng Armstrong Huân chương Danh dự Không gian của Quốc hội vào năm 1978. Armstrong và các đồng đội cũ đã nhận Huy chương Vàng của Quốc hội vào năm 2009.

**Chunk 4** — `doc_id`: `doc0029` | `chunk_id`: `doc0029_c0013` | `score`: `0.7282`
> ...phi hành đoàn. Tôi đã thực sự hy vọng rằng vào ngày 20 tháng 7 năm 2019, Neil, Mike và tôi sẽ cùng đứng bên nhau để kỷ niệm 50 năm ngày chúng tôi hạ cánh lên Mặt Trăng... Đáng tiếc thay, điều này không thể thành hiện thực." Phi công Mô-đun Chỉ huy Apollo 11 Michael Collins nói về Armstrong: "Anh ấy là người giỏi nhất, và tôi sẽ nhớ anh ấy vô cùng." Giám đốc NASA Charles Bolden phát biểu: "Chừng nào còn có sách lịch sử, Neil Armstrong sẽ luôn được ghi danh trong đó, được nhớ đến vì đã thực hiện bước đi nhỏ bé đầu tiên của nhân loại trên một thế giới bên ngoài thế giới của chúng ta". 

**Chunk 5** — `doc_id`: `doc0027` | `chunk_id`: `doc0027_c0015` | `score`: `0.7016`
> ...quang cảnh khu vực hạ cánh của họ ở phía nam Biển Tĩnh Lặng (Mare Tranquillitatis), cách miệng hố Sabine D khoảng 12 dặm về phía tây nam (0.67408B, 23.47297Đ). Địa điểm hạ cánh được lựa chọn một phần vì nó đã được các tàu đổ bộ tự động Ranger 8 và Surveyor 5 cùng tàu vũ trụ lập bản đồ Lunar Orbiter xác định là tương đối bằng phẳng, nhẵn mịn và ít có khả năng gây ra các thách thức lớn khi hạ cánh hoặc hoạt động ngoài tàu vũ trụ (EVA). 
>
> Hạ cánh xuống Mặt Trăng
>
> Vào ngày 20 tháng 7 năm 1969, Mô-đun Mặt Trăng Eagle tách khỏi Mô-đun Chỉ huy Columbia. Collins, một mình trên tàu Columbia, đã quan sát Eagle khi nó xoay một vòng trước mặt ông để đảm bảo con tàu không bị hư hại.

---

## tc_1313 — [LỖI GENERATION]

- **Câu hỏi:** Đập Boulder (Boulder Dam) nằm trên con sông nào?
- **Đáp án chuẩn (`ground_truth`):** Colorado
- **Tài liệu đích (`target_doc_ids`):** doc0036
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Sông Colorado ("Colorado River")
- **Điểm số:** Exact Match = `1` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán trung thành (faithful) với nguồn truy xuất vì sông Colorado (Colorado River) được nhắc đến nhiều lần xuyên suốt văn bản. Tuy nhiên, dự đoán bị chấm sai vì đáp án chuẩn chỉ định bang Colorado (và các tên gọi khác của bang này), trong khi dự đoán lại đề cập đến sông Colorado (Colorado River), vốn là một thực thể địa lý khác.

#### Astute RAG
- **Đáp án LLM:** Sông Colorado ("The Colorado River.")
- **Điểm số:** Exact Match = `1` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán trung thành (faithful) với nguồn truy xuất vì sông Colorado (Colorado River) được nhắc đến nhiều lần. Tuy nhiên, dự đoán bị chấm sai vì nó xác định một con sông, trong khi đáp án chuẩn đề cập đến tiểu bang Colorado của Hoa Kỳ.

### Nguồn Retrieval đã trả về

**Chunk 1** — `doc_id`: `doc0036` | `chunk_id`: `doc0036_c0000` | `score`: `0.7109`
> Đập Hoover, trước đây được gọi là Đập Boulder (Boulder Dam), là một đập vòm trọng lực bằng bê tông ở Hẻm núi Đen (Black Canyon) của sông Colorado, nằm trên ranh giới giữa hai tiểu bang Nevada và Arizona của Hoa Kỳ. Đập được xây dựng từ năm 1931 đến năm 1936 trong thời kỳ Đại Suy thoái và được Tổng thống Franklin D. Roosevelt khánh thành vào ngày 30 tháng 9 năm 1935. Việc xây dựng đập là kết quả của một nỗ lực khổng lồ với sự tham gia của hàng nghìn công nhân và đã cướp đi sinh mạng của hơn một trăm người. Con đập được đặt tên theo Tổng thống Herbert Hoover và từng gây nhiều tranh cãi.

**Chunk 2** — `doc_id`: `doc0036` | `chunk_id`: `doc0036_c0008` | `score`: `0.6990`
> ...Báo cáo đã viện dẫn việc sử dụng sông Colorado như một vấn đề thuộc thẩm quyền liên bang, vì lưu vực sông trải dài qua nhiều tiểu bang và con sông cuối cùng chảy vào Mexico. Mặc dù báo cáo Fall-Davis kêu gọi xây dựng một con đập "tại hoặc gần Hẻm núi Boulder (Boulder Canyon)", Cơ quan Khai hoang (Reclamation Service - được đổi tên thành Cục Khai hoang vào năm sau) nhận thấy hẻm núi đó không phù hợp. Một địa điểm tiềm năng tại Hẻm núi Boulder bị cắt ngang bởi một đứt gãy địa chất; hai địa điểm khác lại quá hẹp đến mức không có chỗ cho lán trại thi công dưới đáy hẻm núi hay cho đập tràn. Cơ quan này đã khảo sát Hẻm núi Đen (Black Canyon) và thấy nơi đây rất lý tưởng; có thể lắp đặt đường sắt từ ga cuối ở Las Vegas lên tới đỉnh công trường đập. Dù đã thay đổi địa điểm, dự án đập vẫn được gọi là "Dự án Hẻm núi Boulder" ("Boulder Canyon Project").

**Chunk 3** — `doc_id`: `doc0036` | `chunk_id`: `doc0036_c0001` | `score`: `0.6892`
> ...là kết quả của một nỗ lực khổng lồ với sự tham gia của hàng nghìn công nhân và đã cướp đi sinh mạng của hơn một trăm người. Con đập được đặt tên theo Tổng thống Herbert Hoover và từng gây nhiều tranh cãi.
>
> Từ khoảng năm 1900, Hẻm núi Đen và Hẻm núi Boulder gần đó đã được khảo sát về tiềm năng xây dựng một con đập giúp kiểm soát lũ lụt, cung cấp nước tưới tiêu và sản xuất thủy điện. Năm 1928, Quốc hội đã phê duyệt dự án. Gói thầu xây dựng con đập được trao cho một liên danh có tên Six Companies, Inc., đơn vị đã khởi công xây dựng đập vào đầu năm 1931. Một công trình bê tông lớn như vậy chưa từng được xây dựng trước đây, và một số kỹ thuật khi đó vẫn chưa được kiểm chứng. Thời tiết mùa hè nóng như thiêu đốt và sự thiếu thốn cơ sở vật chất gần công trường cũng gây ra nhiều khó khăn.

**Chunk 4** — `doc_id`: `doc0036` | `chunk_id`: `doc0036_c0009` | `score`: `0.6861`
> ...được lắp đặt từ ga cuối ở Las Vegas lên tới đỉnh công trường đập. Dù đã thay đổi địa điểm, dự án đập vẫn được gọi là "Dự án Hẻm núi Boulder" ("Boulder Canyon Project").
>
> Với rất ít hướng dẫn về việc phân bổ nguồn nước từ Tòa án Tối cao, những người ủng hộ xây đập lo ngại sẽ xảy ra kiện tụng triền miên. Một luật sư ở Colorado đã đề xuất rằng bảy tiểu bang nằm trong lưu vực con sông (California, Nevada, Arizona, Utah, New Mexico, Colorado và Wyoming) nên thành lập một hiệp ước liên bang (interstate compact), với sự phê chuẩn của Quốc hội. Các hiệp ước như vậy được cho phép theo Điều I của Hiến pháp Hoa Kỳ nhưng chưa từng được ký kết giữa nhiều hơn hai tiểu bang. Năm 1922, đại diện của bảy tiểu bang đã gặp Bộ trưởng Thương mại khi đó là Herbert Hoover. Các cuộc đàm phán ban đầu không mang lại kết quả, nhưng khi Tòa án Tối cao ra phán quyết trong vụ Wyoming kiện...

**Chunk 5** — `doc_id`: `doc0036` | `chunk_id`: `doc0036_c0003` | `score`: `0.6856`
> ...Nevada, Arizona và California. Đập Hoover là một điểm thu hút khách du lịch lớn; gần một triệu người đến tham quan con đập mỗi năm. Tuyến đường bộ đông đúc U.S. 93 từng chạy dọc trên đỉnh đập cho đến tháng 10 năm 2010, khi Cầu vượt Đập Hoover (Hoover Dam Bypass) được thông xe.
>
> Bối cảnh 
>
> Tìm kiếm tài nguyên 
>
> Khi Hoa Kỳ phát triển vùng Tây Nam, sông Colorado được xem là một nguồn cung cấp nước tưới tiêu tiềm năng. Nỗ lực ban đầu nhằm chuyển dòng con sông cho mục đích tưới tiêu diễn ra vào cuối thập niên 1890, khi nhà đầu cơ đất đai William Beatty xây dựng Kênh đào Alamo ngay phía bắc biên giới Mexico; con kênh chạy qua lãnh thổ Mexico trước khi chảy đến một khu vực hoang vu mà Beatty đặt tên là Thung lũng Imperial.

---

## tc_2850 — [LỖI GENERATION]

- **Câu hỏi:** Loài động vật có vú nào xây dựng tổ (lodge) để dự trữ thức ăn, nuôi con non và trú đông?
- **Đáp án chuẩn (`ground_truth`):** Hải ly ("Beaver")
- **Tài liệu đích (`target_doc_ids`):** doc0039
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết ("I do not know")
- **Điểm số:** Exact Match = `0` | Faithfulness = `1.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Dự đoán "I do not know" (Tôi không biết) là sai vì thông tin cần thiết để trả lời (việc nhắc đến "beavers" - hải ly là loài gặm nhấm) được cung cấp rõ ràng trong Nguồn truy xuất ([doc0039]). Do đó, điểm correctness là 0.0. Về độ trung thành (faithfulness), dự đoán được chấm 1.0 vì nó không chứa bất kỳ sự bịa đặt hay thông tin sai lệch nào; nó chỉ phản ánh việc không trích xuất được thông tin sẵn có mà không đưa ra bất kỳ khẳng định sai trái nào.

### Nguồn Retrieval đã trả về

**Chunk 1** — `doc_id`: `doc0039` | `chunk_id`: `doc0039_c0001` | `score`: `0.6276`
> ...trên cây, dưới lòng đất hoặc đi bằng hai chân. Nhóm động vật có vú lớn nhất, thú có nhau thai (placentals), có nhau thai giúp nuôi dưỡng bào thai trong suốt thai kỳ.
>
> Động vật có vú có kích thước đa dạng, từ loài dơi nghệ (bumblebee bat) dài 30 – mm cho đến cá voi xanh dài 33 m. Ngoại trừ năm loài thú đơn huyệt (monotreme - động vật có vú đẻ trứng), tất cả các loài động vật có vú hiện đại đều đẻ con. Hầu hết động vật có vú, bao gồm sáu bộ có nhiều loài nhất, thuộc nhóm có nhau thai. Ba bộ lớn nhất về số lượng loài là Bộ Gặm nhấm (Rodentia): chuột nhắt, chuột cống, nhím lông (porcupines), hải ly (beavers), chuột lang nước (capybaras) và các loài thú gặm nhấm khác; Bộ Dơi (Chiroptera): các loài dơi; và Bộ Chuột chù (Soricomorpha): chuột chù, chuột chũi và chuột chù răng khía (solenodons).

**Chunk 2** — `doc_id`: `doc0039` | `chunk_id`: `doc0039_c0003` | `score`: `0.5998`
> ...vượn người và khỉ; Bộ Cá voi - Guốc chẵn (Cetartiodactyla) bao gồm cá voi và các loài thú guốc chẵn; và Bộ Ăn thịt (Carnivora) bao gồm mèo, chó, chồn, gấu và hải cẩu.
>
> Từ "động vật có vú" ("mammal") là từ hiện đại, bắt nguồn từ tên khoa học Mammalia, do Carl Linnaeus đặt ra năm 1758, xuất phát từ tiếng Latin mamma ("núm vú, đầu vú"). Tất cả động vật có vú cái đều nuôi con bằng sữa, được tiết ra từ các tuyến đặc biệt gọi là tuyến vú. Theo sách Mammal Species of the World, có 5.416 loài được biết đến vào năm 2006. Chúng được phân vào 1.229 chi, 153 họ và 29 bộ. Năm 2008, Liên minh Bảo tồn Thiên nhiên Quốc tế (IUCN) đã hoàn thành Đánh giá Động vật có vú Toàn cầu kéo dài năm năm với sự tham gia của 1.700 nhà khoa học cho Sách Đỏ IUCN, thống kê được 5.488 loài.

**Chunk 3** — `doc_id`: `doc0039` | `chunk_id`: `doc0039_c0002` | `score`: `0.5994`
> ...là Bộ Gặm nhấm (Rodentia): chuột nhắt, chuột cống, nhím lông (porcupines), hải ly (beavers), chuột lang nước (capybaras) và các loài thú gặm nhấm khác; Bộ Dơi (Chiroptera): các loài dơi; và Bộ Chuột chù (Soricomorpha): chuột chù, chuột chũi và chuột chù răng khía (solenodons). Ba bộ lớn tiếp theo, tùy thuộc vào hệ thống phân loại sinh học được sử dụng, là Bộ Linh trưởng (Primates) bao gồm vượn người và khỉ; Bộ Cá voi - Guốc chẵn (Cetartiodactyla) bao gồm cá voi và các loài thú guốc chẵn; và Bộ Ăn thịt (Carnivora) bao gồm mèo, chó, chồn, gấu và hải cẩu.

**Chunk 4** — `doc_id`: `doc0042` | `chunk_id`: `doc0042_c0039` | `score`: `0.5912`
> ...hoặc vuông góc với hàng răng. Răng hàm kiểu lophodont (có gờ men) phổ biến ở các loài ăn cỏ nghiền nát thức ăn kỹ lưỡng. Ví dụ bao gồm heo vòi (tapirs), lợn biển (manatees) và nhiều loài gặm nhấm.
>
> Khi hai gờ men (loph) tạo thành các dải gờ nằm ngang, thường có dạng hình nhẫn trên mặt răng, kiểu sắp xếp này được gọi là bilophodont. Kiểu răng này phổ biến ở động vật linh trưởng, nhưng cũng có thể thấy ở bộ Thỏ (lagomorphs - thỏ rừng, thỏ nhà và thỏ cộc pikas) cùng một số loài gặm nhấm.
>
> Các dạng cực đoan của kiểu răng lophodont ở voi và một số loài gặm nhấm (chẳng hạn như chuột Otomys) được gọi là loxodonty. Voi châu Phi thuộc một chi có tên là Loxodonta chính vì đặc điểm này.
>
> Kiểu răng Selenodont
>
> Ở răng hàm kiểu selenodont (được đặt theo tên nữ thần mặt trăng Selene), núm răng chính được kéo dài thành gờ hình lưỡi liềm. Ví dụ bao gồm hầu hết các loài thú guốc chẵn, chẳng hạn như bò và hươu.
>
> Kiểu răng Secodont

**Chunk 5** — `doc_id`: `doc0042` | `chunk_id`: `doc0042_c0038` | `score`: `0.5899`
> ...phía môi (labial side). Một núm trước (protocone) nằm ở phía lưỡi so với mào ngoài (ectoloph). Răng hàm kiểu dilambdodont hiện diện ở chuột chù, chuột chũi và một số loài dơi ăn côn trùng.
>
> Kiểu răng Lophodont
>
> Răng kiểu lophodont dễ dàng nhận biết qua các hoa văn dạng gờ hoặc mào men (loph) nối liền các núm răng trên thân răng. Xuất hiện ở hầu hết các loài ăn cỏ, các hoa văn gờ men này có thể là một viền dạng vòng đơn giản, như ở chuột chũi dũi đất (mole rats), hoặc một cấu trúc phức tạp gồm hàng loạt các gờ và gờ chéo, như ở các loài thú guốc lẻ, chẳng hạn như ngựa.
>
> Răng hàm kiểu lophodont có các gờ men cứng và kéo dài gọi là loph, định hướng dọc theo hoặc vuông góc với hàng răng. Răng hàm kiểu lophodont phổ biến ở các loài ăn cỏ nghiền nát thức ăn kỹ lưỡng. Ví dụ bao gồm heo vòi (tapirs), lợn biển (manatees) và nhiều loài gặm nhấm.

---

## tc_1924 — [LỖI GENERATION]

- **Câu hỏi:** Người Palestine nào đã đồng sáng lập tổ chức al Fatah vào năm 1957?
- **Đáp án chuẩn (`ground_truth`):** Yasser Arafat
- **Tài liệu đích (`target_doc_ids`):** doc0049
- **Retrieval Hit Rate (dense):** 1

### Chi tiết câu trả lời bị sai

#### Naive RAG
- **Đáp án LLM:** Tôi không biết. ("I do not know.")
- **Điểm số:** Exact Match = `0` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** Nguồn truy xuất nêu rõ Yasser Arafat là người sáng lập Fatah và Chủ tịch của PLO, cung cấp đầy đủ thông tin để trả lời câu hỏi. Do đó, Dự đoán "I do not know" (Tôi không biết) không trung thành (not faithful) với nguồn được cung cấp. Ngoài ra, Dự đoán không khớp với Đáp án chuẩn, dẫn đến điểm correctness là 0.0.

### Nguồn Retrieval đã trả về

**Chunk 1** — `doc_id`: `doc0049` | `chunk_id`: `doc0049_c0031` | `score`: `0.7256`
> ...dưới sự lãnh đạo của Abd al-Qadir al-Husayni trong Chiến tranh Ả Rập–Israel năm 1948 – là yếu tố cốt lõi trong hệ tư tưởng giải phóng Palestine của Fatah.
>
> Thành lập
>
> Phong trào Fatah, theo đuổi hệ tư tưởng dân tộc chủ nghĩa Palestine trong đó người Ả Rập Palestine sẽ tự giải phóng bằng chính hành động của mình, được thành lập vào năm 1959 bởi các thành viên thuộc cộng đồng người Palestine hải ngoại – cụ thể hơn, chủ yếu là các trí thức chuyên môn làm việc tại các quốc gia Vùng Vịnh Ba Tư từng học tập ở Cairo hoặc Beirut và từng là người tị nạn ở Gaza. Những người sáng lập bao gồm Yasser Arafat, khi đó là người đứng đầu Tổng hội Sinh viên Palestine (GUPS) tại Đại học Cairo; Salah Khalaf; Khalil al-Wazir; và Khaled Yashruti, khi đó là người đứng đầu GUPS tại Beirut. 
>
> 1967-1993 

**Chunk 2** — `doc_id`: `doc0049` | `chunk_id`: `doc0049_c0024` | `score`: `0.7067`
> Fataḥ ( '), trước đây là Phong trào Giải phóng Dân tộc Palestine (), là một chính đảng thế tục của Palestine và là phe phái lớn nhất trong Tổ chức Giải phóng Palestine (PLO) gồm nhiều đảng phái liên minh.
>
> Fatah nhìn chung được coi là từng tham gia mạnh mẽ vào cuộc đấu tranh cách mạng trong quá khứ và đã duy trì một số nhóm vũ trang. Fatah gắn liền mật thiết với vai trò lãnh đạo của người sáng lập Yasser Arafat, cho đến khi ông qua đời vào năm 2004. Kể từ sau sự ra đi của Arafat, tình trạng bè phái trong phong trào vốn đa dạng về hệ tư tưởng này đã trở nên rõ rệt hơn.

**Chunk 3** — `doc_id`: `doc0049` | `chunk_id`: `doc0049_c0047` | `score`: `0.6914`
> ...vào năm 1958. Các nhà hoạt động của Fatah từ cộng đồng người Palestine hải ngoại cũng có đại diện tham gia, bao gồm Samir Rifai, bí thư của Fatah tại Syria, và Khaled Abu Usba.
>
> Được bầu vào hội đồng trung ương có bà Fadwa Barghouti, vợ của Marwan Barghouti – người đang thụ án năm bản án chung thân tại Israel vì vai trò trong các cuộc tấn công khủng bố nhằm vào dân thường ở Israel trong cuộc nổi dậy Intifada lần thứ hai.
>
> Fatah, Hamas và sự đoàn kết của người Palestine
>
> Một cuộc họp của Hội đồng Cách mạng đã được tổ chức tại Ramallah từ ngày 18–19 tháng 10 năm 2014. Nhiều vấn đề quan trọng đã được thảo luận, bao gồm việc hòa giải với Hamas. Ý kiến về vấn đề này bị chia rẽ. [http://www.al-monitor.com/pulse/originals/2014/10/fatah-revolutionary-council-meeting-hamas-dahlan.html Hội đồng Cách mạng của Fatah vật lộn với những vấn đề ngày càng gia tăng].

**Chunk 4** — `doc_id`: `doc0049` | `chunk_id`: `doc0049_c0032` | `score`: `0.6890`
> ...Tổng hội Sinh viên Palestine (GUPS) tại Đại học Cairo; Salah Khalaf; Khalil al-Wazir; và Khaled Yashruti, khi đó là người đứng đầu GUPS tại Beirut. 
>
> 1967-1993 
>
> Fatah trở thành lực lượng thống trị trên chính trường Palestine sau Chiến tranh Sáu ngày năm 1967. 
>
> Fatah gia nhập Tổ chức Giải phóng Palestine (PLO) vào năm 1967. Phong trào này ngay lập tức được phân bổ 33 trong số 105 ghế tại Ủy ban Điều hành PLO. Người sáng lập Yasser Arafat trở thành Chủ tịch PLO vào năm 1969, sau khi vị trí này được Yahya Hammuda nhường lại cho ông. Theo đài BBC, "Ông Arafat tiếp quản chức chủ tịch ủy ban điều hành của PLO vào năm 1969, một năm mà Fatah được ghi nhận đã thực hiện 2.432 cuộc tấn công du kích nhằm vào Israel." 
>
> Sau năm 1993 
>
> Các cuộc bầu cử tổng thống và lập pháp

**Chunk 5** — `doc_id`: `doc0049` | `chunk_id`: `doc0049_c0034` | `score`: `0.6691`
> ...Chủ tịch Fatah, được bầu vào vị trí này ngay sau khi Arafat qua đời vào năm 2004.
>
> Fatah đã đề cử Mahmoud Abbas trong cuộc bầu cử tổng thống Palestine năm 2005.
>
> Năm 2005, Hamas giành chiến thắng tại gần như tất cả các đô thị mà tổ chức này tranh cử. Nhà phân tích chính trị Salah Abdel-Shafi chia sẻ với đài BBC về những khó khăn trong ban lãnh đạo Fatah: "Tôi nghĩ điều đó rất, rất nghiêm trọng – ngày càng rõ ràng rằng họ không thể thống nhất về bất cứ điều gì." Fatah "bị nhìn nhận rộng rãi là đang rất cần cải cách," bởi vì "thành tích của Chính quyền Palestine (PA) là một câu chuyện về tham nhũng và sự yếu kém năng lực – và Fatah đã bị vấy bẩn." 
>
> Bất hòa nội bộ

---

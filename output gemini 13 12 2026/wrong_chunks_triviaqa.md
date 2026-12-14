# Chunks truy xuất của các câu sai — TriviaQA (Bản tiếng gốc)

- **Nguồn dữ liệu:** `output gemini 13 12 2026/fullresult.json`
- **Model sinh câu trả lời:** `gemini-3.1-flash-lite` | **Judge:** `gemini-3.8-flash`
- **Retriever sử dụng cho RAG:** `hybrid` (`top_k = 5`)
- **Tiêu chí lọc câu sai:** `ASTUTE RAG` có `EM == 0` (khớp `astute_error_logs.xlsx`)
- **Tổng số câu hỏi trong bộ TriviaQA:** **100**
- **Số câu ASTUTE RAG sai (`EM == 0`):** **13** (tổng số chunk trả về: **65**)

## Mục lục nhanh các câu sai

| # | Question ID | EM (ASTUTE) | Correctness | Hit | Gold Chunk | Phân loại nhanh |
|---:|---|---:|---:|:---:|:---:|---|
| 1 | `bt_2497` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 2 | `qw_12159` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 3 | `tc_149` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 4 | `qw_14240` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 5 | `tc_585` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 6 | `bt_1706` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 7 | `tc_79` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 8 | `qw_14417` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |
| 9 | `bt_2502` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 10 | `tc_453` | `0.00` | `0.00` | ✅ | ✅ | CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN |
| 11 | `qw_12124` | `0.00` | `0.00` | ✅ | ❌ | HIT DOC NHƯNG CHUNK KHÔNG CHỨA ĐÁP ÁN |
| 12 | `bt_2386` | `0.00` | `0.00` | ❌ | ❌ | LỖI RETRIEVAL — MISS |
| 13 | `tc_518` | `0.00` | `1.00` | ✅ | ✅ | LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8) |

---

## 1. `bt_2497` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi:** Burnside was a spin off from which Australia series
- **Đáp án chuẩn (`ground_truth`):** The Bill *(aliases: Sun Hill police station, Sun Hill Station, Chief Inspector Paul Stritch, The Bill: Previous Episode, Sunhill Siege (2007), The Chief Superintendent's Party, +17 khác)*
- **Tài liệu đích (`target_doc_ids`):** `doc0030, doc0031`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `0.50`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** The Australian television series Burnside was a spin-off from the Australian police drama Cop Shop.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** The prediction claims that Burnside was a spin-off from the Australian drama Cop Shop, which is completely unsupported by the retrieval source (which notes Burnside was a spin-off from the British series The Bill) and incorrect compared to the Ground Truth.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Prisoner
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): The Bill

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0031` | `score`: `0.0164` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Burnside is a British television police procedural drama, broadcast on ITV in 2000. The series, a spin-off from ITV's long-running police drama The Bill, focused on DCI Frank Burnside, formerly a detective at Sun Hill and now working for the National Crime Squad. Burnside ran for one series of six episodes, structured as three two-part stories.

Background

The lead character of the series was Detective Chief Inspector Frank Burnside, who had appeared in The Bill almost from its inception. Burnside disappeared in mysterious circumstances in 1993 and returned briefly five years later, when it was revealed that he had been working undercover. The main secondary characters were Detective Sergeant Dave Summers and Detective Constable Sam Phillips.
~~~

**Chunk 2** — `doc_id`: `doc0031` | `score`: `0.0161` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
revealed that he had been working undercover. The main secondary characters were Detective Sergeant Dave Summers and Detective Constable Sam Phillips. Burnside's NCS team also included the minor characters of DC Pete Moss, played by John White, and DC Chris Gibson, played by Paul Gilmore. In addition, several recurring characters appeared throughout the series: Paul Nicholas played Ronnie "The Razor" Buchan, a former London gangster and Burnside's nemesis. Tony Selby played Jim Summers, the father of Dave Summers and Burnside's former boss. Shane Richie played Burnside's regular informant, Tony Shotton.

Cast

Episodes

Merchandise 

DVDs 

Books
~~~

**Chunk 3** — `doc_id`: `doc0015` | `score`: `0.0156` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
ver and Trudie Goodwin as Woman Police Constable June Ackland of London's Metropolitan Police, both attached to the fictional Sun Hill police station.

Although originally only intended as a one-off, Woodentop impressed ITV to the extent that a full series was commissioned, first broadcast on 16 October 1984 with one post-watershed episode per week, featuring an hour-long, separate storyline for each episode of the first three series. The first episode of the full series was "Funny Ol' Business – Cops & Robbers". With serialisation, the name of the show changed from "Woodentop" to "The Bill". In its first four years the series was broadcast between July onwards each year, with a 12-week summer break from May until the next July.
~~~

**Chunk 4** — `doc_id`: `doc0015` | `score`: `0.0148` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
The Bill was originally conceived by Geoff McQueen in 1983, then a relatively new television writer, as a one-off drama. McQueen had originally titled the production "Old Bill". It was picked up by Michael Chapman for ITV franchise holder Thames Television, who retitled it "Woodentop" as part of Thames' "Storyboard" series of one-off dramas and was broadcast on ITV under the title Woodentop on 16 August 1983. Woodentop starred Mark Wingett as Police Constable Jim Carver and Trudie Goodwin as Woman Police Constable June Ackland of London's Metropolitan Police, both attached to the fictional Sun Hill police station.
~~~

**Chunk 5** — `doc_id`: `doc0223` | `score`: `0.0148` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
hired hand and taxi/lorry driver. During the filming of series 4 Niamh Cusack, who played Nick's wife, became pregnant with her first and only child. In attempts to keep her to continue with the series the show's producers offered to write a new child character into the Rowan's storyline. Before filming for series 5 began Cusack decided that the prospect of motherhood meant it was time for her to leave the cast of Heartbeat and hence her character was "killed off" in 1995. After Kate's death from leukaemia (in series 5), Nick Rowan gained a new love interest, teacher Jo Weston Juliette Gruber. The two married and emigrated to Canada, and the central role of local Aidensfield bobby subsequently changed hands several times—as did the role of Aidensfield doctor. These and numerous other ch
~~~

---

## 2. `qw_12159` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi:** The UK TV series, All Ceatures Great and Small, concerned what area of activity?
- **Đáp án chuẩn (`ground_truth`):** Veterinary practice *(aliases: Veterinary physician, Vet's office, Veterinary practioners, Doctor of veterinary medicine, Veterinary opthamologist, Veterinarians, +10 khác)*
- **Tài liệu đích (`target_doc_ids`):** `doc0062`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** The UK TV series *All Creatures Great and Small* concerned the professional and personal life of a veterinary surgeon.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.90` | Correctness = `1.00`
- **Lý do Judge chấm:** The prediction accurately identifies veterinary medicine/practice, directly aligning with the ground truth. The retrieval source (doc0062) mentions that the series had roots as a series about a veterinary practice focusing on animals, supporting the core claim of the prediction.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `1.00` | Faithfulness = `N/A` | Correctness = `1.00`): Veterinary practice
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Veterinary practice
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Veterinary medicine

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0062` | `score`: `0.0157` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
The revived series gradually became more based around the development of the central characters – particularly after the introduction of Calum and Deirdre, with their romance and subsequent marriage – and it mainly focused on the activities inside Skeldale House, rather than being a series about a veterinary practice. For the final series, all of the new characters were dropped (including Calum and Deirdre), and the series returned to its 1970s roots, focusing once more on the animals. The final broadcast was another Christmas Special, in 1990.
~~~

**Chunk 2** — `doc_id`: `doc0128` | `score`: `0.0135` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
The following year, Australia hosted Tonga, and after winning the first Test, they lost 11–16 at Ballymore in their second. Australia also had a short tour of the United Kingdom in November 1973 where they lost 24–0 to Wales, and 20–3 to England. In 1974, Australia hosted the All Blacks for a three Test series—losing two, but drawing in Brisbane.

In 1975 Australia defeated England in a two Test series at home. Australia then played Japan for the first time; beating them by 30 points in the first of two matches, and then winning 50 to 25 in the second. They then travelled to the Northern hemisphere for matches against Scotland and Wales where they were not able to score a try in either of their losses.
~~~

**Chunk 3** — `doc_id`: `doc0119` | `score`: `0.0132` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
A crew is a body or a class of people who work at a common activity, generally in a structured or hierarchical organization. A location in which a crew works is called a crewyard or a workyard. The word has nautical resonances: the tasks involved in operating a ship, particularly a sailing ship, providing numerous specialities within a ship's crew, often organised with a chain of command. Traditional nautical usage strongly distinguishes officers from crew, though the two groups combined form the ship's company. Members of a crew are often referred to by the title Crewman.

Crew also refers to the sport of rowing, where teams row competitively in racing shells.
~~~

**Chunk 4** — `doc_id`: `doc0223` | `score`: `0.0128` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Once the characters had settled in, subsequent series focused more on criminal and medical storylines, with a greater role for the other policemen at the Ashfordly station, who had appeared in the first series but only as quite minor supporting characters. Various new characters were introduced along the way, such as Gina Ward (played by Tricia Penrose), who would eventually become landlady of the Aidensfield Arms village pub, Bernie Scripps (Peter Benson), undertaker and proprietor of the Aidensfield Garage, and David Stockwell (David Lonsdale), hired hand and taxi/lorry driver. During the filming of series 4 Niamh Cusack, who played Nick's wife, became pregnant with her first and only child.
~~~

**Chunk 5** — `doc_id`: `doc0012` | `score`: `0.0127` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
A weasel is a mammal of the genus Mustela of the family Mustelidae. The genus Mustela includes the least weasels, polecats, stoats, ferrets, and minks. Members of this genus are small, active predators, with long and slender bodies and short legs. The family Mustelidae (which also includes badgers, otters, and wolverines) is often referred to as the "weasel family". In the UK, the term "weasel" usually refers to the smallest species Mustela nivalis.

Weasels vary in length from 173 to, females being smaller than the males, and usually have red or brown upper coats and white bellies; some populations of some species moult to a wholly white coat in winter. They have long, slender bodies, which enable them to follow their prey into burrows. Their tails may be from 34 to long.
~~~

---

## 3. `tc_149` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi:** In which decade did stereo records first go on sale?
- **Đáp án chuẩn (`ground_truth`):** 1930s *(aliases: 1930-1939, Thirties, '30s, 1930's, Nineteen-thirties, %6030s, +5 khác)*
- **Tài liệu đích (`target_doc_ids`):** `doc0066`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.20` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Stereo records first went on sale in the 1950s.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** The prediction claims that stereo records first went on sale in the 1950s, which is not mentioned or supported anywhere in the provided retrieval sources. Additionally, the answer is incorrect according to the ground truth, which identifies the 1930s as the correct decade.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): 1950s
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): 1950s

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0035` | `score`: `0.0154` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
n each decade this restriction can be relaxed. In this list we have combined song and album success, but only compared entries across a single decade. The album scores have been given twice the weight of the songs (for the decades where albums were being sold). Here we list the world's top 5 artists of each decade, a more extensive list can be seen on the individual decade pages .
Decade
U2
This approach to calculate success has been selected because it is a relatively objective measure that can be used to compare and contrast acts from the 1930s and the 1990s . It ignores measures that can't be verified (like claimed sales and revenues), ones that vary systematically from one decade to the next (like tour sizes a
~~~

**Chunk 2** — `doc_id`: `doc0067` | `score`: `0.0152` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
History of Long Play Records-- Great Inventions
Early history
RCA logo with Nipper, the RCA/HMV dog.
A sound recording and reproduction device utilizing what were essentially disc records was described by Charles Cros of France in 1877 but never built. In 1878, Thomas Edison independently built the first working phonograph, a tinfoil cylinder machine. He intended it to be used as a voice recording medium, typically for office dictation. The phonograph cylinder dominated the recorded sound market beginning in the 1880s. Lateral-cut disc records were invented by Emile Berliner in 1888 and were used exclusively in toys until 1894, when Berliner began marketing disc records under the Berliner Gramophone label.
~~~

**Chunk 3** — `doc_id`: `doc0035` | `score`: `0.0149` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Who were the most successful artists of each decade?
Who were the most successful artists of each decade?
Search this site with Google
2000s
Any analysis that attempts to compare one year with another has to take into account the different levels of charts for different eras. When examining the greatest song act , greatest songs and greatest album raw scores were adjusted to allow entries from the 1920s to be compared with those from the 1990s . This wide range of source dates meant that we could not combine information from the song and album charts.
When looking at the artists with most chart success in each decade this restriction can be relaxed. In this list we have combined song and album success, but only compared entries across a single decade.
~~~

**Chunk 4** — `doc_id`: `doc0066` | `score`: `0.0146` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
o a typesetter and bookseller.
Scott de Martinville had been inspired by how photographs preserved images, which he believed could be done with sound. But his experiments did not have a good solution yet for playback. In fact, it took many more decades for scientists to figure out how to make those early recordings audible to the human ear. Edison was clearly the first mass marketer of both phonographs and cylinders that stored audio. Although this device did not catch on, it became an early prototype for recording equipment. Clearly, Edison's phonograph three decades later had similar features to the phonautograph. A big difference was that his recordings were made on wax instead of paper.
The next major milestone that opened the door for actual
~~~

**Chunk 5** — `doc_id`: `doc0067` | `score`: `0.0144` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
y Emile Berliner in 1888 and were used exclusively in toys until 1894, when Berliner began marketing disc records under the Berliner Gramophone label. The Edison "Blue Amberol" cylinder was introduced in 1912, with a longer playing time of around 4 minutes (at 160 rpm) and a more resilient playing surface than its wax predecessor, but the format was doomed due to the difficulty of reproducing recordings. By November 1918 the patents for the manufacture of lateral-cut disc records expired, opening the field for countless companies to produce them, causing disc records to overtake cylinders in popularity. They would dominate the market until the 1980s. Production of Amberol cylinders ceased in the late 1920s.
Materials
Edison cylinder phonograph ca. 1899
Earl
~~~

---

## 4. `qw_14240` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi:** Which author famously upset her publisher by beginning a book with ""I am quite tired of making goody goody books about nice people""?
- **Đáp án chuẩn (`ground_truth`):** Beatrix Potter *(aliases: Mrs william heelis, Helen Beatrix Potter, Beatrix pottrer, Beatix potter, Beatrix Potter Society, Beatrix Potter bibliography)*
- **Tài liệu đích (`target_doc_ids`):** `doc0086`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Louisa May Alcott
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** The prediction "Louisa May Alcott" is incorrect (the correct author is Beatrix Potter) and is not mentioned anywhere in the provided retrieval source.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Louisa May Alcott
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Louisa May Alcott

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0086` | `score`: `0.0163` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Guns, class war and a transvestite cat: what a new Beatrix Potter story reveals about the author
What to Read
Guns, class war and a transvestite cat: what a new Beatrix Potter story reveals about the author
'Kitty in Boots' is the tale of a female housecat who escapes to hunt in a Norfolk jacket Credit: Frederick Warne & Co. & the V&A Museum
Gaby Wood
26 January 2016 • 12:01am
A Beatrix Potter story written more than 100 years ago is to be published for the first time, introducing a brand new character: Kitty in Boots. 
The tale, of a gun-toting cat who leads a double life, was found near-complete in an exercise book – and shows Beatrix Potter at her darkest, says Gaby Wood
Doppelgängers and transvestites, guns and gangsters, secret lives: these are not the first things that come to mind
~~~

**Chunk 2** — `doc_id`: `doc0086` | `score`: `0.0153` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
ter at her darkest, says Gaby Wood
Doppelgängers and transvestites, guns and gangsters, secret lives: these are not the first things that come to mind when considering the work of Beatrix Potter. Yet the creator of Peter Rabbit and Hunca-Munca once wrote a story that featured all of them. The Tale of Kitty in Boots  was written just before the outbreak of the First World War but never published in Potter’s lifetime. Over 100 years later, Penguin Random House will finally release what they describe as Potter’s “24th Tale” – a book that may turn everything we think we know about her on its head.
Feminists and queer theorists will have every reason to welcome 'Kitty in Boots'
“I have not hammered
~~~

**Chunk 3** — `doc_id`: `doc0304` | `score`: `0.0148` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
is impatient to work. But on the other side, she's afraid of it." Garbo also worried about her age. "Time leaves traces on our small faces and bodies. It's not the same anymore, being able to pull it off." George Cukor, director of Two-Faced Woman, and often blamed for its failure, said "People often glibly say that the failure of Two-Faced Woman finished Garbo's career. That's a grotesque oversimplification. It certainly threw her, but I think that what really happened was that she just gave up. She didn’t want to go on."
~~~

**Chunk 4** — `doc_id`: `doc0124` | `score`: `0.0146` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
ay included the adaptation of some of Guthrie's Dust Bowl Ballads for the dance. Guthrie continued to write songs and began work on his autobiography. The end product, Bound for Glory, was completed with the patient editing assistance of Mazia and was first published by E.P. Dutton in 1943. It is vividly told in the artist's down-home dialect, with the flair and imagery of a true storyteller. Library Journal complained about the "too careful reproduction of illiterate speech." But Clifton Fadiman, reviewing the book in the New York Times, paid the author a fine tribute: "Someday people are going to wake up to the fact that Woody Guthrie and the ten thousand songs that leap and tumble off the str
~~~

**Chunk 5** — `doc_id`: `doc0164` | `score`: `0.0137` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
All Quiet on the Western Front () is a novel by Erich Maria Remarque, a German veteran of World War I. The book describes the German soldiers' extreme physical and mental stress during the war, and the detachment from civilian life felt by many of these soldiers upon returning home from the front.

The novel was first published in November and December 1928 in the German newspaper Vossische Zeitung and in book form in late January 1929. The book and its sequel, The Road Back (1930), were among the books banned and burned in Nazi Germany. All Quiet on the Western Front sold 2.5 million copies in 22 languages in its first 18 months in print.

In 1930, the book was adapted as an Academy-Award winning film of the same name, directed by Lewis Milestone.
~~~

---

## 5. `tc_585` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi:** Otis Barton was a pioneer in exploring where?
- **Đáp án chuẩn (`ground_truth`):** Underwater *(aliases: Under water, Undersea, Underwater life)*
- **Tài liệu đích (`target_doc_ids`):** `doc0087, doc0088, doc0090, doc0091`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `1.00` | Recall = `0.75`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Otis Barton was a pioneer in deep-sea exploration, conducting historic dives in the waters off the coast of Bermuda (1934) and off the coast of Santa Cruz Island, California (1949).
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.60` | Correctness = `1.00`
- **Lý do Judge chấm:** The prediction correctly identifies that Otis Barton was a pioneer in deep-sea/underwater exploration, matching the ground truth. However, regarding faithfulness, while the 1934 dive off Bermuda is supported by the text, the dive off Santa Cruz Island, California in 1949 is not mentioned anywhere in the provided retrieval source.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): the deep ocean
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): The ocean
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): The deep ocean

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0087` | `score`: `0.0163` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Otis Barton | American oceanic explorer and engineer | Britannica.com
American oceanic explorer and engineer
THIS IS A DIRECTORY PAGE. Britannica does not currently have an article on this topic.
William Beebe and Otis Barton with the bathysphere in Bermuda, 1934.
© Ralph White/Corbis
Learn about this topic in these articles:
 
in William Beebe
...New York Zoological Gardens from 1899 and director of the department of tropical research of the New York Zoological Society from 1919. He led numerous scientific expeditions abroad and in 1934 with Otis Barton descended in his bathysphere to a then record depth of 3,028 feet (923 metres) in Bermuda waters.
~~~

**Chunk 2** — `doc_id`: `doc0091` | `score`: `0.0160` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Bathysphere - The Official William Beebe Web Site
The Official William Beebe Web Site
80th Anniversary of World Record Bathysphere Descent
Beebe's Voice
World Record Dive
 
On Wednesday, August 15, 1934, William Beebe and Otis Barton made themselves world famous by descending in their "Bathysphere" 3,028 feet beneath the ocean surface. 2009 marked the 75th anniversary of William Beebe and Otis Barton's historic Bathysphere dive.
 
(Will is on the left; Otis on the right, Wikimedia Commons  http://en.wikipedia.org/wiki/File:WCS_Beebe_Barton_600.jpg  ).
 
Helmet Diving
 
William "Will" Beebe began exploring the undersea world with his homemade diving helmet April 9, 1925. He writes about those and other dives in The National Geographic Magazine ("A Wonderer Under Sea," Dec. 1932).
~~~

**Chunk 3** — `doc_id`: `doc0087` | `score`: `0.0159` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
ific expeditions abroad and in 1934 with Otis Barton descended in his bathysphere to a then record depth of 3,028 feet (923 metres) in Bermuda waters. A noted lecturer, he received numerous prizes and honours for scientific research and for...
in bathysphere
spherical steel vessel for use in undersea observation, provided with portholes and suspended by a cable from a boat. Built by the American zoologist William Beebe and the American engineer Otis Barton, the bathysphere made its first dives in 1930. On June 11, 1930, it reached a depth of 400 m, or about 1,300 feet, and in 1934, Beebe and Barton reached 900 m, or about 3,000 feet. Through these...
~~~

**Chunk 4** — `doc_id`: `doc0088` | `score`: `0.0156` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
pacity for movement.
The bathysphere itself was not perfect; the type of submersible that could carry its own oxygen supply had not yet been invented. But this device, invented by Otis Barton specifically for William Beebe, was an important intermediary step in the advancement of underwater exploration and would enable Beebe to make his most important expedition, the one that would make the 57-year-old naturalist famous throughout the world.
Beebe had been working for the New York Zoological Society, travelling and studying animal life in the Galapagos Islands. He loved the sea animals and knew that the many species on the islands were but a portion of what he could find under the waves. The technology
~~~

**Chunk 5** — `doc_id`: `doc0088` | `score`: `0.0154` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
The My Hero Project - William Beebe
WILLIAM BEEBE
by Susannah Abbey
Before the naturalist and explorer, William Beebe, and inventor Otis Barton made their foray into the deep in the spherical submarine called the "bathysphere," exploring the sea was a dangerous and awkward process. There are artists' renderings of bizarre creatures with human bodies and bottle-shaped heads from which rubbery hoses rose like misplaced elephants' trunks, stretching upward beyond the water's surface in order to connect the air-breathing biped to its only source of oxygen. The effect was rather eerie, and provided the diver with a limited range and capacity for movement.
The bathysphere itself was not perfect; the type of submersible that could carry its own oxygen supply had not yet been invented.
~~~

---

## 6. `bt_1706` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi:** I n dressmaking what are featherweight, skirt weight and open ended
- **Đáp án chuẩn (`ground_truth`):** Zips *(aliases: Siggies, Baldo Amato)*
- **Tài liệu đích (`target_doc_ids`):** `doc0092`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** In dressmaking, **featherweight**, **skirt weight**, and **open-ended** are specific classifications of zippers categorized by their weight, strength, and functionality:

*   **Featherweight Zippers:** These are the lightest and most delicate zippers, designed for fine fabrics like silk or chiffon. They are used in blouses and lingerie to prevent the fabric from puckering or sagging.
*   **Skirt Weight Zippers:** These are medium-weight zippers engineered for fabrics like denim, wool, or cotton twill. They are typically "closed-ended," meaning they have a permanent stop at the bottom, making them ideal for skirts and trousers.
*   **Open-Ended (Separating) Zippers:** These feature a "pin and box" mechanism at the base that allows the two sides of the zipper to detach completely. They are required for garments that must open fully, such as jackets, coats, and hoodies.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.20` | Correctness = `1.00`
- **Lý do Judge chấm:** The prediction correctly identifies the terms as types/classifications of zippers (zips), directly matching the ground truth. However, the retrieval source only briefly mentions "Open Ended... Zips" and "Skirt Zips" in an eBay listing snippet, and does not contain "featherweight" or any of the detailed definitions provided in the prediction, relying heavily on outside knowledge.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Types of zippers categorized by their weight, application, and functionality.
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.30` | Correctness = `1.00`): In dressmaking, these terms refer to types of zippers: "featherweight" refers to a lightweight, fine-toothed zipper designed for delicate fabrics; "skirt weight" refers to a medium-weight zipper, often featuring a locking slider, commonly used for skirts and trousers; and "open-ended" (or separating) refers to a zipper that detaches completely at the bottom, typically used for jackets, coats, and cardigans.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0120` | `score`: `0.0163` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
ance dinghies and catamarans
* Roller furling genoa
* Windward sheeting traveler
* Spinnaker chute
* Spinnaker pole launchers
* Composite construction

These innovations were possible because the FD was left as an "open" one-design class, where innovation and development in the boat is allowed and encouraged. Parameters that influence the speed of the boat directly, including hull shape, weight, and sail area are strictly controlled, but other areas can be adapted to suit.
~~~

**Chunk 2** — `doc_id`: `doc0092` | `score`: `0.0160` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
NGLE REVERSIBLE SLIDER WHICH IT IS MAKE THE SAME WORK THAN THE DOUBLE SLIDER. Here we have a Heavy Duty No.10 moulded teeth with double metal sliders. Most sizes available in White, Blac...
BUY 2 ZIPS GET 1 ZIP FREE! ADD 3 ZIPS TO YOUR BASKET!!
£3.49
|
104+ sold
Black 18" - 40" No:8 Open Ended Nylon Zips. BUY 2 ZIPS GET 1 ZIP FREE! ADD 3 ZIPS TO BASKET! Measurement is taken from bottom of zip to the top of the slider when closed. ZIPS MUST BE PAID FOR IN.
ZIPS FROM 6" UP TO 40" IN A RANGE OF COLOURS
£6.85
Buy it now
Free P&P
YOU ARE PURCHASING AN OPEN END ZIP WITH METAL TEETH MADE BY YKK PERFECT FOR COATS/JACKETS AND MANY OTHER APPLICATIONS. ZIPS HAVE A TEETH WIDTH OF 5MM WHEN CLOSED (Number 5 zip). THE ADVERTISED LE
~~~

**Chunk 3** — `doc_id`: `doc0092` | `score`: `0.0160` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Heavy Duty Zips | eBay
Heavy Duty Zips
Available in any length from 20cm up to 95cms. Free P&P
£4.50
Buy it now
Free P&P
Heavy Duty Zips. Dress and Skirt Zips. Metal Zips. 2 way Zips. Chunky plastic zips. Coat Zips. Continuous Zip. Invisible Zips.
|
500+ sold
H eavy Duty Chunky Teeth Zip. Plastic Open End. Looking For A Different Colour??. Size Available This does not affect your statutory rights.
|
60+ sold
H eavy Duty Chunky Teeth Zipper. Plastic Open End. BUY 1 GET 1 FREE . You will receive a free zip in the same size! No 5 Zip.
BOAT COVERS,SALT&UV RESISTANT,TARPAULINS,GAZEBOS TENT
£10.25
|
87+ sold
ALSO WITH A SINGLE REVERSIBLE SLIDER WHICH IT IS MAKE THE SAME WORK THAN THE DOUBLE SLIDER. Here we have a Heavy Duty No.10 moulded teeth with double metal sliders.
~~~

**Chunk 4** — `doc_id`: `doc0176` | `score`: `0.0138` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
The Grand Slam tournaments, also called majors, are the four most important annual tennis events. They offer the most ranking points, prize money, public and media attention, the greatest strength and size of field, and greater number of "best of" sets for men. The Grand Slam itinerary consists of the Australian Open in mid January, the French Open in May and June, Wimbledon in June and July, and the US Open in August and September. Each tournament is played over a period of two weeks. The Australian and United States tournaments are played on hard courts, the French on clay, and Wimbledon on grass. Wimbledon is the oldest, founded in 1877, followed by the US in 1881, the French in 1891, and the Australian in 1905.
~~~

**Chunk 5** — `doc_id`: `doc0283` | `score`: `0.0132` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
ns. Skull
8. Which tree has a variety called “Weeping”?
Ans. Willow
9. Which jet black bird lived in the Tower of London for centuries?
Ans. Raven
10. Which stone, a form of calcium carbonate are the white cliffs of Dover?
Ans. Chalk
11. Cocker, Springer and King Charles are the variety of which breed of dogs?
Ans. Spaniel
12. Which leaves can be used to sooth the pain of stinging nettles?
Ans. Dock leaves
13. What turns red in acid and blue on alkaline?
Ans. Litmus
14. The name of which prehistoric animal comes from the Greek for ‘Terrible Lizards’?
Ans. Dinosaurs
15. What is the term for when the moon passes between the earth and the sun and blocks the light 
from the latter?
Ans. Solar eclipse
Sports
1. What is the name of the Australian throwin
~~~

---

## 7. `tc_79` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi:** What was the last US state to reintroduce alcohol after prohibition?
- **Đáp án chuẩn (`ground_truth`):** Utah *(aliases: Politics of Utah, 45th State, Education in Utah, Utahn, Salt Lake Seagulls, Transport in Utah, +22 khác)*
- **Tài liệu đích (`target_doc_ids`):** `doc0094`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** The last U.S. state to reintroduce alcohol after prohibition was Mississippi, which officially repealed its state-wide prohibition laws in 1966.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** The prediction identifies Mississippi, which is completely absent from the retrieval source (making it unfaithful to the provided context) and contradicts the ground truth answer of Utah.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Mississippi
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Mississippi

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0094` | `score`: `0.0164` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Prohibition ends - Dec 05, 1933 - HISTORY.com
Prohibition ends
Publisher
A+E Networks
The 21st Amendment to the U.S. Constitution is ratified, repealing the 18th Amendment and bringing an end to the era of national prohibition of alcohol in America. At 5:32 p.m. EST, Utah became the 36th state to ratify the amendment, achieving the requisite three-fourths majority of states’ approval. Pennsylvania and Ohio had ratified it earlier in the day.
The movement for the prohibition of alcohol began in the early 19th century, when Americans concerned about the adverse effects of drinking began forming temperance societies. By the late 19th century, these groups had become a powerful political force, campaigning on the state level and calling for national liquor abstinence.
~~~

**Chunk 2** — `doc_id`: `doc0096` | `score`: `0.0161` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
unday at 8 p.m. PBS, promises to offer a thorough historical examination of American life during the period around the 18th Amendment’s rise and fall.  The three-part series focusing on Prohibition’s past, however, may lead the viewers to believe that every aspect of it ended a long time ago. Unfortunately, that is not the case.
The documentary notes, “[P]rohibition turned law-abiding citizens into criminals, and criminals into kings,” “It made a mockery of the justice system, caused illicit drinking to seem glamorous and fun, encouraged neighborhood gangs to become national crime syndicates, permitted government officials to bend and sometimes even break the law…” Unfortunately that is still the case today. The regulatory scheme enacted to “safely reintroduce” alcohol into society fol
~~~

**Chunk 3** — `doc_id`: `doc0093` | `score`: `0.0156` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Prohibition - Facts & Summary - HISTORY.com
Google
Origins of Prohibition
In the 1820s and ’30s, a wave of religious revivalism swept the United States, leading to increased calls for temperance, as well as other “perfectionist” movements such as the abolition of slavery. In 1838, the state of Massachusetts passed a temperance law banning the sale of spirits in less than 15-gallon quantities; though the law was repealed two years later, it set a precedent for such legislation. Maine passed the first state prohibition law in 1846, and a number of other states had followed suit by the time the Civil War began in 1861.
Did You Know?
In 1932, Franklin D.
~~~

**Chunk 4** — `doc_id`: `doc0094` | `score`: `0.0156` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
the late 19th century, these groups had become a powerful political force, campaigning on the state level and calling for national liquor abstinence. Several states outlawed the manufacture or sale of alcohol within their own borders. In December 1917, the 18th Amendment, prohibiting the “manufacture, sale, or transportation of intoxicating liquors for beverage purposes,” was passed by Congress and sent to the states for ratification. On January 29, 1919, the 18th Amendment achieved the necessary three-fourths majority of state ratification. Prohibition essentially began in June of that year, but the amendment did not officially take effect until January 29, 1920.
In the meantime, Congress passed the Volstead Act on
~~~

**Chunk 5** — `doc_id`: `doc0093` | `score`: `0.0154` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
te prohibition law in 1846, and a number of other states had followed suit by the time the Civil War began in 1861.
Did You Know?
In 1932, Franklin D. Roosevelt defeated the incumbent President Herbert Hoover, who once called Prohibition "the great social and economic experiment, noble in motive and far reaching in purpose." Some say FDR celebrated the repeal of Prohibition by enjoying a dirty martini, his preferred drink.
By the turn of the century, temperance societies were a common fixture in communities across the United States. Women played a strong role in the temperance movement, as alcohol was seen as a destructive force in families and marriages.
~~~

---

## 8. `qw_14417` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi:** Wuthering Heights"" by Emily Bront tells the story of which two lovers?
- **Đáp án chuẩn (`ground_truth`):** Catherine and Heathcliff
- **Tài liệu đích (`target_doc_ids`):** `doc0121`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** "Wuthering Heights" by Emily Brontë tells the story of the two lovers Catherine Earnshaw and Heathcliff.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** The prediction correctly identifies Catherine Earnshaw and Heathcliff as the two characters from the text, matching the ground truth. The information is supported by the retrieval source, which details Catherine (daughter of Mr Earnshaw) and Heathcliff growing close in *Wuthering Heights*.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): Catherine Earnshaw and Heathcliff
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Catherine and Heathcliff
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): Catherine Earnshaw and Heathcliff

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0246` | `score`: `0.0164` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Emily Jane Brontë (, commonly; 30 July 1818 – 19 December 1848) was an English novelist and poet who is best known for her only novel, Wuthering Heights, now considered a classic of English literature. Emily was the third eldest of the four surviving Brontë siblings, between the youngest Anne and her brother Branwell. She wrote under the pen name Ellis Bell.

Emily Brontë was born on 30 July 1818 in the village of Thornton, West Riding of Yorkshire, in Northern England, to Maria Branwell and an Irish father, Patrick Brontë. She was the younger sister of Charlotte Brontë and the fifth of six children, though the two oldest girls, Maria and Elizabeth, died in childhood.
~~~

**Chunk 2** — `doc_id`: `doc0121` | `score`: `0.0161` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
At sunrise Heathcliff escorts Lockwood back to Thrushcross Grange. Lockwood asks the housekeeper, Nelly Dean, about the family at Wuthering Heights, and she tells him the tale.

Heathcliff's childhood (Chapters 4 to 17)

Thirty years earlier, the owner of Wuthering Heights is Mr Earnshaw, who lives with his teenage son Hindley and his daughter Catherine. On a trip to Liverpool Earnshaw encounters a homeless boy, described as a "dark-skinned gypsy in aspect". He adopts the boy and names him Heathcliff. Hindley feels that Heathcliff has supplanted him in his father's affections and becomes bitterly jealous. Catherine and Heathcliff become friends, and spend hours each day playing on the moors. They grow close.
~~~

**Chunk 3** — `doc_id`: `doc0121` | `score`: `0.0159` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
er's affections and becomes bitterly jealous. Catherine and Heathcliff become friends, and spend hours each day playing on the moors. They grow close.

Hindley is sent to college. Three years later Earnshaw dies and Hindley becomes the landowner; he is now master of Wuthering Heights. He returns to live there with his new wife, Frances. He allows Heathcliff to stay but only as a servant.
~~~

**Chunk 4** — `doc_id`: `doc0246` | `score`: `0.0156` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
të. She was the younger sister of Charlotte Brontë and the fifth of six children, though the two oldest girls, Maria and Elizabeth, died in childhood. In 1820, shortly after the birth of Emily's younger sister Anne, the family moved eight miles away to Haworth, where Patrick was employed as perpetual curate; here the children developed their literary talents.
~~~

**Chunk 5** — `doc_id`: `doc0106` | `score`: `0.0154` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
The final emergence of a truly indigenous English-language poetry in the United States was the work of two poets, Walt Whitman (1819–1892) and Emily Dickinson (1830–1886). On the surface, these two poets could not have been less alike. Whitman's long lines, derived from the metric of the King James Version of the Bible, and his democratic inclusiveness stand in stark contrast with Dickinson's concentrated phrases and short lines and stanzas, derived from Protestant hymnals.
~~~

---

## 9. `bt_2502` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi:** Where are the headquarters of the Australia Rugby Football Union
- **Đáp án chuẩn (`ground_truth`):** Twickenham *(aliases: Tuiccanham, Chase bridge, Orleans Infants School, Twittenham, Orleans Primary School, Orleans Infants, +3 khác)*
- **Tài liệu đích (`target_doc_ids`):** `doc0128, doc0129`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.60` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** The headquarters of the Australia Rugby Football Union (officially known as Rugby Australia) are located at the Rugby Australia Building, 29-33 Moore Park Road, Moore Park, NSW 2021, Sydney, Australia.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** The prediction is entirely unsupported by the provided retrieval source, which mentions Twickenham Stadium for the RFU and contains no reference to Moore Park or Sydney. Furthermore, the prediction directly contradicts the ground truth answer of Twickenham.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): Sydney, Australia
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): Sydney, Australia

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0129` | `score`: `0.0164` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
The RFU is an industrial and provident society owned by over 2,000 member clubs, representing over 2.5 million registered players, and forms the largest rugby union society in the world, and one of the largest sports organisations in England. It is based at Twickenham Stadium, London.

In September 2010 the women's rugby body the Rugby Football Union for Women (RFUW) was integrated into the RFU as a "constituent body", and whilst it retains some independence within the organisation, its adoption of RFU structures and management effectively unify the men's and women's sport under a single governing body.
~~~

**Chunk 2** — `doc_id`: `doc0128` | `score`: `0.0161` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
ey then travelled to the Northern hemisphere for matches against Scotland and Wales where they were not able to score a try in either of their losses. The tour of Britain and Ireland continued into 1976, and Australia lost to England at Twickenham, but were able to defeat Ireland at Lansdowne Road. On their way home Australia played one more match—in Los Angeles against the United States. Australia won 24–12. In June of that year, Australia hosted Fiji for a three Test series and won all three. Australia finished the year with their tour of Europe where the team played two Tests against France in France, but lost both of them. There were no Wallaby tests played in 1977.
~~~

**Chunk 3** — `doc_id`: `doc0128` | `score`: `0.0157` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
The following year, Australia hosted Tonga, and after winning the first Test, they lost 11–16 at Ballymore in their second. Australia also had a short tour of the United Kingdom in November 1973 where they lost 24–0 to Wales, and 20–3 to England. In 1974, Australia hosted the All Blacks for a three Test series—losing two, but drawing in Brisbane.

In 1975 Australia defeated England in a two Test series at home. Australia then played Japan for the first time; beating them by 30 points in the first of two matches, and then winning 50 to 25 in the second. They then travelled to the Northern hemisphere for matches against Scotland and Wales where they were not able to score a try in either of their losses.
~~~

**Chunk 4** — `doc_id`: `doc0030` | `score`: `0.0147` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
2.5 billion for development assistance. Australia ranks fifteenth overall in the Center for Global Development's 2012 Commitment to Development Index.

Australia's armed forces—the Australian Defence Force (ADF)—comprise the Royal Australian Navy (RAN), the Australian Army and the Royal Australian Air Force (RAAF), in total numbering 81,214 personnel (including 57,982 regulars and 23,232 reservists) as of November 2015. The titular role of Commander-in-Chief is vested in the Governor-General, who appoints a Chief of the Defence Force from one of the armed services on the advice of the government. Day-to-day force operations are under the command of the Chief, while broader administration and the formulation of defence policy is undertaken by the Minister and Department of Defence.
~~~

**Chunk 5** — `doc_id`: `doc0030` | `score`: `0.0146` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Along with New Zealand, the United Kingdom, Malaysia and Singapore, Australia is party to the Five Power Defence Arrangements, a regional defence agreement. A founding member country of the United Nations, Australia is strongly committed to multilateralism and maintains an international aid program under which some 60 countries receive assistance. The 2005–06 budget provides A$2.5 billion for development assistance. Australia ranks fifteenth overall in the Center for Global Development's 2012 Commitment to Development Index.
~~~

---

## 10. `tc_453` — [CÓ GOLD CHUNK — LỖI GENERATION/SUY LUẬN]

- **Câu hỏi:** In the Bible, who did the sun and moon stand still before?
- **Đáp án chuẩn (`ground_truth`):** Joshua *(aliases: Yehosheya, Joshua ben Nun, Yoshoa, Yehoshiya, Yosha, Y'hoshea, +45 khác)*
- **Tài liệu đích (`target_doc_ids`):** `doc0142, doc0143, doc0144, doc0146, doc0147, doc0148`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `1.00` | Recall = `0.67`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** According to the Bible, the sun and moon stood still before the people of Israel (the Israelites).
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.50` | Correctness = `0.00`
- **Lý do Judge chấm:** The Ground Truth states that the sun and moon stood still before Joshua. The Prediction incorrectly identifies the people of Israel (the Israelites). While the text notes Joshua spoke in the sight/presence of Israel, it does not state that the celestial bodies stood still before the Israelites.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `1.00` | Faithfulness = `N/A` | Correctness = `1.00`): Joshua
- **Standard RAG** (EM = `0.00` | Faithfulness = `0.30` | Correctness = `0.00`): Gibeon and the Valley of Aijalon
- **Answer Refinement** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): Joshua

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0146` | `score`: `0.0163` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
he Valley of Aijalon.”
New American Standard Bible
Then Joshua spoke to the LORD in the day when the LORD delivered up the Amorites before the sons of Israel, and he said in the sight of Israel, "O sun, stand still at Gibeon, And O moon in the valley of Aijalon."
King James Bible
Then spake Joshua to the LORD in the day when the LORD delivered up the Amorites before the children of Israel, and he said in the sight of Israel, Sun, stand thou still upon Gibeon; and thou, Moon, in the valley of Ajalon.
JPS Tanakh 1917
Then spoke Joshua to the LORD in the day when the LORD delivered up the Amorites before the children of Israel; and he said in the sight of Israel: 'Sun, stand thou still upon Gib
~~~

**Chunk 2** — `doc_id`: `doc0142` | `score`: `0.0159` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Apologetics Press - Did the Sun Stand Still?
Did the Sun Stand Still?
by 
Brad Bromling, D.Min.
Q.
How can I believe the Bible is reliable when it says that the Sun “stood still” at the request of Joshua?
A.
This question relates to the history narrated in Joshua 10. After the defeat of Ai, five kings of Canaan joined forces to attack the city of Gibeon for making an alliance with Israel. Upon hearing of this move, Joshua and his men marched through the night from Gilgal to Gibeon where, with the Lord's help, Israel waged war. In the midst of battle, Joshua prayed to God that the Sun would stand still until Israel could vanquish her enemy. This request was granted, as the record states: “So the sun stood still in the midst of heaven, and did not hasten to go down for about a whole day.
~~~

**Chunk 3** — `doc_id`: `doc0146` | `score`: `0.0156` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Joshua 10:12 On the day the LORD gave the Amorites over to Israel, Joshua said to the LORD in the presence of Israel: "Sun, stand still over Gibeon, and you, moon, over the Valley of Aijalon."
New Living Translation
On the day the LORD gave the Israelites victory over the Amorites, Joshua prayed to the LORD in front of all the people of Israel. He said, "Let the sun stand still over Gibeon, and the moon over the valley of Aijalon."
English Standard Version
At that time Joshua spoke to the LORD in the day when the LORD gave the Amorites over to the sons of Israel, and he said in the sight of Israel, “Sun, stand still at Gibeon, and moon, in the Valley of Aijalon.”
New American Standard Bible
Then Joshua spoke to the LORD in the day when the LORD delivered up the Amorites before the sons of
~~~

**Chunk 4** — `doc_id`: `doc0148` | `score`: `0.0156` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Did the Sun Stand Still?
Did the Sun Stand Still?
Posted March 12, 2012
Greetings to you all,
I found your site and started reading a good article from one named Ayo. I have a question about a comment Ayo made toward the middle about the Lord making a Solar System.
I grew up in paganism and the public school system. We learned about the solar system with the earth rotating on an axis and planets and everything revolving around the sun.
Then I was born again, studying the Word and giving up my doctrines and philosophies, etc.
I found out what I learned in school was science falsely so-called and theories of men. I learned throughout the bible that the sun rises and sets. God made the earth first, then sun, moon and stars to serve the earth.
~~~

**Chunk 5** — `doc_id`: `doc0143` | `score`: `0.0155` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
Sun, Stand Thou Still
Sun, Stand Thou Still
In the course of many Science and Religion debates, one of the favorite targets of the scientists is the passage in Joshua 10: 12-13, in which it is concluded that ï¿½the sun stood still, and the moon stayed.ï¿½  Scientists like to point out the mechanical difficulty in this process, for which the religionists have little answer, except to rely on faith and belief.  As it turns out, those in favor of the more literal translation of Joshua are probably correct, and the scientists have once again mistook phenomena for which they donï¿½t understand for religious enthusiasm.
 
The basic concept is contained in the article, "Sun, Stand Thou Still; A Consideration of the Possibilityï¿½.  Basically, the article relies on biblical and other ancient
~~~

---

## 11. `qw_12124` — [HIT DOC NHƯNG CHUNK KHÔNG CHỨA ĐÁP ÁN]

- **Câu hỏi:** Which car company, in 1986, comissioned ""Cars"", a series of artworks to track the evolution of its designs, from Andy Warhol?
- **Đáp án chuẩn (`ground_truth`):** Mercedes-Benz *(aliases: Mercedez-Benz, Teleaid, Mercedes-Benz MLC-Class, BlueHybrid, Mercedes-Benz CLE-Class, Mercades Benz, +9 khác)*
- **Tài liệu đích (`target_doc_ids`):** `doc0159`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `False` | Precision = `0.40` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** The provided documents do not contain information about a series of artworks titled "Cars" commissioned to track the evolution of a car company's designs. The only 1986 commission mentioned is by BMW, which hired Andy Warhol to paint a BMW M1 racing car for their "BMW Art Car" project.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.20` | Correctness = `0.00`
- **Lý do Judge chấm:** The prediction correctly notes that the documents do not mention the series "Cars", but it hallucinates that the provided documents mention a 1986 commission by BMW (BMW is not mentioned in the retrieval source at all). Additionally, it fails to identify the correct car company, Mercedes-Benz.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `0.00`): BMW
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`): BMW

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0159` | `score`: `0.0161` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Warhol was born on August 6, 1928 in Pittsburgh, Pennsylvania. He was the fourth child of Ondrej Warhola (Americanized as Andrew Warhola, Sr., 1889–1942) and Julia (née Zavacká, 1892–1972), whose first child was born in their homeland and died before their move to the U.S.

His parents were working-class Lemko emigrants from Mikó (now called Miková), located in today's northeastern Slovakia, part of the former Austro-Hungarian Empire. Warhol's father emigrated to the United States in 1914, and his mother joined him in 1921, after the death of Warhol's grandparents. Warhol's father worked in a coal mine. The family lived at 55 Beelen Street and later at 3252 Dawson Street in the Oakland neighborhood of Pittsburgh. The family was Byzantine Catholic and attended St.
~~~

**Chunk 2** — `doc_id`: `doc0159` | `score`: `0.0161` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
ived at 55 Beelen Street and later at 3252 Dawson Street in the Oakland neighborhood of Pittsburgh. The family was Byzantine Catholic and attended St. John Chrysostom Byzantine Catholic Church. Andy Warhol had two older brothers—Pavol (Paul), the oldest, was born before the family emigrated; Ján was born in Pittsburgh. Pavol's son, James Warhola, became a successful children's book illustrator.
~~~

**Chunk 3** — `doc_id`: `doc0105` | `score`: `0.0160` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
pectively applied to October 19 and October 20, 1929, which occurred after Black Thursday on October 15, which started the Stock Market Crash of 1929.

In late 1985 and early 1986, the United States economy began shifting from a rapidly growing recovery from the early 1980s recession to a slower growing expansion, which resulted in a brief "soft landing" period as the economy slowed and inflation dropped. The stock market advanced significantly, with the Dow peaking in August 1987 at 2,722 points, or 44% over the previous year's closing of 1,895 points. Further financial uncertainty may have resulted from the collapse of OPEC in early 1986, which led to crude oil price decreasing by more than 50% by mid-1986.
~~~

**Chunk 4** — `doc_id`: `doc0065` | `score`: `0.0132` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
utionise the way music was heard and experienced. EMI’s history starts at one of the companies that Berliner formed: The Gramophone Company in London. Established in 1897, it took the lead in bringing together the new sound recording machines and musicians.
Initially, the medium was largely shunned by established stars, as many saw it as something of a gimmick. The Gramophone Company however realised that these artists were the key to introducing recorded music to wider audiences. Through forging relationships with these stars, within a few years its roster of artists included Adelina Patti, Nellie Melba and, perhaps most significantly, the Italian tenor Enrico Caruso.
~~~

**Chunk 5** — `doc_id`: `doc0065` | `score`: `0.0125` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
stars, within a few years its roster of artists included Adelina Patti, Nellie Melba and, perhaps most significantly, the Italian tenor Enrico Caruso. Over the course of his career, The Gramophone Company released some 240 Caruso records, and his substantial sales and resultant fame around the world – not to mention his si
~~~

---

## 12. `bt_2386` — [LỖI RETRIEVAL — MISS]

- **Câu hỏi:** In a poll conducted in the early 1970's who was voted the most hated man in history
- **Đáp án chuẩn (`ground_truth`):** Adolf Hitler *(aliases: Adolpf Hitler, Adolph Hiter, HitlerAdolf, Adolph Hitler's medical health, Adolph Schicklegruber, Adolf Hiedler, +51 khác)*
- **Tài liệu đích (`target_doc_ids`):** `N/A`
- **Retrieval (`hybrid`):** Hit = `False` | Has Gold Chunk = `False` | Precision = `0.00` | Recall = `0.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** There is no widely recognized or definitive historical record of a credible poll conducted in the early 1970s that officially crowned a single individual as the "most hated man in history." Any claims identifying a specific person as the winner of such a poll are considered anecdotal or based on non-scientific surveys.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `0.00` | Correctness = `0.00`
- **Lý do Judge chấm:** The retrieval source does not contain any information about a poll on the most hated man in history, so the prediction is not supported by the provided text. Furthermore, the prediction is incorrect as it fails to identify Adolf Hitler, who is the correct answer according to the ground truth.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `1.00` | Faithfulness = `N/A` | Correctness = `1.00`): Adolf Hitler
- **Standard RAG** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `0.00`): I do not know.
- **Answer Refinement** (EM = `1.00` | Faithfulness = `0.00` | Correctness = `1.00`): Adolf Hitler

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0174` | `score`: `0.0129` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Top 10 Worst Dictators In History - TheTopTens®
Top 10 Worst Dictators In History
OzzyVanHalen
2500 unarmed protesters killed in 45 minutes last night may 5th 2013 3am
Building collapsed killed many people and she refused to take help from foreign countries.
Rejected Lied to CNN that she allowed their journalist to cover the building collapse story where as she didn't allow actually. Many civilian are being killed by her supporters and police under direct order to fire upon the unarmed protesters who did a rally to show their feelings and point the fault of the present government.
Holding the power like her father. Doing same as He did. Banned the basic rights of expressing opinions.
~~~

**Chunk 2** — `doc_id`: `doc0303` | `score`: `0.0116` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Kipling was one of the most popular writers in the United Kingdom, in both prose and verse, in the late 19th and early 20th centuries. Henry James said: "Kipling strikes me personally as the most complete man of genius, as distinct from fine intelligence, that I have ever known." In 1907, at the age of 42, he was awarded the Nobel Prize in Literature, making him the first English-language writer to receive the prize, and its youngest recipient to date. He was also sounded out for the British Poet Laureateship and on several occasions for a knighthood, both of which he declined.
~~~

**Chunk 3** — `doc_id`: `doc0272` | `score`: `0.0114` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
The Roman emperor was the ruler of the Roman State during the imperial period (starting in 27 BC). The emperors used a variety of different titles throughout history. Often when a given Roman is described as becoming "emperor" in English, it reflects his taking of the title Augustus or Caesar. Another title often used was imperator, originally a military honorific. Early Emperors also used the title princeps (first citizen). Emperors frequently amassed Republican titles, notably princeps Senatus, consul and Pontifex Maximus.
~~~

**Chunk 4** — `doc_id`: `doc0303` | `score`: `0.0111` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
est recipient to date. He was also sounded out for the British Poet Laureateship and on several occasions for a knighthood, both of which he declined.

Kipling's subsequent reputation has changed according to the political and social climate of the age and the resulting contrasting views about him continued for much of the 20th century. George Orwell called him a "prophet of British imperialism". 
Literary critic Douglas Kerr wrote: "[Kipling] is still an author who can inspire passionate disagreement and his place in literary and cultural history is far from settled. But as the age of the European empires recedes, he is recognised as an incomparable, if controversial, interpreter of how empire was experienced.
~~~

**Chunk 5** — `doc_id`: `doc0173` | `score`: `0.0110` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
American Communist party, which had repeatedly described the war between the Axis Powers and the Allied Powers as an imperialist war, now called it a "people's war" against Fascism. Indeed almost all Americans were now in agreement-capitalists, Communists, Democrats, Republicans, poor, rich, and middle class-that this was indeed a people's war.
Was it?
By certain evidence, it was the most popular war the United States had ever fought. Never had a greater proportion of the country participated in a war: 18 million served in the armed forces, 10 million overseas; 25 million workers gave of their pay envelope regularly for war bonds. But could this be considered a manufactured support, since all the pow
~~~

---

## 13. `tc_518` — [LỆCH ĐỊNH DẠNG EM (CORRECTNESS ≥ 0.8)]

- **Câu hỏi:** What was Eddie Murphy's first movie?
- **Đáp án chuẩn (`ground_truth`):** 48 Hours *(aliases: 48 time, forty-eight  time)*
- **Tài liệu đích (`target_doc_ids`):** `doc0189`
- **Retrieval (`hybrid`):** Hit = `True` | Has Gold Chunk = `True` | Precision = `0.60` | Recall = `1.00`

### Chi tiết câu trả lời bị sai (ASTUTE RAG)

- **Đáp án ASTUTE RAG:** Eddie Murphy's first movie was *48 Hrs.*, released in 1982.
- **Điểm số:** Exact Match = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`
- **Lý do Judge chấm:** The prediction accurately identifies Eddie Murphy's first film as 48 Hrs. (48 Hours) released in 1982, which is supported by the retrieval source and matches the ground truth.

### So sánh nhanh các chế độ khác

- **No RAG** (EM = `0.00` | Faithfulness = `N/A` | Correctness = `1.00`): 48 Hrs.
- **Standard RAG** (EM = `1.00` | Faithfulness = `1.00` | Correctness = `1.00`): 48 Hours
- **Answer Refinement** (EM = `0.00` | Faithfulness = `1.00` | Correctness = `1.00`): 48 Hrs.

### Nguồn Retrieval đã trả về (5 chunks)

**Chunk 1** — `doc_id`: `doc0189` | `score`: `0.0164` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Birthplace:
Brooklyn, New York
The son of a Brooklyn policeman who died when he was eight, African-American comedy superstar Eddie Murphy was raised in the comfortable middle-class community of Hempstead, NY, by his mother and stepfather. A natural-born class clown, he was voted the most popular student at Roosevelt Junior and Senior High. By the age of 15, he was doing standup gigs at 25 to 50 dollars a pop, and within a few years he was headlining on the comedy-club circuit.
Murphy was 19 he was when hired as one of the backup performers on the NBC comedy weekly Saturday Night Live.
~~~

**Chunk 2** — `doc_id`: `doc0189` | `score`: `0.0161` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
s headlining on the comedy-club circuit.
Murphy was 19 he was when hired as one of the backup performers on the NBC comedy weekly Saturday Night Live. His unique blend of youthful arrogance, sharkish good cheer, underlying rage, and street-smart versatility transformed the comedian into SNL's prime attraction, and soon the country was reverberating with imitations of such choice Murphy characterizations as sourball celebrity Gumby, inner-city kiddie host Mr. Robinson, prison poet Tyrone Green, and the Little Rascals' Buckwheat. Just when it seemed that he couldn't get any more popular, Murphy was hastily added to the cast of Walter Hill's 1982 comedy/melodrama feature film 48 Hours, and voila, an eight-million-dollars-per-picture movie star was born.
~~~

**Chunk 3** — `doc_id`: `doc0189` | `score`: `0.0156` | ✅ `[CHỨA ĐÁP ÁN]`
~~~text
y added to the cast of Walter Hill's 1982 comedy/melodrama feature film 48 Hours, and voila, an eight-million-dollars-per-picture movie star was born. The actor followed this cinematic triumph with John Landis' Trading Places, a Prince and the Pauper update released during the summer of 1983, the s
~~~

**Chunk 4** — `doc_id`: `doc0247` | `score`: `0.0140` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Phoenix would have followed [Interview with the Vampire] by appearing as Susan Sarandon's son in Safe Passage" (1994), a role that went to Sean Astin. 
* Phoenix had signed onto the lead role in Broken Dreams, a screenplay written by John Boorman and Neil Jordan (to be directed by Boorman), and co-starring Winona Ryder. The film was put on hold due to Phoenix's death. In June 2012, it was announced that Caleb Landry Jones had been cast in the role. 
* Gus Van Sant had gotten Phoenix to agree to play the role of Cleve Jones in Milk when he was originally planning on making the movie in the early 1990s. The role was eventually played by Emile Hirsch in 2008. When asked in Interview magazine, "You were going to do a movie with River about Andy Warhol, right?" Van Sant said, "Yeah. River
~~~

**Chunk 5** — `doc_id`: `doc0288` | `score`: `0.0138` | ❌ `[KHÔNG CHỨA ĐÁP ÁN]`
~~~text
Fuel drums, a fuel tank, the EPIRB, an empty life raft, and some other flotsam were the only wreckage ever found. The ship was presumed lost at sea somewhere along the continental shelf near Sable Island.

* Frank William "Billy" Tyne Jr. (Captain), aged 37 Gloucester, Massachusetts
* Michael "Bugsy" Moran, aged 36 Bradenton Beach, Florida
* Dale R. "Murph" Murphy, aged 30 Bradenton Beach, Florida
* Alfred Pierre, aged 32 New York City
* Robert F. "Bobby" Shatford, aged 30 Gloucester, Massachusetts
* David "Sully" Sullivan, aged 28 New York City
~~~

---

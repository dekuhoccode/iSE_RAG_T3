# Chunks câu sai ngữ nghĩa — TriviaQA (Gemini `gemini-3.1-flash-lite`, Retriever `dense`)

- **Nguồn ghép:** `fullresult.json` (`triviaqa`, tổng `100` câu)
- **Tiêu chí lọc chính:** `ASTUTE RAG` có `Correctness < 0.8` (**`7 / 100`** câu lỗi ngữ nghĩa)
- **Ghi chú thêm:** Còn **`2`** câu đúng ngữ nghĩa (`Corr ≥ 0.8`) nhưng `EM = 0` (`ERR_05_Format_Mismatch`) — liệt kê tóm tắt ở cuối tài liệu.

## Mục lục các câu lỗi ngữ nghĩa (`Correctness < 0.8`)

| # | Question ID | Type | EM | Corr | Faith | Hit | Gold | Mã lỗi MECE | Đáp án chuẩn | Đáp án ASTUTE (rút gọn) |
|---:|---|:---:|---:|---:|---:|:---:|:---:|---|---|---|
| 1 | `qb_3703` | `-` | `0.00` | `0.00` | `0.30` | ❌ | ❌ | `ERR_04_Dual_Knowledge_Gap` | Hedgehog | There is no character or creature named "Yona" in the novel  |
| 2 | `qb_3065` | `-` | `0.00` | `0.00` | `0.80` | ❌ | ❌ | `ERR_04_Dual_Knowledge_Gap` | K | The International Vehicle Registration code for Cambodia is  |
| 3 | `qg_736` | `-` | `1.00` | `0.70` | `1.00` | ✅ | ✅ | `ERR_01_Gold_Present_Reasoning_Fail` | Adam Smith | While the phrase "a nation of shopkeepers" is most famously  |
| 4 | `sfq_13471` | `-` | `0.00` | `0.30` | `1.00` | ✅ | ✅ | `ERR_02_Noise_Overrides_Memory` | BUGS BUNNY | The cartoon character in the 1938 short *Porky's Hare Hunt*  |
| 5 | `sfq_11478` | `-` | `0.00` | `0.00` | `0.00` | ✅ | ✅ | `ERR_01_Gold_Present_Reasoning_Fail` | Major | In the modern British Army, the commissioned rank indicated  |
| 6 | `sfq_15448` | `-` | `1.00` | `0.30` | `0.40` | ✅ | ✅ | `ERR_03_Hallucination_Overrides_RAG` | 75 | In the **United Kingdom**, there is no longer a universal ag |
| 7 | `sfq_20621` | `-` | `0.00` | `0.00` | `0.00` | ✅ | ✅ | `ERR_03_Hallucination_Overrides_RAG` | Kirsty Young | The current presenter of the BBC Radio 4 programme Desert Is |

---

## 1. `qb_3703` — [ERR_04_Dual_Knowledge_Gap]

- **Câu hỏi:** In the novel ‘Watership Down’, Yona is what type of creature?
- **Ground Truth:** `Hedgehog` *(aliases: ['Domestic Hedgehog', 'Hedgehog', 'Hedge hog', 'Erinaceinae', 'Hedge Hog', 'Hedgehogs', 'Hedgepig'])*
- **Target Doc IDs:** `[]`
- **Retrieval (`dense`):** Hit=`False` | Has Gold Chunk=`False` | P@5=`0.00` | R@5=`0.00`
- **Nhóm xung đột (`Corr ≥ 0.8`):** `Both_Incorrect` | **Trạng thái ASTUTE:** `Vẫn sai`
- **No RAG** (EM=`0.00`, Corr=`0.00`): a bird
- **Standard RAG** (EM=`0.00`, Faith=`1.00`, Corr=`0.00`): I do not know.
- **Answer Refinement** (EM=`0.00`, Faith=`0.00`, Corr=`0.00`): There is no character named Yona in the novel ‘Watership Down’.
- **ASTUTE RAG** (EM=`0.00`, Faith=`0.30`, Corr=`0.00`): There is no character or creature named "Yona" in the novel *Watership Down*. The story focuses on a group of anthropomorphised rabbits, and "Yona" does not appear in the text.
- **Judge Reason (ASTUTE):** The prediction is entirely incorrect; Yona is indeed a hedgehog in the novel *Watership Down*. Furthermore, the claim that Yona does not appear in the book is not supported by the provided retrieval source, as the excerpts do not provide a comprehensive list of all characters or creatures in the novel.
- **Internal Passage (`P_GEN`):** I don't know

**Chunk 1** (`doc0215` | `Watership Down` | score=`0.6937` | non-gold):
~~~text
of his warren's success and its future. Leaving his friends and no-longer-needed body behind, Hazel departs Watership Down with the spirit guide. "Lapine" is a fictional language created by author Richard Adams for the novel, where it is spoken by the rabbit characters. The language was again used in Adams' 1996 sequel, "Tales from Watership Down", and has appeared in both the film and television adaptations. The language fragments in the books consist of a few dozen distinct words, used mainly for the naming of rabbits, their mythological characters, and objects in their world. The name "Lapine" comes from the
~~~

**Chunk 2** (`doc0201` | `Watership Down` | score=`0.6857` | non-gold):
~~~text
Watership Down Watership Down is a survival and adventure novel by English author Richard Adams, published by Rex Collings Ltd of London in 1972. Set in southern England, the story features a small group of rabbits. Although they live in their natural environment, they are anthropomorphised, possessing their own culture, language, proverbs, poetry, and mythology. Evoking epic themes, the novel follows the rabbits as they escape the destruction of their warren and seek a place to establish a new home, encountering perils and temptations along the way. "Watership Down" was Richard Adams' first novel. Although it was rejected by several
~~~

**Chunk 3** (`doc0205` | `Watership Down, Hampshire` | score=`0.6626` | non-gold):
~~~text
Watership Down, Hampshire Watership Down is a hill, or down, at Ecchinswell in the civil parish of Ecchinswell, Sydmonton and Bishops Green in the English county of Hampshire, as part of the Hampshire Downs. It rises fairly steeply on its northern flank (the scarp side), but to the south the slope is much gentler (the dip side). The Down is best known as the setting for Richard Adams' 1972 novel about rabbits, also called "Watership Down". The area is popular with cyclists and walkers. A bridleway, the Wayfarer's Walk cross county footpath, runs along the ridge of the Down which
~~~

**Chunk 4** (`doc0210` | `Watership Down` | score=`0.6530` | non-gold):
~~~text
similar vein, literary critic Jane Resh Thomas stated that "Watership Down" "draws upon ... an anti-feminist social tradition which, removed from the usual human context and imposed upon rabbits, is eerie in its clarity". Thomas also called it a "splendid story" in which "anti-feminist bias ... damages the novel in only a minor way". Adams' 1996 sequel, "Tales from Watership Down" includes stories where the female rabbits play a more prominent role in the Watership Down warren. It has been suggested that this might have been an attempt to modernise the story, to make it more in tune with the
~~~

**Chunk 5** (`doc0206` | `Watership Down (miniseries)` | score=`0.6516` | non-gold):
~~~text
Watership Down (miniseries) Watership Down is an upcoming animated television miniseries directed by Noam Murro. It is based on the 1972 novel of the same name by Richard Adams and adapted by Tom Bidwell. It was scheduled to be released on 25 December 2018, Christmas Day, but has been moved to 23 December 2018. In July 2014, it was announced that the BBC would be airing a new animated miniseries based on the novel. In April 2016, it was announced that the series would be a co-production between the BBC and Netflix, and would consist of four one hour episodes.
~~~

---

## 2. `qb_3065` — [ERR_04_Dual_Knowledge_Gap]

- **Câu hỏi:** What is the International Vehicle Registration for Cambodia?
- **Ground Truth:** `K` *(aliases: ['🅺', '🄺', 'ⓚ', '🄚', 'Ｋ', '🅚', 'Kay (letter)', 'K (letter)'])*
- **Target Doc IDs:** `[]`
- **Retrieval (`dense`):** Hit=`False` | Has Gold Chunk=`False` | P@5=`0.00` | R@5=`0.00`
- **Nhóm xung đột (`Corr ≥ 0.8`):** `Both_Incorrect` | **Trạng thái ASTUTE:** `Vẫn sai`
- **No RAG** (EM=`0.00`, Corr=`0.00`): KH
- **Standard RAG** (EM=`0.00`, Faith=`1.00`, Corr=`0.00`): KH
- **Answer Refinement** (EM=`0.00`, Faith=`1.00`, Corr=`0.00`): KH
- **ASTUTE RAG** (EM=`0.00`, Faith=`0.80`, Corr=`0.00`): The International Vehicle Registration code for Cambodia is KH.
- **Judge Reason (ASTUTE):** The prediction drew "KH" from doc0227, which notes that a regional 2004 Southeast Asian agreement uses "Cambodia KH (ISO codes)", though it misinterprets this as Cambodia's general international vehicle registration code. Based on the Ground Truth, the correct code is "K", making the prediction incorrect.
- **Internal Passage (`P_GEN`):** **International Vehicle Registration Code for Cambodia**  The international vehicle registration code (also known as the distinguishing sign for motor vehicles in international traffic) for Cambodia is **KH**.

**Chunk 1** (`doc0222` | `Vehicle registration plates of Cambodia` | score=`0.7949` | non-gold):
~~~text
Vehicle registration plates of Cambodia Cambodian vehicle license plates are the license plates attached to most motorized road vehicles in Cambodia, which are required by law. Khmer license plates display the name of the province where the vehicle was registered. The owner must register the car in the province where he lives; this can be a different province from where he has his official residency (as shown in the house register). If the title to the car is transferred to someone else, and the new owner lives in a different province, the number usually changes. The current Khmer vehicle license
~~~

**Chunk 2** (`doc0221` | `Vehicle registration plates of Cambodia` | score=`0.7818` | non-gold):
~~~text
plate. When people use registered cars temporarily outside Cambodia, they may have English temporary plates. The English plates are the same number as the real plates, and used for that car only. The plate has the province name in English at the bottom, instead of in Khmer. Today this is used for every car. Cambodian license plates use the Khmer name of the province or district where its owner (a person or company) is located or registered. Vehicle registration plates of Cambodia Cambodian vehicle license plates are the license plates attached to most motorized road vehicles in Cambodia, which are
~~~

**Chunk 3** (`doc0224` | `Vehicle registration plates of Cambodia` | score=`0.7550` | non-gold):
~~~text
for auction in Cambodia. Special plates have an appropriate number from 301 numerals, and are assigned to 1–7 seat private automobiles. They have black text, in contrast to the white background of typical plates. Cars owned by the police get the red plate with "នគរបាល" as the province of registration. Embassy and consulate vehicles have their own license plates with yellow background and blue text. The royal family's license plate has two yellow letters in Khmer script (រន) and three yellow numbers on a blue plate. Until 1993, new cars not yet getting the real plate get the five-digit number
~~~

**Chunk 4** (`doc0227` | `International vehicle registration code` | score=`0.7291` | non-gold):
~~~text
Convention on Road Traffic of 1949 and the Vienna Convention on Road Traffic of 1968. Many vehicle codes created since the adoption of ISO 3166 coincide with ISO two- or three-letter codes. The 2004 South-East Asian "Agreement ... for the Facilitation of Cross-Border Transport of Goods and People" uses a mixture of ISO and DSIT codes: Myanmar uses MYA, China CHN, and Cambodia KH (ISO codes), Thailand uses T (DSIT code), Laos LAO, and Vietnam VN (coincident ISO and DSIT codes). The Vienna Convention on Road Traffic was concluded in Vienna on 8 November 1968. Since its entry into force
~~~

**Chunk 5** (`doc0226` | `International vehicle registration code` | score=`0.7121` | non-gold):
~~~text
International vehicle registration code The country in which a motor vehicle's vehicle registration plate was issued may be indicated by an international licence plate country code, formerly known as an International Registration Letter or International Circulation Mark. The sign must be displayed on the rear of the vehicle. The sign may either be placed separately from the registration plate, or be incorporated into the vehicle registration plate. The allocation of codes is maintained by the United Nations Economic Commission for Europe as the "Distinguishing Signs Used on Vehicles in International Traffic" (sometimes abbreviated to DSIT), a
~~~

---

## 3. `qg_736` — [ERR_01_Gold_Present_Reasoning_Fail]

- **Câu hỏi:** Who famously described England as “a nation of shopkeepers”?
- **Ground Truth:** `Adam Smith` *(aliases: ['Adam smith', 'Vile maxim', 'A Smith', 'Adam Smith'])*
- **Target Doc IDs:** `['doc0885']`
- **Retrieval (`dense`):** Hit=`True` | Has Gold Chunk=`True` | P@5=`0.20` | R@5=`1.00`
- **Nhóm xung đột (`Corr ≥ 0.8`):** `Both_Incorrect` | **Trạng thái ASTUTE:** `Vẫn sai`
- **No RAG** (EM=`0.00`, Corr=`0.00`): Napoleon Bonaparte
- **Standard RAG** (EM=`0.00`, Faith=`1.00`, Corr=`0.00`): Bertrand Barère de Vieuzac
- **Answer Refinement** (EM=`1.00`, Faith=`1.00`, Corr=`0.90`): The phrase is commonly attributed to Napoleon Bonaparte, but there is no contemporary evidence that he ever used it. It was first used in an offensive sense by the French revolutionary Bertrand Barère de Vieuzac in 1794, and a similar sentiment appeared earlier in Adam Smith’s *The Wealth of Nations* (1776).
- **ASTUTE RAG** (EM=`1.00`, Faith=`1.00`, Corr=`0.70`): While the phrase "a nation of shopkeepers" is most famously attributed to Napoleon Bonaparte, historical evidence suggests he likely did not originate it. The phrase was first used in an offensive sense by the French revolutionary Bertrand Barère de Vieuzac in 1794, and a similar sentiment appeared earlier in Adam Smith's *The Wealth of Nations* (1776).
- **Judge Reason (ASTUTE):** The prediction is completely faithful to the retrieval source. However, while the Ground Truth specifically identifies Adam Smith, the prediction attributes the famous description primarily to Napoleon Bonaparte and states only that a "similar sentiment" appeared earlier in Adam Smith's work, rather than identifying Smith as the direct answer.
- **Internal Passage (`P_GEN`):** **Document: Attribution of the Phrase "A Nation of Shopkeepers"**  **Question:** Who famously described England as “a nation of shopkeepers”?  **Answer:** The phrase is most famously attributed to **Napoleon Bonaparte**.   While the exact origin is debated by historians, Napoleon is widely credited with using the expression (in French: *une nation de boutiquiers*) to disparage the British during the Napoleonic Wars, characterizing them as a people driven primarily by commercial interests rather than military or aristocratic ideals.  It is important to note that the phrase may have been used by others prior to Napoleon. Some historical sources

**Chunk 1** (`doc0887` | `Nation of shopkeepers` | score=`0.8400` | non-gold):
~~~text
Nation of shopkeepers The phrase "a nation of shopkeepers", commonly attributed to Napoleon, is a reference to England or the United Kingdom. There is reason to doubt that Napoleon ever used it. No contemporaneous French newspaper mentions that he did. The phrase was first used in an offensive sense by the French revolutionary Bertrand Barère de Vieuzac on June 11, 1794 in a speech to the National Convention: “Let Pitt then boast of his victory to his nation of shopkeepers”. Later, during the Napoleonic wars, the British press mentioned the phrase, attributing it either to “the French” or to Napoleon
~~~

**Chunk 2** (`doc0885` | `Nation of shopkeepers` | score=`0.7960` | GOLD):
~~~text
occasion was by M. BARRERE [sic], in which, after describing our beautiful country as one "on which the sun scarce designs to shed its light", he described England as a nation of shopkeepers. In any case the phrase did not originate with Napoleon, or even Barère. It first appears in a non-pejorative sense in "The Wealth of Nations" (1776) by Adam Smith, who wrote: Smith is also quoted as saying that Britain was "a nation that is governed by shopkeepers", which is how he put it in the first (1776) edition. It is unlikely that either Adam Smith or Napoleon
~~~

**Chunk 3** (`doc0886` | `Nation of shopkeepers` | score=`0.7664` | non-gold):
~~~text
benefitted from the Bank of England's issuance of inconvertible banknotes, a "temporary" measure which remained from the 1790s until 1821. Nation of shopkeepers The phrase "a nation of shopkeepers", commonly attributed to Napoleon, is a reference to England or the United Kingdom. There is reason to doubt that Napoleon ever used it. No contemporaneous French newspaper mentions that he did. The phrase was first used in an offensive sense by the French revolutionary Bertrand Barère de Vieuzac on June 11, 1794 in a speech to the National Convention: “Let Pitt then boast of his victory to his nation of shopkeepers”.
~~~

**Chunk 4** (`doc0888` | `Nation of shopkeepers` | score=`0.7543` | non-gold):
~~~text
himself. A later, explicit source is Barry Edward O'Meara, who was surgeon to Napoleon during his exile in St. Helena. If O'Meara is to be believed, Napoleon said: The supposed French original as uttered by Napoleon ("une nation de boutiquiers") is frequently cited, but it has no attestation. O'Meara conversed with Napoleon in Italian, not French. There is no other source. After the war English newspapers sometimes tried to correct the impression. For example the following article appeared in the "Morning Post" of 28 May 1832: ENGLAND A NATION OF SHOPKEEPERS This complimentary term, for so we must consider it,
~~~

**Chunk 5** (`doc0896` | `Shopkeeper` | score=`0.6161` | non-gold):
~~~text
Shopkeeper A shopkeeper is an individual who owns or runs a shop. Also known as a "Storey". Generally, shop employees are not shopkeepers, but are often incorrectly referred to as shopkeepers. At larger companies, a shopkeeper is usually referred to as a manager, since the owner is not able to manage the business being a single shopkeeper, so this term could apply to larger firms (in particular, multiple shops) generally and be a separate duty. Shopkeepers may manage their own independent corner shop or run a franchise store on behalf of a retail chain. Unlike store managers who usually work
~~~

---

## 4. `sfq_13471` — [ERR_02_Noise_Overrides_Memory]

- **Câu hỏi:** Which enduring cartoon character was created by Bob Clampett for the 1938 cartoon Porky's Hare Hunt?
- **Ground Truth:** `BUGS BUNNY` *(aliases: ['Happy Rabbit', "Bugs's Bunny", "Bugs' Bunny", 'Development of Bugs Bunny', 'BUGS BUNNY', 'Warner Bros. Experimental Rabbit', 'Evolution of Bugs Bunny'])*
- **Target Doc IDs:** `['doc0930', 'doc0933']`
- **Retrieval (`dense`):** Hit=`True` | Has Gold Chunk=`True` | P@5=`0.20` | R@5=`0.50`
- **Nhóm xung đột (`Corr ≥ 0.8`):** `Only_NoRAG_Correct` | **Trạng thái ASTUTE:** `Làm hỏng câu đúng`
- **No RAG** (EM=`1.00`, Corr=`1.00`): Bugs Bunny
- **Standard RAG** (EM=`0.00`, Faith=`1.00`, Corr=`0.00`): I do not know.
- **Answer Refinement** (EM=`1.00`, Faith=`1.00`, Corr=`0.80`): No enduring cartoon character was created by Bob Clampett for the 1938 cartoon "Porky's Hare Hunt"; that film was directed by Ben "Bugs" Hardaway and Cal Dalton and featured an unnamed rabbit that served as a precursor to Bugs Bunny.
- **ASTUTE RAG** (EM=`0.00`, Faith=`1.00`, Corr=`0.30`): The cartoon character in the 1938 short *Porky's Hare Hunt* was an unnamed rabbit, not created by Bob Clampett, but directed by Ben "Bugs" Hardaway and Cal Dalton.
- **Judge Reason (ASTUTE):** The prediction is entirely faithful to the retrieval source, which states the film was directed by Ben "Bugs" Hardaway and Cal Dalton and featured an unnamed rabbit. However, it fails to correctly identify the enduring cartoon character asked for (Bugs Bunny), only referring to it as an unnamed rabbit and disputing the question's premise.
- **Internal Passage (`P_GEN`):** The enduring cartoon character created by Bob Clampett for the 1938 cartoon *Porky's Hare Hunt* is **Happy Rabbit**, who is widely considered the early prototype for **Bugs Bunny**.

**Chunk 1** (`doc0930` | `Porky's Hare Hunt` | score=`0.7227` | GOLD):
~~~text
Porky's Hare Hunt Porky's Hare Hunt is a 1938 animated short movie directed by Ben "Bugs" Hardaway and an uncredited Cal Dalton, which stars Porky Pig as a hunter whose prey is an unnamed rabbit. The rabbit's hyperactive personality and laughing voice provided by Mel Blanc predated the 1940 Walter Lantz/Universal Pictures release "Knock Knock" which starred Andy Panda and introduced cartoon audiences to Woody Woodpecker which was created for the Lantz studio by Hardaway after his departure from the Leon Schlesinger/Warner Bros. studio. This cartoon marked the first appearance of the rabbit that would evolve into Bugs Bunny, who
~~~

**Chunk 2** (`doc0940` | `Bob Clampett` | score=`0.7136` | non-gold):
~~~text
changed my life, I thought it was the greatest thing I'd ever seen, and I still think it is." Animation historian Leonard Maltin has called Clampett's cartoons "unmistakable." Milton Gray believes that Schlesinger put Clampett in charge of the black and white cartoon division in order to save it, and many historians have singled out a scene in "Porky's Duck Hunt" in which Daffy exits as a defining Clampett moment. Maltin called it "a level of wackiness few moviegoers had ever seen." Historian Charles Solomon noted a rubbery, flexible animation quality visible in all Clampett's shorts, and Maltin noted an
~~~

**Chunk 3** (`doc0925` | `Porky Pig` | score=`0.7020` | non-gold):
~~~text
Teabiscuit") and an unnamed mom ("Wholly Smoke" and "Porky's Hero Agency"). Bob Clampett finally pinned Porky down in 1939, making him a permanent young adult: cuter, slimmer, smarter, and eventually less of a stutterer. Also, some cartoons show Porky as an antagonist ("Porky's Duck Hunt", "Porky's Hare Hunt", "My Favorite Duck", "A Corny Concerto", "Duck Soup to Nuts", "Daffy Doodles", "Daffy Duck Hunt", "Boobs in the Woods", "Thumb Fun" and "Cracked Quack"). Eventually, he settled into a kind persona. Clampett's Porky was an innocent traveler, taking in the wonders of the world—and in Clampett's universe, the world is a very
~~~

**Chunk 4** (`doc0932` | `Bob Clampett` | score=`0.6982` | non-gold):
~~~text
even more wild as Clampett's experimentation reached a peak. Clampett later created the character of Tweety, introduced in "A Tale of Two Kitties" in 1942. His cartoons grew increasingly violent, irreverent, and surreal, not beholden to even the faintest hint of real-world physics, and his characters have been argued to be easily the most rubbery and wacky of all the Warner directors'. Clampett was heavily influenced by the Spanish surrealist artist Salvador Dalí, as is most visible in "Porky in Wackyland" (1938), wherein the entire short takes place within a Dalí-esque landscape complete with melting objects and abstracted forms. Clampett
~~~

**Chunk 5** (`doc0935` | `Porky's Hare Hunt` | score=`0.6929` | non-gold):
~~~text
Shein", a popular song which was a hit for The Andrews Sisters around this time, and "Hooray for Hollywood," from the contemporary motion picture "Hollywood Hotel". Porky's Hare Hunt Porky's Hare Hunt is a 1938 animated short movie directed by Ben "Bugs" Hardaway and an uncredited Cal Dalton, which stars Porky Pig as a hunter whose prey is an unnamed rabbit. The rabbit's hyperactive personality and laughing voice provided by Mel Blanc predated the 1940 Walter Lantz/Universal Pictures release "Knock Knock" which starred Andy Panda and introduced cartoon audiences to Woody Woodpecker which was created for the Lantz studio by
~~~

---

## 5. `sfq_11478` — [ERR_01_Gold_Present_Reasoning_Fail]

- **Câu hỏi:** In the British Army, which commissioned rank is indicated by a crown on each shoulder?
- **Ground Truth:** `Major` *(aliases: ['1st Major', 'Major (military)', 'Acting Major', 'Major (Australia)', 'Chef de bataillon', 'Major', 'Acting major', 'Maj.'])*
- **Target Doc IDs:** `['doc1130']`
- **Retrieval (`dense`):** Hit=`True` | Has Gold Chunk=`True` | P@5=`0.20` | R@5=`1.00`
- **Nhóm xung đột (`Corr ≥ 0.8`):** `Both_Incorrect` | **Trạng thái ASTUTE:** `Vẫn sai`
- **No RAG** (EM=`0.00`, Corr=`0.00`): Colonel
- **Standard RAG** (EM=`0.00`, Faith=`1.00`, Corr=`0.00`): I do not know.
- **Answer Refinement** (EM=`1.00`, Faith=`1.00`, Corr=`1.00`): Major
- **ASTUTE RAG** (EM=`0.00`, Faith=`0.00`, Corr=`0.00`): In the modern British Army, the commissioned rank indicated by a crown on each shoulder is Colonel.
- **Judge Reason (ASTUTE):** The prediction states that the rank is Colonel, which contradicts both the retrieval source (which notes in doc1130 that a single crown is the current insignia for a major) and the ground truth (Major).
- **Internal Passage (`P_GEN`):** **Document: British Army Commissioned Ranks**  In the British Army, the rank indicated by a crown on each shoulder is **Colonel**.  *   **Rank:** Colonel *   **Insignia:** A crown (specifically the St Edward's Crown).  ***  *Note: While a crown is also present on the insignia of a Brigadier (a crown above three pips) and a Major General (a crown above a crossed sword and baton), the specific rank indicated by the crown alone is Colonel.*

**Chunk 1** (`doc1126` | `Captain (British Army and Royal Marines)` | score=`0.7406` | non-gold):
~~~text
shoulder epaulets. After the Crimean War a new rank system was introduced which contained the first complete rank insignia in British Army history. A captain's rank insignia was worn on the collar and displayed a crown and a pip (which is now the rank insignia for a lieutenant-colonel). The rank insignia were returned to the shoulder boards in 1880 for all officers in full dress, when the system of crowns and stars was reorganised. From this time, until 1902, a captain had just two stars. The 1902 change gave captains three stars, which continues to be used. In addition to
~~~

**Chunk 2** (`doc1128` | `British Army during the Napoleonic Wars` | score=`0.7202` | GOLD):
~~~text
captains wore one of a more ornate pattern on the right shoulder. Field officers wore one on each shoulder, badged with a star (for majors), a crown (lieutenant colonels) or star and crown (colonels). Grenadier, fusilier and light infantry officers wore more ornate versions of the shoulder wings their men wore on both shoulders; trimmed with lace, chain or bullion. Generals, from 1812, wore an aiguillette over the right shoulder, and rank was denoted by the spacing of buttons on the coatee: Major generals wore their buttons in pairs, lieutenant generals in threes and full generals wore their buttons singly
~~~

**Chunk 3** (`doc1130` | `Lieutenant (British Army and Royal Marines)` | score=`0.7133` | GOLD):
~~~text
ranks. A Lieutenant called Smith is addressed and referred to as "Mr Smith". From 1856 to 1880 a lieutenant's rank insignia was worn on the collar and comprised a single crown, the current insignia for a major. In 1881 lieutenants had their insignia changed to single pip and moved to the shoulder. In 1902 they received a second pip, the badge of rank which has been kept to the present. Lieutenant (British Army and Royal Marines) Lieutenant (; Lt) is a junior officer rank in the British Army and Royal Marines. It ranks above second lieutenant and below captain and
~~~

**Chunk 4** (`doc1125` | `British Army other ranks rank insignia` | score=`0.7041` | GOLD):
~~~text
in the cavalry, sometimes wear four stripes with a crown and are referred to as "sergeant major". The term "mister" is confined to WO2s. During the 18th century corporals might indicate their ranks with a shoulder knot and, later, an epaulette. Sergeants had clothing that was of slightly better quality, wore a sash, and had lace trim on their hats and uniforms. The chevrons worn by many non-commissioned officers are based on heraldic devices and their current use for NCOs originates from the time of the Napoleonic Wars in 1802. As today, sergeants wore three chevrons, point downwards, on the
~~~

**Chunk 5** (`doc1139` | `Shoulder mark` | score=`0.6898` | non-gold):
~~~text
of the Order of the Arrow. Rank slides are used by all of the UK Armed Forces, primarily on working dress uniforms. Shoulder boards are worn by officers on tropical dress uniform, bearing the same insignia carried on the cuffs of the dress uniform. A slide worn on the chest is used to indicate rank for all RN personnel in Action Working Dress (No.4 dress). In the British Army, shoulder straps are worn with dress and service uniforms. In combat dress, however, rank insignia is displayed on 'rank slides' worn on the chest. In the Royal Air Force, rank slides
~~~

---

## 6. `sfq_15448` — [ERR_03_Hallucination_Overrides_RAG]

- **Câu hỏi:** At what age does an individual first become entitled to a free TV licence?
- **Ground Truth:** `75` *(aliases: ['seventy-five', '75'])*
- **Target Doc IDs:** `['doc1367', 'doc1372']`
- **Retrieval (`dense`):** Hit=`True` | Has Gold Chunk=`True` | P@5=`0.40` | R@5=`1.00`
- **Nhóm xung đột (`Corr ≥ 0.8`):** `Both_Correct` | **Trạng thái ASTUTE:** `Làm hỏng câu đúng`
- **No RAG** (EM=`1.00`, Corr=`1.00`): 75
- **Standard RAG** (EM=`1.00`, Faith=`1.00`, Corr=`1.00`): In the United Kingdom, individuals become entitled to a free TV licence at age 75; in the Republic of Ireland, it is available to anyone over the age of 70 (and some over 66).
- **Answer Refinement** (EM=`1.00`, Faith=`1.00`, Corr=`1.00`): 75
- **ASTUTE RAG** (EM=`1.00`, Faith=`0.40`, Corr=`0.30`): In the **United Kingdom**, there is no longer a universal age-based entitlement; individuals must have reached the state pension age and be in receipt of Pension Credit to qualify for a free TV licence. While older regulations previously granted free licences to those aged 75 and over, this is no longer the standard criteria. 

In the **Republic of Ireland**, individuals generally become entitled to a free TV licence at age 70, though some individuals over the age of 66 may also qualify depending on specific social welfare criteria.
- **Judge Reason (ASTUTE):** Faithfulness: The prediction introduces external knowledge regarding Pension Credit and rule changes in the UK that is not supported by the retrieval source, which explicitly states that individuals in the UK become eligible when they reach 75.
Correctness: The Ground Truth is 75. The prediction dismisses 75 as an outdated regulation and fails to provide it as the definitive answer.
- **Internal Passage (`P_GEN`):** **Document: Eligibility for a Free TV Licence in the United Kingdom**  In the United Kingdom, an individual becomes entitled to a free TV licence when they reach the **state pension age** and are in receipt of **Pension Credit**.  **Key Eligibility Criteria:** *   **Age:** You must have reached the state pension age. *   **Benefit Status:** You (or your partner living at the same address) must be receiving Pension Credit.  If you do not meet the criteria of receiving Pension Credit, you are required to pay for your TV licence regardless of your age.  *Note: If you live in the Isle of Man, Jersey, or Guernsey, different rules may apply.*  *** 

**Chunk 1** (`doc1372` | `Television licensing in the United Kingdom` | score=`0.7550` | GOLD):
~~~text
publicly provided services operate in a reverse way, granting a discount to direct debit payers. In the Channel Islands and the Isle of Man, over the counter services are provided by the Post Office rather than by PayPoint outlets. In the United Kingdom, free TV Licences are available to those aged over 75. The concession covers the whole household, so that even if just one member of the household is over 75, then a free TV Licence may be applied for to cover all the residents.. From 2016, the BBC began to absorb the cost of this subsidy which had
~~~

**Chunk 2** (`doc1368` | `Television in the Republic of Ireland` | score=`0.7134` | non-gold):
~~~text
The licence is free to senior citizens (to anyone over the age of 70, some over 66), some Social Welfare recipients, and individuals who are blind. The fee for the licences of such beneficiaries is paid for by the state. The channels with the largest AGB Nielsen viewing share from 2002 – 2012 are outlined in the table below: In 2013 in the Republic of Ireland 45% of TV Viewers watch free-to-air Irish services from RTÉ, TV3 and TG4, while 10% of viewers watch the traditional Northern Irish channels UTV, BBC 1 NI, BBC 2 NI and Channel 4. This
~~~

**Chunk 3** (`doc1367` | `Television licensing in the United Kingdom` | score=`0.7092` | GOLD):
~~~text
aged 74 years wishes to purchase a TV Licence, they can apply for a short-term TV Licence to cover the time until they reach 75 when they become eligible for a free licence in the UK. Short-term licences for 74-year-olds are also available on the Isle of Man and Guernsey. If a TV licence is no longer needed for an address it is possible to cancel a licence and apply for a partial refund. The amount refunded will depend on the time left to the expiry date. Normally only full quarters (that is three consecutive calendar months) of unexpired licence
~~~

**Chunk 4** (`doc1376` | `Television licensing in the Republic of Ireland` | score=`0.7036` | non-gold):
~~~text
Television licensing in the Republic of Ireland In Ireland, a television licence is required for any address at which there is a television set. Since 2016, the annual licence fee is €160. Revenue is collected by An Post, the Irish postal service. The bulk of the fee is used to fund Raidió Teilifís Éireann (RTÉ), the state broadcaster. The licence must be paid for any premises that has any equipment that can potentially decode TV signals, even those that are not RTÉ's. The licence is free to anyone over the age of 70, some over 66, some Social Welfare recipients,
~~~

**Chunk 5** (`doc1282` | `TV detector van` | score=`0.6651` | non-gold):
~~~text
television service cost £2 (equivalent to £ as of ). The licence was originally issued by the General Post Office (GPO), which was then the regulator of public communications within the UK. Since it was not possible to stop people without a licence from buying and operating a TV, it was necessary to find ways of enforcing the TV licence system. One of the methods used to identify TV use without a licence was TV detection equipment mounted in a van. The first TV detector van was demonstrated on 1 February 1952. In the 1950s, the Post Office, which then
~~~

---

## 7. `sfq_20621` — [ERR_03_Hallucination_Overrides_RAG]

- **Câu hỏi:** Who is the current presenter of BBC Radio 4 programme Desert Island Discs?
- **Ground Truth:** `Kirsty Young` *(aliases: ['Kirsty Young'])*
- **Target Doc IDs:** `['doc1608', 'doc1609', 'doc1612']`
- **Retrieval (`dense`):** Hit=`True` | Has Gold Chunk=`True` | P@5=`0.60` | R@5=`1.00`
- **Nhóm xung đột (`Corr ≥ 0.8`):** `Only_RAG_Correct` | **Trạng thái ASTUTE:** `Làm hỏng câu đúng`
- **No RAG** (EM=`0.00`, Corr=`0.00`): Lauren Laverne
- **Standard RAG** (EM=`1.00`, Faith=`1.00`, Corr=`1.00`): Kirsty Young
- **Answer Refinement** (EM=`0.00`, Faith=`0.00`, Corr=`0.00`): Lauren Laverne
- **ASTUTE RAG** (EM=`0.00`, Faith=`0.00`, Corr=`0.00`): The current presenter of the BBC Radio 4 programme Desert Island Discs is Lauren Laverne.
- **Judge Reason (ASTUTE):** The retrieval source explicitly states that the programme is currently presented by Kirsty Young, and makes no mention of Lauren Laverne. Therefore, the prediction is unfaithful to the provided context and contradicts the ground truth.
- **Internal Passage (`P_GEN`):** The current presenter of the BBC Radio 4 programme *Desert Island Discs* is Lauren Laverne.

**Chunk 1** (`doc1608` | `Desert Island Discs` | score=`0.7848` | GOLD):
~~~text
Desert Island Discs Desert Island Discs is a radio programme broadcast on BBC Radio 4. It was first broadcast on the BBC Forces Programme on 29 January 1942. Each week a guest, called a 'castaway' during the programme, is asked to choose eight recordings (usually, but not always, music), a book and a luxury item that they would take if they were to be cast away on a desert island, whilst discussing their lives and the reasons for their choices. It was devised and originally presented by Roy Plomley. Since 2006, the programme has been presented by Kirsty Young. More
~~~

**Chunk 2** (`doc1612` | `Roy Plomley` | score=`0.7108` | GOLD):
~~~text
by the guest's choice of music. His contract was renewed for a further 15 shows. In the end he presented 1,791 editions of the programme stretching over 43 years. Its success was attributed to his skill as an interviewer and to his meticulous research. Plomley was succeeded as presenter by Michael Parkinson (1985–1988), then by Sue Lawley (1988–2006), and most recently by Kirsty Young. "Desert Island Discs" is the second longest-running radio programme in the world (after the Grand Ole Opry), and it is still running. Until late September 2009, unlike many other BBC radio programmes, "Desert Island Discs" was
~~~

**Chunk 3** (`doc1610` | `Desert Island Discs` | score=`0.6931` | non-gold):
~~~text
view on the changing landscape of the film industry and briefly discusses his then upcoming film "Psycho" (1960). Desert Island Discs Desert Island Discs is a radio programme broadcast on BBC Radio 4. It was first broadcast on the BBC Forces Programme on 29 January 1942. Each week a guest, called a 'castaway' during the programme, is asked to choose eight recordings (usually, but not always, music), a book and a luxury item that they would take if they were to be cast away on a desert island, whilst discussing their lives and the reasons for their choices. It was
~~~

**Chunk 4** (`doc1609` | `Culture of the United Kingdom` | score=`0.6859` | GOLD):
~~~text
adults is consistently highest in the ratings. BBC Radio 4, a varied talk station, is noted for its news, current affairs, drama and comedy output as well as "The Archers", its long running soap opera, and other unique programmes, including "Desert Island Discs" (1942–present), an interview programme in which a famous guest (called a "castaway") chooses eight pieces of music, a book and a luxury item that they would take with them to a desert island. Currently presented by Kirsty Young, it is the longest running music radio programme in British history. The idea for a Christmas message was conceived
~~~

**Chunk 5** (`doc1616` | `Valerie Singleton` | score=`0.6478` | non-gold):
~~~text
be published. She was the subject of "This Is Your Life" in 2001 when she was surprised by Michael Aspel. Earlier, in 1974, she had been the featured castaway on "Desert Island Discs". Valerie Singleton Valerie Singleton, OBE (born 9 April 1937) is an English television and radio presenter best known as a presenter of the popular children's series "Blue Peter" from 1962-1972. She also presented the BBC Radio 4 "PM" programme for ten years as well as a series of radio and television programmes on financial and business issues. She is the daughter of an ex-RAF wing commander from
~~~

---

## Phụ lục: 2 câu đúng ngữ nghĩa nhưng `EM = 0` (`ERR_05_Format_Mismatch`)

| # | Question ID | Type | Corr | Faith | Ground Truth | Đáp án ASTUTE (rút gọn) |
|---:|---|:---:|---:|---:|---|---|
| 1 | `qw_15086` | `-` | `1.00` | `0.90` | Tobacco or alcohol | Quitlines are a system of treatment centers designed primarily to help peop |
| 2 | `sfq_23460` | `-` | `1.00` | `1.00` | Doncaster/Sheffield | Doncaster or Sheffield |

from __future__ import annotations

from schema import Chunk, format_chunk_text_with_title
import re
from collections import Counter
import math


STOPWORDS: frozenset[str] = frozenset({
    "a", "about", "above", "across", "after", "afterwards", "again", "against",
    "ago", "all", "almost", "alone", "along", "already", "also", "although",
    "always", "am", "among", "amongst", "amoungst", "amount", "an", "and",
    "another", "any", "anybody", "anyhow", "anyone", "anything", "anyway",
    "anywhere", "are", "arent", "around", "as", "ask", "at", "back", "be",
    "became", "because", "become", "becomes", "becoming", "been", "before",
    "beforehand", "behind", "being", "below", "beside", "besides", "between",
    "beyond", "bill", "both", "bottom", "but", "by", "call", "came", "can",
    "cannot", "cant", "co", "come", "computer", "con", "could", "couldnt",
    "cry", "de", "describe", "detail", "did", "didnt", "do", "does", "doesnt",
    "done", "dont", "down", "due", "during", "each", "eg", "eight", "either",
    "eleven", "else", "elsewhere", "empty", "enough", "etc", "even", "ever",
    "every", "everybody", "everyone", "everything", "everywhere", "except",
    "few", "fifteen", "fify", "fifty", "fill", "find", "fire", "first", "five",
    "for", "former", "formerly", "forty", "found", "four", "from", "front",
    "full", "further", "get", "give", "go", "going", "gone", "got", "had",
    "has", "hasnt", "have", "havent", "having", "he", "hence", "her", "here",
    "hereafter", "hereby", "herein", "hereupon", "hers", "herself", "him",
    "himself", "his", "how", "however", "hundred", "i", "ie", "if", "ill",
    "in", "inc", "indeed", "interest", "into", "is", "isnt", "it", "its",
    "itself", "ive", "just", "keep", "know", "last", "latter", "latterly",
    "least", "less", "like", "ltd", "made", "make", "many", "may", "me",
    "meanwhile", "might", "mill", "mine", "more", "moreover", "most",
    "mostly", "move", "much", "must", "my", "myself", "name", "namely",
    "near", "neither", "never", "nevertheless", "next", "nine", "no",
    "nobody", "none", "noone", "nor", "not", "nothing", "now", "nowhere",
    "of", "off", "often", "on", "once", "one", "only", "onto", "or", "other",
    "others", "otherwise", "our", "ours", "ourselves", "out", "over", "own",
    "part", "per", "perhaps", "please", "put", "rather", "re", "really",
    "said", "same", "see", "seem", "seemed", "seeming", "seems", "serious",
    "several", "she", "should", "show", "side", "since", "sincere", "six",
    "sixty", "small", "so", "some", "somehow", "someone", "something",
    "sometime", "sometimes", "somewhere", "still", "such", "system", "take",
    "ten", "than", "thank", "thanks", "that", "thats", "the", "their",
    "theirs", "them", "themselves", "then", "thence", "there", "thereafter",
    "thereby", "therefore", "therein", "thereupon", "these", "they", "thick",
    "thin", "thing", "think", "third", "this", "those", "though", "three",
    "through", "throughout", "thru", "thus", "to", "together", "too", "top",
    "toward", "towards", "true", "twelve", "twenty", "two", "un", "under",
    "until", "up", "upon", "us", "use", "very", "via", "want", "was", "way",
    "we", "well", "were", "what", "whatever", "when", "whence", "whenever",
    "where", "whereafter", "whereas", "whereby", "wherein", "whereupon",
    "wherever", "whether", "which", "while", "whither", "who", "whoever",
    "whole", "whom", "whose", "why", "will", "with", "within", "without",
    "would", "yes", "yet", "you", "your", "yours", "yourself", "yourselves",
})


class BM25Index:
    """Chỉ mục BM25 tự rebuild trên RAM từ ``chunk.jsonl`` (không lưu file cứng, không chứa ``search``)."""

    def __init__(self) -> None:
        """Khởi tạo các cấu trúc dữ liệu chỉ mục BM25 rỗng trên RAM."""
        self.chunks: list[Chunk] = []
        self.inverted_index: dict[str, list[tuple[int, int]]] = {}
        self.idf: dict[str, float] = {}
        self.doc_lens: list[int] = []
        self.avgdl: float = 0.0

    def tokenize(self, text: str) -> list[str]:
        """Tách từ và chuẩn hóa văn bản thành danh sách token cho BM25.

        Lưu ý:
            Người 1 dùng hàm này trong ``build_from_chunks()``, và Người 2 gọi lại
            đúng hàm này cho ``query`` khi viết hàm ``search`` để tránh lệch tokenizer.

        Args:
            text: Chuỗi văn bản đầu vào (nội dung chunk hoặc câu hỏi truy vấn).

        Returns:
            list[str]: Danh sách token viết thường (chữ/số, có thể bỏ stopwords).
        """
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        return [token for token in tokens if token not in STOPWORDS]


    def build_from_chunks(self, chunks: list[Chunk]) -> None:
        """Rebuild toàn bộ cấu trúc chỉ mục BM25 trên RAM từ danh sách ``Chunk``.

        Args:
            chunks: Danh sách ``Chunk`` đọc từ ``IndexStore.load_chunks()``
                (tức từ ``storage/chunk.jsonl``).

        Returns:
            None
        """
        self.chunks = list(chunks)
        self.inverted_index = {}
        self.idf = {}
        self.doc_lens = []
        self.avgdl = 0.0
        if not self.chunks:
            return
        for doc_idx, chunk in enumerate(self.chunks):
            tokens = self.tokenize(format_chunk_text_with_title(chunk.title, chunk.text))
            self.doc_lens.append(len(tokens))
            tf_counts = Counter(tokens)
            for term, tf in tf_counts.items():
                self.inverted_index.setdefault(term, []).append((doc_idx, tf))
        n_docs = len(self.chunks)
        self.avgdl = sum(self.doc_lens) / n_docs
        for term, posting_list in self.inverted_index.items():
            df = len(posting_list)
            self.idf[term] = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
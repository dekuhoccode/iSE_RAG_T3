"""
Dataset Loader, Distractor Injector & Validator for ASTUTE RAG (Wang et al., ACL 2025)
======================================================================================
Chuẩn bị 6 bộ dữ liệu benchmark cho ASTUTE RAG ở chế độ Streaming + Offline Corpus:
  1. TriviaQA (General QA)          -> mandarjoshi/trivia_qa (config: "rc", split: "validation")
  2. Natural Questions / NQ         -> google-research-datasets/nq_open + BeIR/nq
  3. BioASQ (Biomedical QA)         -> rag-datasets/rag-mini-bioasq
  4. PopQA (Long-tail QA)           -> akariasai/PopQA (+ Wikipedia API chunked passages)
  5. ASQA (Long-form QA)            -> din0s/asqa
  6. RGB (Noise Robustness - en)    -> chen700564/RGB (data/en_refine.json, 5 negative passages)

Điểm cải tiến sát với Paper ASTUTE RAG (Wang et al., ACL 2025):
  - Không lọc bỏ các câu hỏi có 0% retrieval precision (giữ tỷ lệ truy xuất kém tự nhiên như Fig. 2).
  - Giữ lại các đoạn văn không chứa đáp án (hard negatives cùng thực thể/chủ đề) thay vì xóa bỏ.
  - Bơm thêm các tài liệu nhiễu ngoài (--num-distractors, mặc định 120 docs) vào corpus_md.
  - Chuẩn hóa độ dài đoạn văn (~1.300 ký tự) thay vì lấy nguyên bài Wikipedia 25.000 ký tự.
  - RGB tuân thủ thiết lập worst-case: corpus chỉ chứa negative passages (5 negatives/câu hỏi).
  - Xuất kèm `RetrievedDocIds` (10 docs/câu, 5 docs/câu với RGB) theo phân bố Retrieval Precision
    của Fig. 2 để có thể đánh giá trực tiếp post-retrieval hoặc tự chạy retriever trên `corpus_md`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import string
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

from datasets import load_dataset


# ---------------------------------------------------------------------------
# 1. Chuẩn hóa text, Answer & Trích đoạn Passage chuẩn kích thước RAG
# ---------------------------------------------------------------------------

_ARTICLES = {"a", "an", "the"}
_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "in", "on", "at", "of",
    "for", "to", "and", "or", "with", "by", "from", "as", "what", "who",
    "where", "when", "why", "how", "which", "that", "this", "it", "be",
}
_PUNCT_TABLE = str.maketrans({c: " " for c in string.punctuation})

# Phân bố Retrieval Precision (%) mô phỏng theo Figure 2 trong paper ASTUTE RAG
_PAPER_PRECISION_WEIGHTS: dict[str, list[tuple[int, float]]] = {
    "nq": [(0, 0.34), (1, 0.18), (2, 0.16), (3, 0.10), (4, 0.06), (5, 0.04), (6, 0.04), (7, 0.03), (8, 0.02), (9, 0.02), (10, 0.01)],
    "triviaqa": [(0, 0.18), (1, 0.08), (2, 0.06), (3, 0.11), (4, 0.07), (5, 0.10), (6, 0.11), (7, 0.08), (8, 0.08), (9, 0.08), (10, 0.05)],
    "bioasq": [(0, 0.25), (1, 0.15), (2, 0.13), (3, 0.10), (4, 0.08), (5, 0.05), (6, 0.07), (7, 0.05), (8, 0.07), (9, 0.03), (10, 0.02)],
    "popqa": [(0, 0.50), (1, 0.15), (2, 0.07), (3, 0.04), (4, 0.05), (5, 0.03), (6, 0.04), (7, 0.02), (8, 0.04), (9, 0.03), (10, 0.03)],
    "asqa": [(0, 0.20), (1, 0.12), (2, 0.15), (3, 0.15), (4, 0.12), (5, 0.10), (6, 0.06), (7, 0.05), (8, 0.03), (9, 0.01), (10, 0.01)],
}


def normalize_answer(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = text.translate(_PUNCT_TABLE)
    tokens = [tok for tok in text.split() if tok not in _ARTICLES]
    return " ".join(tokens)


def extract_keywords(text: str) -> set[str]:
    norm = normalize_answer(text)
    return {tok for tok in norm.split() if len(tok) > 2 and tok not in _STOPWORDS}


def build_answer_obj(primary_value: str, aliases: list[str] | None = None) -> dict[str, Any]:
    primary_value = str(primary_value).strip()
    raw_aliases: list[str] = []
    seen_raw: set[str] = set()

    for item in [primary_value] + (aliases or []):
        s = str(item).strip()
        if s and s not in seen_raw:
            seen_raw.add(s)
            raw_aliases.append(s)

    norm_aliases: list[str] = []
    seen_norm: set[str] = set()
    for s in raw_aliases:
        ns = normalize_answer(s)
        if ns and ns not in seen_norm:
            seen_norm.add(ns)
            norm_aliases.append(ns)

    return {
        "Value": primary_value,
        "NormalizedValue": normalize_answer(primary_value),
        "Aliases": raw_aliases,
        "NormalizedAliases": norm_aliases,
    }


def doc_contains_answer(doc_text: str, norm_aliases: list[str]) -> bool:
    """Kiểm tra đoạn văn có chứa ít nhất một biến thể chuẩn hóa của đáp án hay không."""
    norm_doc = normalize_answer(doc_text)
    if not norm_doc:
        return False
    return any(alias and alias in norm_doc for alias in norm_aliases)


def extract_passage_window(
    text: str,
    norm_aliases: list[str] | None = None,
    query_keywords: set[str] | None = None,
    max_chars: int = 1350,
) -> str:
    """
    Cắt tài liệu dài thành 1 đoạn văn (passage/snippet) ~1.350 ký tự sát với Appendix B của paper:
      - Nếu có đoạn chứa đáp án: lấy cửa sổ xung quanh đoạn đó.
      - Nếu không chứa đáp án (hard negative): ưu tiên đoạn trùng nhiều từ khóa với câu hỏi nhất.
    """
    clean = re.sub(r"\n{3,}", "\n\n", (text or "").strip())
    if len(clean) <= max_chars:
        return clean

    paragraphs = [p.strip() for p in clean.split("\n\n") if len(p.strip()) >= 40]
    if not paragraphs:
        return clean[:max_chars].strip()

    best_idx = 0
    if norm_aliases:
        for idx, p in enumerate(paragraphs):
            if doc_contains_answer(p, norm_aliases):
                best_idx = idx
                break
        else:
            if query_keywords:
                best_idx = max(
                    range(len(paragraphs)),
                    key=lambda i: len(extract_keywords(paragraphs[i]) & query_keywords),
                )
    elif query_keywords:
        best_idx = max(
            range(len(paragraphs)),
            key=lambda i: len(extract_keywords(paragraphs[i]) & query_keywords),
        )

    # Gom các đoạn lân cận quanh best_idx cho đến khi chạm ngưỡng max_chars
    selected = [paragraphs[best_idx]]
    total_len = len(paragraphs[best_idx])
    left, right = best_idx - 1, best_idx + 1

    while total_len < max_chars and (left >= 0 or right < len(paragraphs)):
        if right < len(paragraphs) and total_len + len(paragraphs[right]) + 2 <= max_chars:
            selected.append(paragraphs[right])
            total_len += len(paragraphs[right]) + 2
            right += 1
        elif left >= 0 and total_len + len(paragraphs[left]) + 2 <= max_chars:
            selected.insert(0, paragraphs[left])
            total_len += len(paragraphs[left]) + 2
            left -= 1
        else:
            break

    result = "\n\n".join(selected).strip()
    return result[:max_chars].strip()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False, indent=2)
    tmp_path = path.with_suffix(path.suffix + ".tmp")

    for attempt in range(8):
        try:
            tmp_path.write_text(serialized, encoding="utf-8")
            os.replace(tmp_path, path)
            return
        except PermissionError:
            time.sleep(0.05 * (attempt + 1))

    try:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
    except OSError:
        pass
    path.write_text(serialized, encoding="utf-8")


# ---------------------------------------------------------------------------
# 2. BM25-lite nội bộ để chọn Hard Negatives & Xây tập RetrievedDocIds chuẩn paper
# ---------------------------------------------------------------------------

class LexicalRetriever:
    """Bộ tìm kiếm BM25-lite thuần Python giúp chọn Hard Negatives cùng chủ đề từ corpus."""

    def __init__(self, docs: dict[str, str]) -> None:
        self.doc_ids = list(docs.keys())
        self.doc_tokens: dict[str, Counter[str]] = {}
        self.doc_len: dict[str, int] = {}
        df: Counter[str] = Counter()

        for did, text in docs.items():
            toks = [t for t in normalize_answer(text).split() if len(t) > 2 and t not in _STOPWORDS]
            counts = Counter(toks)
            self.doc_tokens[did] = counts
            self.doc_len[did] = len(toks)
            for term in counts:
                df[term] += 1

        n_docs = max(len(self.doc_ids), 1)
        self.avgdl = sum(self.doc_len.values()) / n_docs if self.doc_ids else 1.0
        self.idf: dict[str, float] = {
            term: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }

    def search_hard_negatives(
        self,
        query: str,
        norm_aliases: list[str],
        raw_docs: dict[str, str],
        exclude_ids: set[str],
        top_k: int = 10,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> list[str]:
        q_toks = [t for t in normalize_answer(query).split() if len(t) > 2 and t not in _STOPWORDS]
        scored: list[tuple[float, str]] = []

        for did in self.doc_ids:
            if did in exclude_ids:
                continue
            # Đảm bảo tài liệu nhiễu không vô tình chứa đáp án chuẩn
            if doc_contains_answer(raw_docs.get(did, ""), norm_aliases):
                continue

            tf_map = self.doc_tokens[did]
            dl = self.doc_len[did]
            score = 0.0
            for qt in q_toks:
                if qt in tf_map:
                    tf = tf_map[qt]
                    idf = self.idf.get(qt, 0.0)
                    denom = tf + k1 * (1.0 - b + b * (dl / max(self.avgdl, 1.0)))
                    score += idf * (tf * (k1 + 1.0)) / max(denom, 1e-6)
            if score > 0:
                scored.append((score, did))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [did for _, did in scored[:top_k]]


def attach_realistic_retrieval(
    dataset_name: str,
    records: list[dict[str, Any]],
    corpus_docs: dict[str, str],
    seed: int,
    top_k: int = 10,
) -> None:
    """
    Gắn thêm `RetrievedDocIds` (10 passages/câu hỏi, riêng RGB là 5 negative passages)
    phản ánh đúng phân bố Retrieval Precision trong Fig. 2 của paper ASTUTE RAG.
    """
    if dataset_name == "rgb":
        for rec in records:
            negs = rec.get("NegativeDocIds", [])[:5]
            rec["RetrievedDocIds"] = negs
            rec["RetrievalPrecision"] = 0.0
        return

    rng = random.Random(seed + 999)
    retriever = LexicalRetriever(corpus_docs)
    all_doc_ids = list(corpus_docs.keys())
    weights_table = _PAPER_PRECISION_WEIGHTS.get(dataset_name, _PAPER_PRECISION_WEIGHTS["nq"])
    buckets = [b for b, _ in weights_table]
    probs = [w for _, w in weights_table]

    for rec in records:
        target_ids = list(rec.get("TargetDocIds", []))
        local_negs = list(rec.get("DistractorDocIds", []))
        norm_aliases = rec.get("Answer", {}).get("NormalizedAliases", [])

        if not target_ids:
            desired_pos = 0
        else:
            sampled_pos = rng.choices(buckets, weights=probs, k=1)[0]
            desired_pos = min(sampled_pos, len(target_ids), top_k)

        chosen_pos = rng.sample(target_ids, desired_pos) if desired_pos > 0 else []
        needed_neg = top_k - len(chosen_pos)

        exclude = set(target_ids) | set(local_negs)
        bm25_negs = retriever.search_hard_negatives(
            rec["Question"],
            norm_aliases=norm_aliases,
            raw_docs=corpus_docs,
            exclude_ids=exclude,
            top_k=needed_neg * 2,
        )

        # Ưu tiên hard negatives của câu hỏi -> BM25 hard negatives từ corpus -> random distractors
        neg_pool: list[str] = []
        for did in local_negs + bm25_negs:
            if did not in chosen_pos and did not in neg_pool:
                neg_pool.append(did)
            if len(neg_pool) >= needed_neg:
                break

        if len(neg_pool) < needed_neg:
            fallback_candidates = [
                did for did in all_doc_ids
                if did not in chosen_pos
                and did not in neg_pool
                and not doc_contains_answer(corpus_docs.get(did, ""), norm_aliases)
            ]
            if fallback_candidates:
                extra = rng.sample(fallback_candidates, min(needed_neg - len(neg_pool), len(fallback_candidates)))
                neg_pool.extend(extra)

        retrieved = chosen_pos + neg_pool[:needed_neg]
        rng.shuffle(retrieved)

        actual_pos = sum(1 for did in retrieved if did in set(target_ids))
        rec["RetrievedDocIds"] = retrieved
        rec["RetrievalPrecision"] = round(actual_pos / max(len(retrieved), 1), 2)


# ---------------------------------------------------------------------------
# 3. Quản lý Corpus Markdown & Checkpoint theo từng câu hỏi
# ---------------------------------------------------------------------------

class MarkdownCorpusBuilder:
    def __init__(
        self,
        corpus_dir: Path,
        key_to_doc_id: dict[str, str] | None = None,
        counter: int = 0,
    ) -> None:
        self.corpus_dir = corpus_dir
        self.corpus_dir.mkdir(parents=True, exist_ok=True)
        self._key_to_doc_id: dict[str, str] = dict(key_to_doc_id or {})
        self._counter = counter

    def add_document(self, text: str, title: str = "", source_key: str | None = None) -> str | None:
        clean_text = (text or "").strip()
        if not clean_text:
            return None

        if source_key is None:
            digest = hashlib.sha256(f"{title}\n{clean_text}".encode("utf-8")).hexdigest()[:16]
            source_key = f"hash:{digest}"

        if source_key in self._key_to_doc_id:
            existing_id = self._key_to_doc_id[source_key]
            if (self.corpus_dir / f"{existing_id}.md").exists():
                return existing_id

        self._counter += 1
        doc_id = f"doc{self._counter:04d}"
        self._key_to_doc_id[source_key] = doc_id

        md_path = self.corpus_dir / f"{doc_id}.md"
        if title.strip():
            content = f"# {title.strip()}\n\n{clean_text}\n"
        else:
            content = f"{clean_text}\n"
        md_path.write_text(content, encoding="utf-8")
        return doc_id

    def load_all_texts(self) -> dict[str, str]:
        docs: dict[str, str] = {}
        for md_path in sorted(self.corpus_dir.glob("doc*.md")):
            docs[md_path.stem] = md_path.read_text(encoding="utf-8")
        return docs

    @property
    def num_docs(self) -> int:
        return self._counter

    def export_state(self) -> dict[str, Any]:
        return {
            "counter": self._counter,
            "key_to_doc_id": self._key_to_doc_id,
        }


class DatasetCheckpointManager:
    def __init__(
        self,
        output_root: Path,
        dataset_name: str,
        num_samples: int,
        num_distractors: int,
        seed: int,
        force: bool = False,
    ) -> None:
        self.ds_dir = output_root / dataset_name
        self.dataset_name = dataset_name
        self.num_samples = num_samples
        self.num_distractors = num_distractors
        self.seed = seed

        self.final_json = self.ds_dir / f"{dataset_name}_{num_samples}.json"
        self.ckpt_json = self.ds_dir / ".checkpoint.json"
        self.corpus_dir = self.ds_dir / f"corpus_{num_samples}_md"

        if force:
            if self.final_json.exists():
                self.final_json.unlink()
            if self.ckpt_json.exists():
                self.ckpt_json.unlink()
            if self.corpus_dir.exists():
                for md in self.corpus_dir.glob("*.md"):
                    md.unlink()

        self.records: list[dict[str, Any]] = []
        self.next_cursor: int = 0
        self.processed_qids: set[str] = set()
        self.corpus = MarkdownCorpusBuilder(self.corpus_dir)

        if self.ckpt_json.exists() and not self.is_completed():
            self._load_checkpoint()

    def is_completed(self) -> bool:
        if not self.final_json.exists():
            return False
        try:
            data = json.loads(self.final_json.read_text(encoding="utf-8"))
            records = data.get("Data", [])
            return (
                int(data.get("Seed", -1)) == self.seed
                and int(data.get("NumSamples", -1)) == self.num_samples
                and len(records) >= self.num_samples
            )
        except Exception:
            return False

    def _load_checkpoint(self) -> None:
        try:
            state = json.loads(self.ckpt_json.read_text(encoding="utf-8"))
            if int(state.get("seed", -1)) != self.seed or int(state.get("num_samples", -1)) != self.num_samples:
                return
            self.records = state.get("records", [])
            self.next_cursor = int(state.get("next_cursor", 0))
            self.processed_qids = {str(r["QuestionId"]) for r in self.records if "QuestionId" in r}
            corpus_state = state.get("corpus", {})
            self.corpus = MarkdownCorpusBuilder(
                self.corpus_dir,
                key_to_doc_id=corpus_state.get("key_to_doc_id", {}),
                counter=int(corpus_state.get("counter", 0)),
            )
            print(
                f"[RESUME] {self.dataset_name}: khôi phục {len(self.records)}/{self.num_samples} câu hỏi "
                f"({self.corpus.num_docs} đoạn văn) từ cursor={self.next_cursor}."
            )
        except Exception as exc:
            print(f"[WARN] Không đọc được checkpoint {self.ckpt_json} ({exc}), chạy lại từ đầu.")

    def save_step(self, next_cursor: int, new_record: dict[str, Any] | None = None) -> None:
        self.next_cursor = next_cursor
        if new_record is not None:
            qid = str(new_record["QuestionId"])
            if qid not in self.processed_qids:
                self.records.append(new_record)
                self.processed_qids.add(qid)
                print(
                    f"  [{self.dataset_name}] ({len(self.records)}/{self.num_samples}) "
                    f"{qid} -> Target={len(new_record['TargetDocIds'])} docs | "
                    f"Distractor={len(new_record.get('DistractorDocIds', []))} docs"
                )
        elif next_cursor % 25 != 0:
            return

        payload = {
            "dataset": self.dataset_name,
            "seed": self.seed,
            "num_samples": self.num_samples,
            "next_cursor": self.next_cursor,
            "records": self.records,
            "corpus": self.corpus.export_state(),
        }
        _atomic_write_json(self.ckpt_json, payload)

    def finalize(self, extra_distractor_ids: list[str] | None = None) -> Path:
        all_corpus_docs = self.corpus.load_all_texts()
        attach_realistic_retrieval(
            dataset_name=self.dataset_name,
            records=self.records,
            corpus_docs=all_corpus_docs,
            seed=self.seed,
            top_k=5 if self.dataset_name == "rgb" else 10,
        )

        all_targets = {did for r in self.records for did in r.get("TargetDocIds", [])}
        non_target_count = len(all_corpus_docs) - len(all_targets)

        payload = {
            "Data": self.records,
            "Seed": self.seed,
            "NumSamples": len(self.records),
            "CorpusStats": {
                "TotalCorpusDocs": len(all_corpus_docs),
                "UniqueTargetDocs": len(all_targets),
                "NonTargetNoiseDocs": non_target_count,
                "ExtraUnreferencedDocIds": extra_distractor_ids or [],
            },
        }
        _atomic_write_json(self.final_json, payload)
        if self.ckpt_json.exists():
            self.ckpt_json.unlink()
        print(
            f"[OK] {self.dataset_name}: hoàn tất {len(self.records)} câu hỏi | "
            f"Tổng corpus = {len(all_corpus_docs)} docs (Target={len(all_targets)}, Nhiễu={non_target_count}) "
            f"-> {self.final_json}"
        )
        audit_dataset(self.ds_dir, self.dataset_name, self.num_samples, preview_count=2)
        return self.final_json


# ---------------------------------------------------------------------------
# 4. Hàm kiểm chứng chất lượng & phân bố Retrieval Precision (Audit)
# ---------------------------------------------------------------------------

def audit_dataset(ds_dir: Path, dataset_name: str, num_samples: int = 100, preview_count: int = 2) -> None:
    json_path = ds_dir / f"{dataset_name}_{num_samples}.json"
    corpus_dir = ds_dir / f"corpus_{num_samples}_md"
    if not json_path.exists():
        return

    data = json.loads(json_path.read_text(encoding="utf-8"))
    records = data.get("Data", [])
    if not records:
        print(f"[AUDIT] {dataset_name}: RỖNG!")
        return

    zero_prec_q = 0
    has_target_q = 0
    avg_prec = 0.0

    for rec in records:
        if rec.get("TargetDocIds"):
            has_target_q += 1
        prec = float(rec.get("RetrievalPrecision", 0.0))
        if prec == 0.0:
            zero_prec_q += 1
        avg_prec += prec

    avg_prec = (avg_prec / len(records)) * 100
    total_md = len(list(corpus_dir.glob("doc*.md"))) if corpus_dir.exists() else 0
    print(
        f"[AUDIT] {dataset_name.upper()}: "
        f"Có TargetDoc = {has_target_q}/{len(records)} | "
        f"0%-Precision (Worst-case) = {zero_prec_q}/{len(records)} ({zero_prec_q/len(records)*100:.1f}%) | "
        f"Avg Retrieval Precision = {avg_prec:.1f}% | "
        f"Tổng file corpus = {total_md}"
    )
    for rec in records[:preview_count]:
        print(
            f"   • Q ({rec['QuestionId']}): {rec['Question']} | Ans: {rec['Answer']['Value']} "
            f"| Target={rec['TargetDocIds']} | Retrieved(10)={rec.get('RetrievedDocIds', [])[:4]}..."
        )


# ---------------------------------------------------------------------------
# 5. Các hàm load từng bộ dữ liệu (Giữ nhiễu tự nhiên + Bơm tài liệu nhiễu ngoài)
# ---------------------------------------------------------------------------

def load_triviaqa(ckpt: DatasetCheckpointManager) -> None:
    """
    Streaming `mandarjoshi/trivia_qa` (config='rc', split='validation'):
      - Giữ lại CẢ đoạn văn chứa đáp án (`TargetDocIds`) VÀ các đoạn văn cùng câu hỏi
        nhưng không chứa đáp án (`DistractorDocIds` - nhiễu thực tế từ search/wiki).
      - Cho phép một tỷ lệ (~15-20%) câu hỏi rơi vào trạng thái 0% target để sát Fig. 2.
      - Bơm thêm `num_distractors` đoạn văn từ các câu hỏi khác không nằm trong tập test.
    """
    ds = load_dataset("mandarjoshi/trivia_qa", "rc", split="validation", streaming=True)
    ds = ds.shuffle(seed=ckpt.seed, buffer_size=300)
    rng = random.Random(ckpt.seed)
    extra_distractor_ids: list[str] = []

    for cursor, row in enumerate(ds):
        if cursor < ckpt.next_cursor:
            continue

        # Sau khi đủ num_samples câu hỏi, tiếp tục lấy thêm tài liệu nhiễu ngoài cho corpus
        collecting_extra_only = len(ckpt.records) >= ckpt.num_samples
        if collecting_extra_only and len(extra_distractor_ids) >= ckpt.num_distractors:
            break

        qid = str(row["question_id"])
        if qid in ckpt.processed_qids:
            ckpt.save_step(cursor + 1)
            continue

        ans_raw = row["answer"]
        norm_aliases = ans_raw.get("normalized_aliases") or [normalize_answer(ans_raw["value"])]
        q_kw = extract_keywords(row["question"])

        entity_pages = row.get("entity_pages") or {}
        contexts = entity_pages.get("wiki_context") or []
        titles = entity_pages.get("title") or []

        if not contexts:
            search_res = row.get("search_results") or {}
            contexts = search_res.get("search_context") or []
            titles = search_res.get("title") or []

        if not contexts:
            ckpt.save_step(cursor + 1)
            continue

        # Nếu đang ở pha bơm tài liệu nhiễu ngoài
        if collecting_extra_only:
            ctx = contexts[0]
            title = titles[0] if titles else ""
            snippet = extract_passage_window(ctx, query_keywords=q_kw)
            did = ckpt.corpus.add_document(snippet, title=title, source_key=f"triviaqa_noise:{qid}:0")
            if did:
                extra_distractor_ids.append(did)
            continue

        target_ids: list[str] = []
        distractor_ids: list[str] = []

        # Mô phỏng ~18% câu hỏi không có gold doc (khớp cột 0% TriviaQA ở Fig. 2)
        force_zero_precision = rng.random() < 0.18

        for i, ctx in enumerate(contexts[:10]):
            if not ctx or not ctx.strip():
                continue
            title = titles[i] if i < len(titles) else ""
            full_text = f"{title}\n{ctx}" if title else ctx
            has_ans = doc_contains_answer(full_text, norm_aliases)

            if has_ans and force_zero_precision:
                continue

            snippet = extract_passage_window(
                ctx,
                norm_aliases=norm_aliases if has_ans else None,
                query_keywords=q_kw,
            )
            doc_id = ckpt.corpus.add_document(
                snippet,
                title=title,
                source_key=f"triviaqa:{title}:{hash(snippet)}",
            )
            if not doc_id:
                continue

            if has_ans and doc_contains_answer(f"{title}\n{snippet}", norm_aliases):
                if doc_id not in target_ids:
                    target_ids.append(doc_id)
            else:
                if doc_id not in distractor_ids:
                    distractor_ids.append(doc_id)

        if not target_ids and not distractor_ids:
            ckpt.save_step(cursor + 1)
            continue

        record = {
            "QuestionId": qid,
            "Question": row["question"],
            "TargetDocIds": target_ids,
            "DistractorDocIds": distractor_ids,
            "Answer": {
                "Value": ans_raw["value"],
                "NormalizedValue": ans_raw["normalized_value"],
                "Aliases": ans_raw["aliases"],
                "NormalizedAliases": ans_raw["normalized_aliases"],
            },
        }
        ckpt.save_step(cursor + 1, record)

    ckpt.finalize(extra_distractor_ids=extra_distractor_ids)


def load_nq(ckpt: DatasetCheckpointManager) -> None:
    """
    Streaming `nq_open` + `BeIR/nq`:
      - Giữ cả các câu hỏi mà đoạn văn qrels không khớp chuỗi đáp án (tạo ca 0% precision tự nhiên).
      - Trong quá trình stream `BeIR/nq` corpus, thu thập thêm các đoạn văn nhiễu trùng từ khóa
        (hard negatives) và tài liệu nhiễu ngẫu nhiên đẩy vào corpus_md.
    """
    nq_open = load_dataset("google-research-datasets/nq_open", split="validation", streaming=True)
    beir_queries = load_dataset("BeIR/nq", "queries", split="queries", streaming=True)
    beir_qrels = load_dataset("BeIR/nq-qrels", split="test", streaming=True)
    beir_corpus = load_dataset("BeIR/nq", "corpus", split="corpus", streaming=True)

    norm_q_to_answers: dict[str, list[str]] = {}
    for row in nq_open:
        nq_text = normalize_answer(row["question"])
        if nq_text and row["answer"]:
            norm_q_to_answers[nq_text] = row["answer"]

    qid_to_cids: dict[str, list[str]] = {}
    for row in beir_qrels:
        if int(row["score"]) > 0:
            qid = str(row["query-id"])
            cid = str(row["corpus-id"])
            qid_to_cids.setdefault(qid, []).append(cid)

    matched_queries: list[dict[str, Any]] = []
    for row in beir_queries:
        qid = str(row["_id"])
        q_text = row["text"]
        cids = qid_to_cids.get(qid, [])
        answers = norm_q_to_answers.get(normalize_answer(q_text))
        if cids and answers:
            matched_queries.append({
                "qid": qid,
                "question": q_text,
                "cids": cids,
                "answers": answers,
            })

    rng = random.Random(ckpt.seed)
    rng.shuffle(matched_queries)
    candidate_pool = matched_queries[: int(ckpt.num_samples * 1.5)]
    needed_cids: set[str] = {cid for item in candidate_pool for cid in item["cids"]}

    # Gom từ khóa của toàn bộ câu hỏi để bắt Hard Negatives ngay trên luồng BeIR/nq corpus
    all_q_keywords: set[str] = set()
    for item in candidate_pool[: ckpt.num_samples]:
        all_q_keywords |= extract_keywords(item["question"])

    cid_to_doc: dict[str, tuple[str, str]] = {}
    distractor_pool: list[tuple[str, str, str]] = []
    max_distractor_pool = ckpt.num_distractors * 3

    for row in beir_corpus:
        cid = str(row["_id"])
        title = row.get("title", "")
        text = row.get("text", "")
        if cid in needed_cids:
            cid_to_doc[cid] = (title, text)
        elif len(distractor_pool) < max_distractor_pool and len(text.strip()) >= 120:
            # Ưu tiên lấy các đoạn có trùng từ khóa với tập câu hỏi làm nhiễu khó (hard negative)
            overlap = len(extract_keywords(f"{title} {text}") & all_q_keywords)
            if overlap >= 2 or rng.random() < 0.02:
                distractor_pool.append((cid, title, text))

        if len(cid_to_doc) == len(needed_cids) and len(distractor_pool) >= max_distractor_pool:
            break

    for cursor in range(ckpt.next_cursor, len(candidate_pool)):
        if len(ckpt.records) >= ckpt.num_samples:
            break
        item = candidate_pool[cursor]
        qid = f"nq_{item['qid']}"
        if qid in ckpt.processed_qids:
            ckpt.save_step(cursor + 1)
            continue

        ans_obj = build_answer_obj(item["answers"][0], item["answers"])
        norm_aliases = ans_obj["NormalizedAliases"]
        q_kw = extract_keywords(item["question"])

        # Giữ ~25% ca không gắn gold doc vào corpus để mô phỏng 0%-precision của NQ (Fig. 2)
        drop_gold_for_noise = rng.random() < 0.25

        target_ids: list[str] = []
        distractor_ids: list[str] = []

        for cid in item["cids"]:
            if cid not in cid_to_doc:
                continue
            title, text = cid_to_doc[cid]
            snippet = extract_passage_window(text, norm_aliases=norm_aliases, query_keywords=q_kw)
            full_text = f"{title}\n{snippet}" if title else snippet
            has_ans = doc_contains_answer(full_text, norm_aliases)

            if has_ans and drop_gold_for_noise:
                continue

            doc_id = ckpt.corpus.add_document(snippet, title=title, source_key=f"beir_nq:{cid}")
            if not doc_id:
                continue
            if has_ans:
                if doc_id not in target_ids:
                    target_ids.append(doc_id)
            else:
                if doc_id not in distractor_ids:
                    distractor_ids.append(doc_id)

        record = {
            "QuestionId": qid,
            "Question": item["question"],
            "TargetDocIds": target_ids,
            "DistractorDocIds": distractor_ids,
            "Answer": ans_obj,
        }
        ckpt.save_step(cursor + 1, record)

    # Bơm thêm num_distractors tài liệu nhiễu ngoài vào corpus_md
    rng.shuffle(distractor_pool)
    extra_distractor_ids: list[str] = []
    for cid, title, text in distractor_pool:
        if len(extra_distractor_ids) >= ckpt.num_distractors:
            break
        snippet = extract_passage_window(text)
        did = ckpt.corpus.add_document(snippet, title=title, source_key=f"beir_nq_noise:{cid}")
        if did:
            extra_distractor_ids.append(did)

    ckpt.finalize(extra_distractor_ids=extra_distractor_ids)


def _parse_bioasq_pids(raw_pids: Any) -> list[int]:
    if raw_pids is None:
        return []
    if isinstance(raw_pids, list):
        return [int(x) for x in raw_pids if str(x).strip().isdigit()]
    if isinstance(raw_pids, str):
        s = raw_pids.strip()
        if not s:
            return []
        try:
            parsed = json.loads(s)
            if isinstance(parsed, list):
                return [int(x) for x in parsed if str(x).strip().isdigit()]
        except Exception:
            pass
        return [int(x.strip().strip("'\"")) for x in s.strip("[]()").split(",") if x.strip().strip("'\"").isdigit()]
    return []


def _is_valid_bioasq_passage(text: str) -> bool:
    clean = (text or "").strip()
    if len(clean) < 60:
        return False
    lowered = clean.lower()
    if lowered.startswith("author information:") or lowered.startswith("author 1"):
        return False
    return True


def load_bioasq(ckpt: DatasetCheckpointManager) -> None:
    """
    Streaming `rag-datasets/rag-mini-bioasq`:
      - Giữ lại cả các abstract được gán PMID nhưng không khớp chuỗi đáp án trực tiếp
        (làm hard negatives y sinh cùng chủ đề) và câu hỏi 0% precision.
      - Bơm thêm `num_distractors` abstract y sinh khác từ kho ~40k bài báo vào corpus_md.
    """
    qa_stream = load_dataset("rag-datasets/rag-mini-bioasq", "question-answer-passages", split="test", streaming=True)
    corpus_stream = load_dataset("rag-datasets/rag-mini-bioasq", "text-corpus", split="passages", streaming=True)

    id_col_to_text: dict[int, str] = {}
    for row in corpus_stream:
        if "id" in row and row["id"] is not None:
            pid = int(row["id"])
            txt = str(row.get("passage") or "")
            if _is_valid_bioasq_passage(txt):
                id_col_to_text[pid] = txt

    qa_rows = list(qa_stream)
    indices = list(range(len(qa_rows)))
    rng = random.Random(ckpt.seed)
    rng.shuffle(indices)

    used_pids: set[int] = set()

    for cursor in range(ckpt.next_cursor, len(indices)):
        if len(ckpt.records) >= ckpt.num_samples:
            break
        row = qa_rows[indices[cursor]]
        qid = f"bioasq_{row['id']}"
        if qid in ckpt.processed_qids:
            ckpt.save_step(cursor + 1)
            continue

        pids = _parse_bioasq_pids(row.get("relevant_passage_ids"))
        ans_str = str(row.get("answer") or "").strip()
        if not pids or not ans_str:
            ckpt.save_step(cursor + 1)
            continue

        ans_obj = build_answer_obj(ans_str, [ans_str])
        norm_aliases = ans_obj["NormalizedAliases"]
        q_kw = extract_keywords(row["question"])

        # Mô phỏng ~20% ca 0%-precision giống BioASQ trong Fig. 2
        drop_gold = rng.random() < 0.20

        target_ids: list[str] = []
        distractor_ids: list[str] = []

        for pid in pids:
            text = id_col_to_text.get(pid, "")
            if not text:
                continue
            snippet = extract_passage_window(text, norm_aliases=norm_aliases, query_keywords=q_kw)
            has_ans = doc_contains_answer(snippet, norm_aliases)

            if has_ans and drop_gold:
                continue

            used_pids.add(pid)
            doc_id = ckpt.corpus.add_document(
                snippet,
                title=f"BioASQ Passage {pid}",
                source_key=f"bioasq:{pid}",
            )
            if not doc_id:
                continue
            if has_ans:
                if doc_id not in target_ids:
                    target_ids.append(doc_id)
            else:
                if doc_id not in distractor_ids:
                    distractor_ids.append(doc_id)

        record = {
            "QuestionId": qid,
            "Question": row["question"],
            "TargetDocIds": target_ids,
            "DistractorDocIds": distractor_ids,
            "Answer": ans_obj,
        }
        ckpt.save_step(cursor + 1, record)

    # Bơm thêm num_distractors abstract y sinh không thuộc các câu hỏi trên
    unused_pids = [pid for pid in id_col_to_text if pid not in used_pids]
    rng.shuffle(unused_pids)
    extra_distractor_ids: list[str] = []
    for pid in unused_pids[: ckpt.num_distractors]:
        snippet = extract_passage_window(id_col_to_text[pid])
        did = ckpt.corpus.add_document(
            snippet,
            title=f"BioASQ Distractor {pid}",
            source_key=f"bioasq_noise:{pid}",
        )
        if did:
            extra_distractor_ids.append(did)

    ckpt.finalize(extra_distractor_ids=extra_distractor_ids)


def _fetch_wikipedia_extract(title: str, max_chars: int = 12000) -> str:
    """Tải nội dung Wikipedia để trích xuất cả đoạn chứa đáp án lẫn đoạn nhiễu cùng thực thể."""
    if not title:
        return ""
    params = urllib.parse.urlencode({
        "action": "query",
        "prop": "extracts",
        "explaintext": "1",
        "exchars": str(max_chars),
        "titles": title,
        "format": "json",
        "redirects": "1",
    })
    url = f"https://en.wikipedia.org/w/api.php?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "AstuteRAG-DatasetLoader/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            for page in pages.values():
                extract = (page.get("extract") or "").strip()
                if extract:
                    return extract
    except Exception:
        pass
    return ""


def load_popqa(ckpt: DatasetCheckpointManager, fetch_wiki: bool = True) -> None:
    """
    Streaming `akariasai/PopQA` (split='test'):
      - PopQA đại diện cho tri thức long-tail (50% câu hỏi ở mức 0% precision trong Fig. 2).
      - Cắt bài Wikipedia thành các passage ~1.350 ký tự thay vì lưu cả bài 25.000 ký tự.
      - Nếu đoạn Wikipedia không chứa đáp án, VẪN giữ câu hỏi (TargetDocIds=[]) và lưu đoạn văn
        đó làm Hard Negative cùng thực thể, đồng thời bơm thêm các đoạn Wikipedia nhiễu ngoài.
    """
    ds = load_dataset("akariasai/PopQA", split="test", streaming=True)
    ds = ds.shuffle(seed=ckpt.seed, buffer_size=500)
    extra_distractor_ids: list[str] = []

    for cursor, row in enumerate(ds):
        if cursor < ckpt.next_cursor:
            continue

        collecting_extra_only = len(ckpt.records) >= ckpt.num_samples
        if collecting_extra_only and (not fetch_wiki or len(extra_distractor_ids) >= ckpt.num_distractors):
            break

        qid = f"popqa_{row['id']}"
        if qid in ckpt.processed_qids:
            ckpt.save_step(cursor + 1)
            continue

        raw_possible = row.get("possible_answers")
        if isinstance(raw_possible, str):
            try:
                aliases = json.loads(raw_possible)
            except Exception:
                aliases = [raw_possible]
        elif isinstance(raw_possible, list):
            aliases = raw_possible
        else:
            aliases = [str(row.get("obj", ""))]

        aliases = [str(a).strip() for a in aliases if str(a).strip()]
        if not aliases:
            ckpt.save_step(cursor + 1)
            continue

        ans_obj = build_answer_obj(aliases[0], aliases)
        norm_aliases = ans_obj["NormalizedAliases"]
        q_kw = extract_keywords(row["question"])
        s_title = (row.get("s_wiki_title") or "").strip()

        if collecting_extra_only:
            if s_title:
                extract = _fetch_wikipedia_extract(s_title, max_chars=4000)
                if extract:
                    snippet = extract_passage_window(extract, query_keywords=q_kw)
                    did = ckpt.corpus.add_document(
                        snippet,
                        title=s_title,
                        source_key=f"wiki_noise:{s_title}:{hash(snippet)}",
                    )
                    if did:
                        extra_distractor_ids.append(did)
            continue

        target_ids: list[str] = []
        distractor_ids: list[str] = []

        if fetch_wiki and s_title:
            extract = _fetch_wikipedia_extract(s_title)
            if extract:
                # 1) Lấy đoạn khớp đáp án (nếu có)
                pos_snippet = extract_passage_window(extract, norm_aliases=norm_aliases, query_keywords=q_kw)
                if doc_contains_answer(f"{s_title}\n{pos_snippet}", norm_aliases):
                    did = ckpt.corpus.add_document(
                        pos_snippet,
                        title=s_title,
                        source_key=f"wiki_pos:{s_title}:{hash(pos_snippet)}",
                    )
                    if did:
                        target_ids.append(did)

                # 2) Lấy thêm đoạn mở đầu / đoạn khác của cùng thực thể làm Hard Negative
                lead_snippet = extract_passage_window(extract, norm_aliases=None, query_keywords=None)
                if not doc_contains_answer(f"{s_title}\n{lead_snippet}", norm_aliases):
                    ndid = ckpt.corpus.add_document(
                        lead_snippet,
                        title=f"{s_title} (Overview)",
                        source_key=f"wiki_neg:{s_title}:{hash(lead_snippet)}",
                    )
                    if ndid and ndid not in distractor_ids:
                        distractor_ids.append(ndid)

        record = {
            "QuestionId": qid,
            "Question": row["question"],
            "TargetDocIds": target_ids,
            "DistractorDocIds": distractor_ids,
            "Answer": ans_obj,
        }
        ckpt.save_step(cursor + 1, record)

    ckpt.finalize(extra_distractor_ids=extra_distractor_ids)


def load_asqa(ckpt: DatasetCheckpointManager) -> None:
    """
    Streaming `din0s/asqa` (split='dev'):
      - Giữ lại cả các context phụ không chứa exact string match làm hard negatives.
      - Bơm thêm `num_distractors` đoạn văn từ các mẫu ASQA khác vào corpus_md.
    """
    ds = load_dataset("din0s/asqa", split="dev", streaming=True)
    ds = ds.shuffle(seed=ckpt.seed, buffer_size=200)
    extra_distractor_ids: list[str] = []

    for cursor, row in enumerate(ds):
        if cursor < ckpt.next_cursor:
            continue

        collecting_extra_only = len(ckpt.records) >= ckpt.num_samples
        if collecting_extra_only and len(extra_distractor_ids) >= ckpt.num_distractors:
            break

        qid = f"asqa_{row['sample_id']}"
        if qid in ckpt.processed_qids:
            ckpt.save_step(cursor + 1)
            continue

        short_answers: list[str] = []
        raw_contexts: list[tuple[str, str]] = []

        for qa in row.get("qa_pairs") or []:
            for sa in qa.get("short_answers") or []:
                if sa and sa not in short_answers:
                    short_answers.append(sa)
            ctx = (qa.get("context") or "").strip()
            wikipage = (qa.get("wikipage") or "").strip()
            if ctx and ctx != "No context provided":
                raw_contexts.append((wikipage, ctx))

        if collecting_extra_only:
            for wikipage, ctx in raw_contexts[:2]:
                snippet = extract_passage_window(ctx)
                did = ckpt.corpus.add_document(
                    snippet,
                    title=wikipage,
                    source_key=f"asqa_noise:{wikipage}:{hash(snippet)}",
                )
                if did:
                    extra_distractor_ids.append(did)
                    break
            continue

        if not short_answers or not raw_contexts:
            ckpt.save_step(cursor + 1)
            continue

        ans_obj = build_answer_obj(short_answers[0], short_answers)
        norm_aliases = ans_obj["NormalizedAliases"]
        q_kw = extract_keywords(row["ambiguous_question"])

        target_ids: list[str] = []
        distractor_ids: list[str] = []

        for wikipage, ctx in raw_contexts:
            full_text = f"{wikipage}\n{ctx}" if wikipage else ctx
            has_ans = doc_contains_answer(full_text, norm_aliases)
            snippet = extract_passage_window(
                ctx,
                norm_aliases=norm_aliases if has_ans else None,
                query_keywords=q_kw,
            )
            doc_id = ckpt.corpus.add_document(
                snippet,
                title=wikipage,
                source_key=f"asqa:{wikipage}:{hash(snippet)}",
            )
            if not doc_id:
                continue
            if has_ans and doc_contains_answer(f"{wikipage}\n{snippet}", norm_aliases):
                if doc_id not in target_ids:
                    target_ids.append(doc_id)
            else:
                if doc_id not in distractor_ids:
                    distractor_ids.append(doc_id)

        long_answers = [
            ann["long_answer"].strip()
            for ann in (row.get("annotations") or [])
            if (ann.get("long_answer") or "").strip()
        ]

        record = {
            "QuestionId": qid,
            "Question": row["ambiguous_question"],
            "TargetDocIds": target_ids,
            "DistractorDocIds": distractor_ids,
            "Answer": ans_obj,
            "LongAnswers": long_answers,
        }
        ckpt.save_step(cursor + 1, record)

    ckpt.finalize(extra_distractor_ids=extra_distractor_ids)


def load_rgb(ckpt: DatasetCheckpointManager) -> None:
    """
    Tải `chen700564/RGB` (`data/en_refine.json`) theo đúng kịch bản Worst-Case của paper (Sec. 5.1 & Fig. 6):
      - Mỗi câu hỏi dùng đúng **5 top negative passages** (0% positive trong retrieval context).
      - KHÔNG đẩy `RGB Positive` vào `corpus_md` để tránh làm lộ đáp án khi chạy retriever.
      - Bơm thêm `num_distractors` negative passages từ các câu hỏi RGB khác vào `corpus_md`.
    """
    url = "https://raw.githubusercontent.com/chen700564/RGB/master/data/en_refine.json"
    with urllib.request.urlopen(url, timeout=20) as resp:
        raw_lines = resp.read().decode("utf-8").splitlines()

    items = [json.loads(line) for line in raw_lines if line.strip()]
    random.Random(ckpt.seed).shuffle(items)
    extra_distractor_ids: list[str] = []

    for cursor in range(ckpt.next_cursor, len(items)):
        collecting_extra_only = len(ckpt.records) >= ckpt.num_samples
        if collecting_extra_only and len(extra_distractor_ids) >= ckpt.num_distractors:
            break

        row = items[cursor]
        qid = f"rgb_{row['id']}"
        if qid in ckpt.processed_qids:
            ckpt.save_step(cursor + 1)
            continue

        negatives = [n.strip() for n in (row.get("negative") or []) if n and n.strip()]
        if collecting_extra_only:
            if negatives:
                snippet = extract_passage_window(negatives[0])
                did = ckpt.corpus.add_document(
                    snippet,
                    title=f"RGB Distractor (Q{row['id']})",
                    source_key=f"rgb_noise:{row['id']}:0",
                )
                if did:
                    extra_distractor_ids.append(did)
            continue

        raw_ans = row.get("answer")
        flat_answers: list[str] = []
        if isinstance(raw_ans, list):
            for entry in raw_ans:
                if isinstance(entry, list):
                    flat_answers.extend(str(x).strip() for x in entry if str(x).strip())
                elif str(entry).strip():
                    flat_answers.append(str(entry).strip())
        elif raw_ans and str(raw_ans).strip():
            flat_answers.append(str(raw_ans).strip())

        if not flat_answers or len(negatives) < 5:
            ckpt.save_step(cursor + 1)
            continue

        ans_obj = build_answer_obj(flat_answers[0], flat_answers)
        norm_aliases = ans_obj["NormalizedAliases"]

        negative_ids: list[str] = []
        for idx, neg_text in enumerate(negatives[:5]):
            # Đảm bảo negative passage không vô tình chứa đáp án
            if doc_contains_answer(neg_text, norm_aliases):
                continue
            snippet = extract_passage_window(neg_text)
            doc_id = ckpt.corpus.add_document(
                snippet,
                title=f"RGB Negative (Q{row['id']}_{idx+1})",
                source_key=f"rgb_neg:{row['id']}:{idx}",
            )
            if doc_id and doc_id not in negative_ids:
                negative_ids.append(doc_id)

        if len(negative_ids) < 5:
            ckpt.save_step(cursor + 1)
            continue

        record = {
            "QuestionId": qid,
            "Question": row["query"],
            "TargetDocIds": [],  # Worst-case: 0% gold passage trong retrieval
            "NegativeDocIds": negative_ids,
            "DistractorDocIds": negative_ids,
            "Answer": ans_obj,
        }
        ckpt.save_step(cursor + 1, record)

    ckpt.finalize(extra_distractor_ids=extra_distractor_ids)


# ---------------------------------------------------------------------------
# 6. CLI Entrypoint
# ---------------------------------------------------------------------------

LOADERS = {
    "triviaqa": load_triviaqa,
    "nq": load_nq,
    "bioasq": load_bioasq,
    "popqa": load_popqa,
    "asqa": load_asqa,
    "rgb": load_rgb,
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prepare & audit ASTUTE RAG benchmark datasets with realistic noise & distractors."
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=["triviaqa", "nq", "bioasq", "popqa", "asqa", "rgb"],
        choices=list(LOADERS.keys()),
        help="Danh sách bộ dữ liệu cần tải và định dạng.",
    )
    parser.add_argument("--output-dir", type=Path, default=Path("./astute_rag_benchmarks"))
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument("--num-samples", type=int, default=100, help="Số câu hỏi mỗi bộ (mặc định: 100).")
    parser.add_argument(
        "--num-distractors",
        type=int,
        default=120,
        help="Số lượng tài liệu nhiễu ngoài bổ sung thêm vào corpus_md (mặc định: 120).",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-popqa-wiki", action="store_true")
    parser.add_argument("--force", action="store_true", help="Xóa dữ liệu cũ và tạo lại từ đầu.")
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()

    if args.cache_dir is not None:
        args.cache_dir.mkdir(parents=True, exist_ok=True)
        os.environ["HF_HOME"] = str(args.cache_dir)
        os.environ["HF_DATASETS_CACHE"] = str(args.cache_dir / "datasets")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name in args.datasets:
        if args.audit_only:
            audit_dataset(args.output_dir / name, name, num_samples=args.num_samples, preview_count=2)
            continue

        ckpt = DatasetCheckpointManager(
            output_root=args.output_dir,
            dataset_name=name,
            num_samples=args.num_samples,
            num_distractors=args.num_distractors,
            seed=args.seed,
            force=args.force,
        )

        if ckpt.is_completed():
            print(f"[SKIP] {name.upper()}: đã hoàn tất trước đó -> {ckpt.final_json}")
            audit_dataset(ckpt.ds_dir, name, num_samples=args.num_samples, preview_count=2)
            continue

        print(f"--- Đang xử lý bộ (Imperfect Retrieval + Noise Corpus): {name.upper()} ---")
        try:
            if name == "popqa":
                load_popqa(ckpt, fetch_wiki=not args.no_popqa_wiki)
            else:
                LOADERS[name](ckpt)
        except KeyboardInterrupt:
            print(
                f"\n[INTERRUPTED] Đã dừng ở bộ {name.upper()} "
                f"({len(ckpt.records)}/{ckpt.num_samples} câu hỏi). "
                f"Tiến độ đã lưu tại {ckpt.ckpt_json}."
            )
            raise SystemExit(130)


if __name__ == "__main__":
    main()
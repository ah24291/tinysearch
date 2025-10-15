import math
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

from .storage import IndexStorage
from .tokenizer import tokenize


@dataclass
class SearchResult:
    doc_id: int
    path: str
    title: str
    score: float
    snippet: str


class BM25Searcher:
    def __init__(self, index_dir: str, k1: float = 1.5, b: float = 0.75, title_boost: float = 0.2, phrase_boost: float = 1.0):
        self.storage = IndexStorage(index_dir)
        self.k1 = k1
        self.b = b
        self.title_boost = title_boost
        self.phrase_boost = phrase_boost

        total_docs, avgdl_calc = self.storage.stats()
        self.N = total_docs
        try:
            avgdl_meta = float(self.storage.get_meta("avgdl") or 0.0)
        except ValueError:
            avgdl_meta = 0.0
        self.avgdl = avgdl_meta if avgdl_meta > 0 else (avgdl_calc or 0.0)

    def _idf(self, df: int) -> float:
        # BM25 idf (Robertson/Sparck-Jones)
        # add 0.5 smoothing to avoid div-by-zero
        return math.log(((self.N - df + 0.5) / (df + 0.5)) + 1e-9)

    def _score_doc(self, query_terms: List[str], doc_id: int, tfs: Dict[str, int], doc_len: int) -> float:
        score = 0.0
        for term in query_terms:
            tf = tfs.get(term, 0)
            if tf == 0:
                continue
            df = self.storage.get_df(term)
            if df == 0:
                continue
            idf = self._idf(df)
            denom = tf + self.k1 * (1 - self.b + self.b * (doc_len / (self.avgdl or 1.0)))
            score += idf * ((tf * (self.k1 + 1)) / denom)
        return score

    def search(self, query: str, k: int = 10) -> List[SearchResult]:
        q_terms, phrases = parse_query(query)
        if not q_terms:
            return []

        # Gather candidate doc_ids from postings
        candidates: Dict[int, Dict[str, int]] = {}
        for term in set(q_terms):
            postings = self.storage.postings_for(term)
            for doc_id, tf in postings:
                if doc_id not in candidates:
                    candidates[doc_id] = {}
                candidates[doc_id][term] = tf

        scored: List[Tuple[float, int]] = []
        for doc_id, tfs in candidates.items():
            doc = self.storage.document(doc_id)
            score = self._score_doc(q_terms, doc_id, tfs, doc.length)
            if score > 0:
                scored.append((score, doc_id))

        scored.sort(reverse=True)
        top: List[SearchResult] = []
        for score, doc_id in scored[:k]:
            doc = self.storage.document(doc_id)
            # Apply boosts post-score for simplicity
            boosted = score
            # Title boost: add fixed boost if title contains any query term
            if self.title_boost > 0 and doc.title:
                title_lower = (doc.title or "").lower()
                if any(t in title_lower for t in set(q_terms)):
                    boosted += self.title_boost
            # Phrase boost: add per phrase occurrence (presence-based)
            doc_lower = (doc.text or "").lower()
            if self.phrase_boost > 0 and phrases:
                for ph in phrases:
                    if ph in doc_lower:
                        boosted += self.phrase_boost
            snippet = make_snippet(doc.text, q_terms + phrases)
            top.append(SearchResult(doc_id=doc_id, path=doc.path, title=doc.title or "", score=float(boosted), snippet=snippet))
        return top


def make_snippet(text: str, terms: List[str], max_len: int = 200) -> str:
    lower = text.lower()
    positions = []
    for t in set(terms):
        idx = lower.find(t)
        if idx != -1:
            positions.append(idx)
    if not positions:
        return (text[: max_len - 3] + "...") if len(text) > max_len else text

    start = max(0, min(positions) - 40)
    end = min(len(text), start + max_len)
    snippet = text[start:end]
    # simple highlighting
    for t in sorted(set(terms), key=len, reverse=True):
        snippet = snippet.replace(t, f"[{t}]")
        snippet = snippet.replace(t.capitalize(), f"[{t.capitalize()}]")
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet = snippet + "..."
    return snippet


def parse_query(query: str) -> Tuple[List[str], List[str]]:
    """Parse query into terms and quoted phrases.

    Examples:
    - 'python search' -> terms=['python','search'], phrases=[]
    - '"machine learning" python' -> terms=['python'], phrases=['machine learning']
    """
    q = query.strip()
    phrases: List[str] = []
    buf = []
    in_quote = False
    cur = []
    for ch in q:
        if ch == '"':
            if in_quote:
                phrases.append(''.join(cur).strip().lower())
                cur = []
                in_quote = False
            else:
                in_quote = True
        else:
            if in_quote:
                cur.append(ch)
            else:
                buf.append(ch)
    # If dangling quote, just treat as normal text
    remainder = ''.join(buf)
    terms = tokenize(remainder)
    # Clean phrases
    phrases = [p for p in phrases if p]
    return terms, phrases

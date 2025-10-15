import os
from collections import Counter
from typing import Dict, Iterable, Tuple, List
from concurrent.futures import ProcessPoolExecutor, as_completed

from .storage import IndexStorage
from .tokenizer import tokenize


def _read_text_file(path: str) -> Tuple[str, str]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    # Title heuristic: first non-empty line or filename
    title = next((line.strip() for line in text.splitlines() if line.strip()), os.path.basename(path))
    return title, text


def _process_file(path: str) -> Tuple[str, str, Counter, int]:
    title, text = _read_text_file(path)
    terms = tokenize(text)
    counts = Counter(terms)
    return title, text, counts, len(terms)


def build_index(corpus_dir: str, index_dir: str, workers: int = 0) -> None:
    storage = IndexStorage(index_dir)
    storage.reset()

    doc_count = 0
    total_len = 0

    paths = []
    for root, _, files in os.walk(corpus_dir):
        for fn in files:
            if fn.lower().endswith((".txt", ".md")):
                paths.append(os.path.join(root, fn))

    def handle_one(path: str):
        title, text, counts, length = _process_file(path)
        if length == 0:
            return
        nonlocal doc_count, total_len
        doc_id = storage.insert_document(path=path, title=title, text=text, length=length)
        doc_count += 1
        total_len += length
        for term in counts.keys():
            storage.upsert_term_df(term, 1)
        postings = ((term, doc_id, tf) for term, tf in counts.items())
        storage.insert_postings_bulk(postings)

    paths_sorted = sorted(paths)
    if workers and workers > 0:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futures = {ex.submit(_process_file, p): p for p in paths_sorted}
            for fut in as_completed(futures):
                p = futures[fut]
                try:
                    title, text, counts, length = fut.result()
                except Exception:
                    continue
                if length == 0:
                    continue
                doc_id = storage.insert_document(path=p, title=title, text=text, length=length)
                doc_count += 1
                total_len += length
                for term in counts.keys():
                    storage.upsert_term_df(term, 1)
                postings = ((term, doc_id, tf) for term, tf in counts.items())
                storage.insert_postings_bulk(postings)
    else:
        for path in paths_sorted:
            handle_one(path)

    avgdl = (total_len / doc_count) if doc_count else 0.0
    storage.set_meta("avgdl", str(avgdl))
    storage.set_meta("total_docs", str(doc_count))
    storage.close()

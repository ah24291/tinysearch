import os
import shutil

from tinysearch.indexer import build_index
from tinysearch.searcher import BM25Searcher


def test_search_basic(tmp_path):
    # Prepare small corpus
    corpus = tmp_path / "corpus"
    index = tmp_path / "index"
    corpus.mkdir()
    (corpus / "doc1.txt").write_text("Python is a popular programming language.", encoding="utf-8")
    (corpus / "doc2.txt").write_text("Java is also a popular language.", encoding="utf-8")
    (corpus / "doc3.txt").write_text("Snakes are not programming languages.", encoding="utf-8")

    build_index(str(corpus), str(index))

    s = BM25Searcher(str(index))
    results = s.search("python language", k=5)

    assert results
    assert any("python" in r.title.lower() or "python" in r.snippet.lower() for r in results)

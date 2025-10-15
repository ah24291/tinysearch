"""TinySearch: a simple, production-quality BM25 search engine.

Modules:
- tokenizer: basic tokenization and stopword handling
- storage: SQLite-backed inverted index storage
- indexer: build index from a folder of text files
- searcher: BM25 ranking over the inverted index
- snippets: lightweight snippet/highlighting utilities
- cli: CLI entry points for indexing/searching/serving
"""

__all__ = [
    "tokenizer",
    "storage",
    "indexer",
    "searcher",
]

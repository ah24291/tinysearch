# TinySearch — A Production-Quality Python Search Engine

TinySearch is a compact, well-engineered text search engine implemented in pure Python. It indexes a corpus of `.txt`/`.md` files into a SQLite-backed inverted index and ranks results with BM25. It ships with a clean CLI, optional FastAPI service, tests, and a readable design — the kind of project that demonstrates algorithmic depth, systems design, and product polish to internship reviewers.

Why it stands out:

- Algorithms: tokenization, postings lists, document statistics, BM25 ranking
- Systems: durable storage (SQLite), batch indexing, pragmatic performance choices
- Product: CLI for local use, optional HTTP API, tests, docs, sample data
- Code quality: small modules, clear interfaces, type hints, and tests

## Quick Start

Create a virtualenv and install in editable mode:

```
python -m venv .venv
. .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e .
```

Index the included sample data and run a query:

```
tinysearch index --corpus data/sample --index .index
tinysearch search --index .index --query "search engine bm25"

Parallel indexing for larger corpora (Windows supported):

```
tinysearch index --corpus path/to/corpus --index .index --workers 4
```
```

Serve an HTTP API (optional extra):

```
pip install -e .[api]
tinysearch serve --index .index --host 127.0.0.1 --port 8000
# GET http://127.0.0.1:8000/search?q=search%20engine
# Optional minimal UI at http://127.0.0.1:8000/ui (if `web/` bundled)
```

## Project Structure

```
src/tinysearch/
  tokenizer.py   # terms + stopwords
  storage.py     # SQLite schema + accessors
  indexer.py     # build inverted index
  searcher.py    # BM25 scoring + snippets
  api.py         # FastAPI app (optional)
  cli.py         # CLI entry point
tests/
data/sample/     # small demo corpus
```

## Design Notes

- Storage: SQLite with tables for `docs`, `terms` (df), and `postings` (tf by doc). A small `meta` table stores `avgdl` and `total_docs`.
- Ranking: BM25 with k1=1.5, b=0.75; Robertson/Sparck-Jones IDF with 0.5 smoothing.
- Tokenization: lowercase, simple word regex, small stopword list (extensible).
- Snippets: naive window around first occurrences with lightweight highlighting.
- Query parsing: quoted phrases receive an additional score boost; title matches get a small boost (configurable).
- Performance: WAL mode, batched inserts, and sorted indexing. Easy to extend with multiprocessing or caching.

## Running Tests

```
pip install -e .[dev]
pytest -q
```

## What to Showcase on Your Resume

- Built a BM25 search engine from scratch with SQLite-backed inverted index
- Designed and documented a clear architecture, CLI, and optional API
- Added tests for core behavior and provided a sample corpus
- Emphasized production-minded details: durability, performance hints, and ergonomics

## Next Steps (Great Extensions)

- Add incremental indexing and delete/update support
- Implement phrase queries and fielded search (done: phrase + title boosts; extend to per-field postings)
- Add stemming, lemmatization, language-specific tokenizers
- Parallelize indexing and add a small benchmark suite (done: `tinysearch bench`)
- Ship a minimal web UI (static HTML + fetch) for the API
- Explore memory mapping or compressed postings for larger corpora

## Docker

Build the image and run the API (expects an index at `/data/index` inside the container):

```
docker build -t tinysearch .
docker run --rm -p 8000:8000 -v %CD%\.index:/data/index tinysearch   # PowerShell on Windows
# Now: http://localhost:8000/search?q=search
```

## Benchmarking

Run a simple search benchmark over an index:

```
tinysearch bench --index .index --iterations 200 -k 10
```

---

This project is intentionally scoped to be approachable yet substantive, demonstrating end-to-end ownership: design, implementation, testing, and developer experience.

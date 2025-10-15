import argparse
import os
import sys
from typing import Optional

from .indexer import build_index
from .searcher import BM25Searcher


def cmd_index(args: argparse.Namespace) -> int:
    corpus = args.corpus
    index_dir = args.index
    if not os.path.isdir(corpus):
        print(f"Corpus directory not found: {corpus}", file=sys.stderr)
        return 2
    os.makedirs(index_dir, exist_ok=True)
    print(f"Indexing corpus from '{corpus}' into '{index_dir}' (workers={args.workers})...")
    build_index(corpus, index_dir, workers=args.workers)
    print("Index built.")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    index_dir = args.index
    q = args.query
    k = args.k
    searcher = BM25Searcher(index_dir, title_boost=args.title_boost, phrase_boost=args.phrase_boost)
    results = searcher.search(q, k=k)
    for i, r in enumerate(results, 1):
        print(f"{i}. {r.title}  [score={r.score:.4f}]")
        print(f"   {r.path}")
        print(f"   {r.snippet}\n")
    if not results:
        print("No results.")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    try:
        from .api import make_app
        import uvicorn  # type: ignore
    except Exception as e:
        print("API dependencies not installed. Install with: pip install .[api]", file=sys.stderr)
        print(str(e), file=sys.stderr)
        return 2

    app = make_app(args.index)
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def cmd_bench(args: argparse.Namespace) -> int:
    import time
    index_dir = args.index
    searcher = BM25Searcher(index_dir)
    queries: list[str] = []
    if args.queries and os.path.isfile(args.queries):
        with open(args.queries, "r", encoding="utf-8", errors="ignore") as f:
            queries = [line.strip() for line in f if line.strip()]
    if not queries:
        queries = [
            "search engine",
            "bm25 ranking",
            "sqlite index",
            "tokenization",
            '"production quality"',
        ]
    # Warmup
    for q in queries[:3]:
        searcher.search(q, k=args.k)
    latencies = []
    total = 0
    start = time.perf_counter()
    for i in range(args.iterations):
        q = queries[i % len(queries)]
        t0 = time.perf_counter()
        _ = searcher.search(q, k=args.k)
        latencies.append((time.perf_counter() - t0) * 1000.0)
        total += 1
    dur = time.perf_counter() - start
    qps = total / dur if dur > 0 else 0.0
    lat_sorted = sorted(latencies)
    p50 = lat_sorted[int(0.50 * (len(lat_sorted) - 1))]
    p95 = lat_sorted[int(0.95 * (len(lat_sorted) - 1))]
    print(f"Ran {total} queries in {dur:.3f}s | QPS={qps:.2f} | p50={p50:.2f}ms | p95={p95:.2f}ms")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tinysearch", description="TinySearch CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_index = sub.add_parser("index", help="Build index from a directory of text files")
    p_index.add_argument("--corpus", required=True, help="Path to folder with .txt/.md files")
    p_index.add_argument("--index", required=True, help="Path to index directory")
    p_index.add_argument("--workers", type=int, default=0, help="Parallel workers for indexing (0=single-thread)")
    p_index.set_defaults(func=cmd_index)

    p_search = sub.add_parser("search", help="Run a search query against an index")
    p_search.add_argument("--index", required=True, help="Path to index directory")
    p_search.add_argument("--query", required=True, help="Search query string")
    p_search.add_argument("-k", type=int, default=10, help="Number of results")
    p_search.add_argument("--title-boost", type=float, default=0.2, help="Score boost if terms appear in title")
    p_search.add_argument("--phrase-boost", type=float, default=1.0, help="Score boost per matched quoted phrase")
    p_search.set_defaults(func=cmd_search)

    p_serve = sub.add_parser("serve", help="Serve a simple HTTP API for search")
    p_serve.add_argument("--index", required=True, help="Path to index directory")
    p_serve.add_argument("--host", default="127.0.0.1", help="Host to bind")
    p_serve.add_argument("--port", type=int, default=8000, help="Port to bind")
    p_serve.set_defaults(func=cmd_serve)

    p_bench = sub.add_parser("bench", help="Benchmark search throughput/latency")
    p_bench.add_argument("--index", required=True, help="Path to index directory")
    p_bench.add_argument("--queries", help="Path to newline-separated query list", default=None)
    p_bench.add_argument("--iterations", type=int, default=100, help="Number of queries to run")
    p_bench.add_argument("-k", type=int, default=10, help="Results per query")
    p_bench.set_defaults(func=cmd_bench)

    return p


def main(argv: Optional[list] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

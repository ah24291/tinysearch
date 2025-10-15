from typing import List

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles

from .searcher import BM25Searcher, SearchResult


def make_app(index_dir: str) -> FastAPI:
    app = FastAPI(title="TinySearch API", version="0.1.0")
    searcher = BM25Searcher(index_dir)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/search", response_model=list[dict])
    def search(q: str = Query(..., min_length=1), k: int = 10):
        results: List[SearchResult] = searcher.search(q, k=k)
        return [
            {
                "doc_id": r.doc_id,
                "path": r.path,
                "title": r.title,
                "score": r.score,
                "snippet": r.snippet,
            }
            for r in results
        ]

    return app


def maybe_mount_static(app: FastAPI, static_dir: str = "web") -> None:
    try:
        import os
        if os.path.isdir(static_dir):
            app.mount("/ui", StaticFiles(directory=static_dir, html=True), name="ui")
    except Exception:
        pass

r"""
FastAPI Backend Server for TLCN Defense Web Demo (http://127.0.0.1:8000).
Serves both /api/* endpoints and static frontend/dist bundle on a single port.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from data_loader import DemoDataLoader
from engine_service import ReadOnlyDemoEngineService

app = FastAPI(
    title="TLCN Dual-Memory + Retrieval Gating Demo API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

loader = DemoDataLoader()
engine_service = ReadOnlyDemoEngineService(loader)


class QueryRequest(BaseModel):
    query: str
    config: Literal["C5", "C6", "C2", "C9"] = "C5"
    session_id: str = "conv-47"
    mode: Literal["live", "replay"] = "live"
    preset_id: Optional[str] = None


@app.get("/api/health")
def api_health():
    return engine_service.health()


@app.post("/api/warmup")
def api_warmup():
    return engine_service.warmup()


@app.get("/api/presets")
def api_presets():
    return loader.get_presets()


@app.post("/api/query")
def api_query(req: QueryRequest):
    return engine_service.run_query(
        query=req.query,
        config=req.config,
        session_id=req.session_id,
        mode=req.mode,
        preset_id=req.preset_id,
    )


@app.get("/api/benchmarks/ood")
def api_benchmarks_ood():
    return loader.get_benchmarks_ood()


@app.get("/api/benchmarks/pareto-c9")
def api_benchmarks_pareto_c9():
    return loader.get_benchmarks_pareto_c9()


# Auto-mount built React frontend on / if demo/frontend/dist exists
FRONTEND_DIST = BACKEND_DIR.parent / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

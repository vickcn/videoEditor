from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api_server.config import ROOT_DIR, ensure_root
from api_server.routers import assets, projects, render, timeline

app = FastAPI(title="AI Auto Editor API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(assets.router)
app.include_router(timeline.router)
app.include_router(render.router)


ensure_root()
app.mount("/media", StaticFiles(directory=str(ROOT_DIR)), name="media")


@app.get("/health")
def health() -> dict:
    return {"ok": True, "root": str(ROOT_DIR)}

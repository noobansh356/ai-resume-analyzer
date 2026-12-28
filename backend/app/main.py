"""FastAPI app: the analysis API plus the frontend, served from one place.

Run from the backend folder:
    uv run uvicorn app.main:app --reload
Then open http://localhost:8000
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .analyzer import analyze
from .nlp import EMBEDDING_MODEL, SPACY_MODEL, warm_up
from .rewrite import ollama_status

FRONTEND_DIR = Path(__file__).resolve().parents[2]  # the repo root holds index.html, css/, js/


@asynccontextmanager
async def lifespan(_app: FastAPI):
    warm_up()  # load spaCy + the embedding model once, at startup
    yield


app = FastAPI(title="AI Resume Analyzer API", version="0.2.0", lifespan=lifespan)

# allow the frontend to be hosted elsewhere (e.g. GitHub Pages) and still call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class AnalyzeRequest(BaseModel):
    resume: str = Field(..., min_length=50, max_length=30_000, description="Plain text of the resume")
    jd: str = Field("", max_length=15_000, description="Job description (optional)")
    role: str = Field("", max_length=120, description="Target role (optional)")
    use_llm: bool = Field(True, description="Use the local LLM for bullet rewrites if it is available")


@app.get("/api/health")
def health():
    return {"status": "ok", "nlp": SPACY_MODEL, "embeddings": EMBEDDING_MODEL, "llm": ollama_status()}


# plain `def` (not async): FastAPI runs it in a worker thread, so the CPU-heavy NLP
# work doesn't block other requests
@app.post("/api/analyze")
def analyze_endpoint(req: AnalyzeRequest):
    return analyze(req.resume, req.jd, req.role, req.use_llm)


# serve only the frontend's own files (never the repo root, which holds .git and the backend)
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")

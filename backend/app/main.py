"""FastAPI app: the analysis API plus the frontend, served from one place.

Run from the backend folder:
    uv run uvicorn app.main:app --reload
Then open http://localhost:8000

Environment variables (all optional):
    LLM_ENABLED      "false" turns off Ollama rewrites (the public server uses templates)
    ALLOWED_ORIGINS  comma-separated sites allowed to call the API (default: any)
    RATE_LIMIT       analyses per minute per visitor (default 10)
    FRONTEND_DIR     folder holding index.html, css/, js/ (default: the repo root)
"""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .analyzer import analyze
from .nlp import EMBEDDING_MODEL, SPACY_MODEL, warm_up
from .ratelimit import RateLimiter
from .rewrite import LLM_ENABLED, ollama_status

FRONTEND_DIR = Path(os.getenv("FRONTEND_DIR", Path(__file__).resolve().parents[2]))
limiter = RateLimiter(per_minute=int(os.getenv("RATE_LIMIT", "10")))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    warm_up()  # load spaCy + the embedding model once, at startup
    yield


app = FastAPI(title="AI Resume Analyzer API", version="0.3.0", lifespan=lifespan)

# lets the frontend live on another site (e.g. Vercel) and still call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class AnalyzeRequest(BaseModel):
    resume: str = Field(..., min_length=50, max_length=30_000, description="Plain text of the resume")
    jd: str = Field("", max_length=15_000, description="Job description (optional)")
    role: str = Field("", max_length=120, description="Target role (optional)")
    use_llm: bool = Field(True, description="Use the local LLM for bullet rewrites if it is available")


def client_ip(request: Request) -> str:
    # behind a host's proxy (Hugging Face, Render...) the real address is the first forwarded one
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")


@app.get("/api/health")
def health():
    llm = ollama_status() if LLM_ENABLED else {"running": False, "model": None, "model_ready": False, "disabled": True}
    return {"status": "ok", "nlp": SPACY_MODEL, "embeddings": EMBEDDING_MODEL, "llm": llm}


# plain `def` (not async): FastAPI runs it in a worker thread, so the CPU-heavy NLP
# work doesn't block other requests
@app.post("/api/analyze")
def analyze_endpoint(req: AnalyzeRequest, request: Request):
    if not limiter.allow(client_ip(request)):
        raise HTTPException(status_code=429, detail="Too many analyses. Please wait a minute and try again.")
    # the resume text is never logged or stored
    return analyze(req.resume, req.jd, req.role, req.use_llm and LLM_ENABLED)


# serve only the frontend's own files (never the repo root, which holds .git and the backend)
if (FRONTEND_DIR / "index.html").exists():

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/privacy.html", include_in_schema=False)
    def privacy():
        return FileResponse(FRONTEND_DIR / "privacy.html")

    app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")

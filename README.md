# AI Resume Analyzer

Upload a resume, paste a job description, and get a match score, the skills you're missing, stronger rewrites of your bullet points and ATS (applicant tracking system) checks, all in a futuristic 3D interface.

The analysis runs on **our own hybrid engine**: an NLP pipeline (spaCy, sentence embeddings and rule-based scoring) measures everything, and a small **local** language model (Llama 3.2 3B through Ollama) only rewrites bullet points. No third-party AI API is used, and nothing is stored.

![Home screen](docs/screenshot.png)
![Analysis report](docs/report.png)

## Features

- **Resume upload**: drag and drop a PDF, DOCX or TXT file (up to 5 MB), or paste the text. The file is read in the browser; only its text is sent to the backend.
- **Match score (0–100)** from five weighted sub-scores: skills match, experience relevance, impact, keywords/ATS, and clarity and format.
- **Skill gap analysis**: matched, missing and bonus skills from a 300-skill taxonomy with aliases (e.g. ReactJS → React, k8s → Kubernetes).
- **Semantic matching**: sentence embeddings recognise when a resume line means the same as a job requirement, even with different words.
- **Bullet rewrites** by a local LLM, with guardrails: it can't invent numbers, and it falls back to rule-based templates if Ollama isn't running.
- **8 ATS checks**: contact details, standard headings, date formats, length, bullets, decorative symbols and more.
- **General review mode**: leave the job description empty for a quality review against a target role.
- **3D interface**: a Three.js scene that spins faster while analyzing and changes colour to match your score.

## How it works

```mermaid
flowchart LR
  subgraph Browser
    A[Resume file] --> B[PDF.js / Mammoth.js<br/>file → text]
    R[Report + 3D view]
  end
  subgraph Backend["FastAPI backend"]
    S[Skill extraction<br/>spaCy PhraseMatcher] --> E[Semantic match<br/>MiniLM embeddings]
    E --> SC[5 sub-scores<br/>+ ATS checks]
    SC --> F[Feedback + rewrites]
  end
  B -- resume + JD text --> S
  F <-- bullet rewrites only --> L([Ollama<br/>Llama 3.2 3B])
  F -- JSON report --> R
```

| Sub-score | Weight | How it's computed |
| --- | --- | --- |
| Skills match | 35% | Share of the job's skills found in the resume (spaCy PhraseMatcher over the taxonomy) |
| Experience relevance | 25% | For each job requirement, cosine similarity to the closest resume line (all-MiniLM-L6-v2 embeddings), plus years of experience vs. the job's ask |
| Impact | 15% | Bullets with numbers, strong opening verbs (part-of-speech tags + lemmas), no weak phrases like "responsible for" |
| Keywords / ATS | 15% | Job keywords present word-for-word + ATS check pass rate |
| Clarity and format | 10% | Length, bullet length, standard sections, weak-phrase rate |

Scoring is deterministic and takes about **0.1 seconds**. LLM rewrites add about 10–15 seconds on an Apple M-series laptop.

## Project structure

```
├── index.html               Page structure
├── css/styles.css           Dark futuristic theme
├── js/                      Frontend modules
│   ├── main.js              Wires up the form, engine status and buttons
│   ├── ai.js                Calls the backend API
│   ├── parser.js            PDF / DOCX / TXT → text (in the browser)
│   ├── render.js            Draws the report
│   ├── scene.js, tilt.js    Three.js 3D background, panel tilt
│   └── scoring.js, utils.js, sample-data.js
├── backend/
│   ├── app/
│   │   ├── main.py          FastAPI app: /api/analyze, /api/health, serves the frontend
│   │   ├── analyzer.py      The pipeline, step by step
│   │   ├── text.py          Sections, bullets, contacts, dates, years (regex)
│   │   ├── skills.py        Skill extraction (spaCy PhraseMatcher)
│   │   ├── nlp.py           Loads spaCy + the embedding model (ONNX via fastembed)
│   │   ├── scoring.py       The five sub-scores and weights
│   │   ├── ats.py           ATS checks
│   │   ├── feedback.py      Strengths, weaknesses, next actions
│   │   ├── rewrite.py       Ollama rewrites + guardrails + template fallback
│   │   └── ratelimit.py     Per-IP request limit for the public demo
│   ├── data/skills.json     Skills taxonomy (edit to add skills)
│   ├── tests/               pytest suite (19 tests)
│   └── pyproject.toml       Python dependencies (managed with uv)
├── privacy.html             Privacy page
├── deploy/huggingface/      Dockerfile + Space card for the hosted backend
├── .github/workflows/       Tests on every push; deploy to Hugging Face
├── vercel.json              Vercel settings for the hosted frontend
└── docs/                    BRD (Markdown + PDF), screenshots
```

## Running it locally

You need [uv](https://docs.astral.sh/uv/) (Python package manager). [Ollama](https://ollama.com/) is optional, for LLM rewrites.

```bash
git clone https://github.com/noobansh356/ai-resume-analyzer.git
cd ai-resume-analyzer/backend

# 1. install Python 3.12 + dependencies (first run downloads ~250 MB)
uv sync

# 2. optional: local LLM for rewrites
brew install ollama          # or download from ollama.com
ollama serve &               # start it (skip if the Ollama app is already running)
ollama pull llama3.2:3b      # ~2 GB, one time

# 3. start the app (serves the API and the website)
uv run uvicorn app.main:app --reload
```

Open **http://localhost:8000**. The status line under the form shows whether the local LLM is ready. The first start also downloads the embedding model (~90 MB).

**Run the tests:**

```bash
cd backend
uv run pytest
```

### API

`POST /api/analyze`

```json
{ "resume": "plain text…", "jd": "job description…", "role": "Data Analyst", "use_llm": true }
```

Returns the report: `overall_score`, `verdict_band`, `sub_scores`, `skills`, `strengths`, `weaknesses`, `rewrites`, `ats_checks`, `next_actions` and `engine` (what ran and how long it took). Interactive docs: http://localhost:8000/docs.

`GET /api/health` reports whether the NLP models and Ollama are ready.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama runs |
| `OLLAMA_MODEL` | `llama3.2:3b` | Any Ollama model, e.g. `qwen2.5:7b` for better rewrites |
| `OLLAMA_TIMEOUT` | `60` | Seconds to wait for rewrites |
| `LLM_ENABLED` | `true` | `false` turns off LLM rewrites (the public demo uses rule-based rewrites) |
| `RATE_LIMIT` | `10` | Analyses per IP per minute |
| `ALLOWED_ORIGINS` | `*` | CORS origins, comma-separated, if the frontend is hosted separately |
| `FRONTEND_DIR` | repo root | Folder with `index.html`, `css/` and `js/` to serve |

## Deployment (free)

The public demo runs on two free tiers:

| Part | Host | How it deploys |
| --- | --- | --- |
| Website (`index.html`, `css/`, `js/`) | Vercel | Vercel imports this repo and redeploys on every push |
| API (`backend/`) | Hugging Face Spaces (Docker, CPU basic) | `.github/workflows/deploy-space.yml` uploads it on every push |

The hosted API uses NLP scoring and rule-based rewrites (`LLM_ENABLED=false`). A 3B model is too slow on a free CPU, so Llama rewrites stay a local feature. A free Space sleeps after 48 hours without visitors; the page shows "waking up" and retries until it is back (about a minute).

**One-time setup**

1. Create a Hugging Face account and an access token with *write* permission (Settings → Access Tokens).
2. Add it to this repo: `gh secret set HF_TOKEN` (paste the token when asked), then `gh variable set HF_SPACE --body "<hf-username>/resume-analyzer"`.
3. Run the deploy workflow: `gh workflow run deploy-space.yml`. The Space builds in about 5 minutes at `https://<hf-username>-resume-analyzer.hf.space`. That URL alone is a working copy of the full app.
4. Put that URL in `index.html`: `<meta name="api-base" content="https://<hf-username>-resume-analyzer.hf.space">`.
5. On vercel.com, sign in with GitHub, *Add New → Project*, pick this repo, keep the defaults (no framework, no build command) and deploy.
6. In the Space settings, add the variable `ALLOWED_ORIGINS=https://<your-project>.vercel.app` so only your site can call the API.

## Tech stack

| Part | Technology |
| --- | --- |
| Frontend | HTML, CSS, JavaScript (ES modules), Three.js, PDF.js, Mammoth.js |
| Backend | Python 3.12, FastAPI, Uvicorn, uv |
| NLP | spaCy (`en_core_web_sm`), `all-MiniLM-L6-v2` embeddings (fastembed, ONNX) |
| Generative AI | Ollama + Llama 3.2 3B (local, optional) |
| Tests | pytest, GitHub Actions |
| Hosting | Vercel (frontend), Hugging Face Spaces (API) |

## Roadmap

- [x] BRD and design
- [x] 3D frontend with in-browser file parsing
- [x] Hybrid engine: NLP scoring + local LLM rewrites
- [x] Test suite
- [x] Docker image and free hosting setup
- [ ] Part of a wider Student Toolkit
- [ ] Export report as PDF
- [ ] Bigger skills taxonomy (ESCO)
- [ ] Recruiter mode: rank many resumes against one job

See the Business Requirements Document for the full requirements and scoring design: [Markdown](docs/BRD.md) · [PDF](docs/BRD.pdf).

## License

[MIT](LICENSE)

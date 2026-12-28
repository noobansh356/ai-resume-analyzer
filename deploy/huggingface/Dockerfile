# Image for the Hugging Face Space (free CPU tier). The GitHub Action copies this file,
# the backend and the frontend into the Space; the paths below are relative to the Space root.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.15 /uv /usr/local/bin/uv

# Hugging Face runs containers as user 1000
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/app/.venv/bin:$PATH \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    LLM_ENABLED=false \
    FRONTEND_DIR=/home/user/app/web \
    RATE_LIMIT=10 \
    FASTEMBED_CACHE_PATH=/home/user/.cache/fastembed
WORKDIR /home/user/app

# 1. dependencies first (cached between deploys unless they change)
COPY --chown=user backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --frozen --no-dev

# 2. the app and the frontend it serves
COPY --chown=user backend/app ./app
COPY --chown=user backend/data ./data
COPY --chown=user index.html privacy.html ./web/
COPY --chown=user css ./web/css
COPY --chown=user js ./web/js

# 3. download the models now, so the first visitor doesn't wait for them
RUN python -c "from app.nlp import warm_up; warm_up()"

EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]

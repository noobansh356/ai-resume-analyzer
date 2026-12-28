// Talks to our own backend (backend/app/main.py).
// The backend runs the NLP pipeline (spaCy + sentence embeddings + rule-based scoring)
// and, if Ollama is running, a local LLM for bullet rewrites. No third-party AI service is used.

// Where the API lives. Empty = same server that served this page (the default when you run
// the backend, which also serves the frontend). To host the frontend elsewhere, set
// <meta name="api-base" content="https://your-backend.example.com"> in index.html.
const API_BASE = (document.querySelector('meta[name="api-base"]')?.content || '').replace(/\/$/, '');

/** Asks the backend whether it's up and whether the local LLM is ready. Returns null if unreachable. */
export async function getHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`, { cache: 'no-store' });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}

/** Friendly messages for the errors the analysis can hit. */
export function errorMessage(err) {
  switch (err?.code) {
    case 'offline':
      return "Can't reach the analysis server. Start it with: cd backend && uv run uvicorn app.main:app — then reload this page.";
    case 'invalid':
      return err.message || 'The resume text is too short or too long to analyze.';
    default:
      return 'Something went wrong with the analysis. Your inputs are kept; click Analyze to retry.';
  }
}

/** Sends the resume (and JD) to the backend and returns the report object. */
export async function analyzeResume({ resume, jd, role, useLlm }) {
  let res;
  try {
    res = await fetch(`${API_BASE}/api/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ resume, jd, role, use_llm: useLlm }),
    });
  } catch {
    throw { code: 'offline' };
  }
  if (res.status === 422) {
    throw { code: 'invalid', message: 'The resume must be between 50 and 30,000 characters.' };
  }
  if (!res.ok) throw { code: 'server' };
  return res.json();
}

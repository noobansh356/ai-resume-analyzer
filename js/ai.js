// Talks to our own backend (backend/app/main.py).
// The backend runs the NLP pipeline (spaCy + sentence embeddings + rule-based scoring)
// and, if Ollama is running, a local LLM for bullet rewrites. No third-party AI service is used.

// Where the API lives. Empty = the same server that served this page (local runs and the
// Hugging Face Space serve the frontend themselves). On Vercel, index.html's
// <meta name="api-base"> points at the Hugging Face Space.
const META_BASE = (document.querySelector('meta[name="api-base"]')?.content || '').replace(/\/$/, '');
const SAME_ORIGIN = ['localhost', '127.0.0.1'].includes(location.hostname) || location.hostname.endsWith('.hf.space');
const API_BASE = SAME_ORIGIN ? '' : META_BASE;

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
      return SAME_ORIGIN
        ? "Can't reach the analysis server. Start it with: cd backend && uv run uvicorn app.main:app — then reload."
        : 'The analysis server is waking up (free hosting sleeps when idle). Wait about a minute and try again.';
    case 'busy':
      return 'Too many analyses from you in the last minute. Please wait a moment and try again.';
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
  if (res.status === 429) throw { code: 'busy' };
  if (!res.ok) throw { code: 'server' };
  return res.json();
}

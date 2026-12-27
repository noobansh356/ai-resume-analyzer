// Talks to Claude.
// When the page is opened on claude.ai, it gets Claude through the built-in "sample" capability
// (window.claude.use('sample')), so no API key or backend is needed.

import { buildPrompt, parseReport, RETRY_NOTE } from './prompt.js';

let claudePromise = null;

/** Resolves to the Claude function, or null if this page isn't running on claude.ai. */
export function getClaude() {
  if (!claudePromise) {
    claudePromise = window.claude?.use ? window.claude.use('sample').catch(() => null) : Promise.resolve(null);
  }
  return claudePromise;
}

/** Friendly messages for the error codes the capability can return. */
export function errorMessage(err) {
  switch (err?.code) {
    case 'unavailable':
      return "AI analysis isn't available here. Open this page on claude.ai while signed in, then try again.";
    case 'not_granted':
      return "AI access wasn't allowed for this page. Allow it when asked, then try again.";
    case 'rate_limited':
      return 'Too many analyses right now. Wait a minute and click Analyze again.';
    default:
      return 'Something went wrong with the analysis. Your inputs are kept; click Analyze to retry.';
  }
}

/**
 * Sends the resume (and JD) to Claude and returns the parsed report object.
 * Retries once if the reply isn't valid JSON.
 */
export async function analyzeResume({ resume, jd, role }) {
  const claude = await getClaude();
  if (!claude) throw { code: 'unavailable' };

  const prompt = buildPrompt({ resume, jd, role });

  for (let attempt = 0; attempt < 2; attempt++) {
    const reply = await claude(attempt === 0 ? prompt : prompt + RETRY_NOTE, { modelTier: 'default', cache: false });
    try {
      return parseReport(reply.text);
    } catch {
      // fall through to the retry
    }
  }
  throw { code: 'bad_format' };
}

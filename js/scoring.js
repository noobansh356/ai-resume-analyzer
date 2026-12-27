// Turns Claude's five sub-scores into one overall score with fixed weights,
// so the overall number is always consistent with the breakdown.

export const WEIGHTS = {
  'Skills match': 0.35,
  'Experience relevance': 0.25,
  Impact: 0.15,
  'Keywords / ATS': 0.15,
  'Clarity and format': 0.1,
};

/** Keeps a score a whole number between 0 and 100. */
export const clamp = (n) => Math.max(0, Math.min(100, Math.round(Number(n) || 0)));

export function overallScore(subScores) {
  let total = 0;
  let weightSum = 0;
  for (const s of subScores) {
    const w = WEIGHTS[s.name] ?? 0.2; // unknown names get an even share
    total += clamp(s.score) * w;
    weightSum += w;
  }
  return clamp(total / (weightSum || 1));
}

/** Score bands from the BRD. */
export const bandOf = (n) =>
  n >= 85 ? 'Excellent match' : n >= 70 ? 'Strong match' : n >= 50 ? 'Partial match' : 'Weak match';

/** Colour for a score: lime (excellent), cyan (strong), amber (partial), magenta (weak). */
export const toneOf = (n) => (n >= 85 ? '#b6ff3c' : n >= 70 ? '#3cf2ff' : n >= 50 ? '#ffc53d' : '#ff3d9a');

"""The five sub-scores (0-100) and the weighted overall score.

| Sub-score            | Weight | How it is measured                                                   |
|----------------------|--------|----------------------------------------------------------------------|
| Skills match         | 35%    | share of the JD's skills found in the resume (taxonomy match)         |
| Experience relevance | 25%    | embedding similarity of resume lines to JD requirements + years       |
| Impact               | 15%    | bullets with numbers, strong action verbs, no weak phrases            |
| Keywords / ATS       | 15%    | JD keywords present verbatim + ATS check pass rate                    |
| Clarity and format   | 10%    | length, bullet length, sections present, weak-phrase rate             |
"""

import re
from dataclasses import dataclass

import numpy as np

from .nlp import get_nlp, similarity_matrix
from .text import ResumeText

WEIGHTS = {
    "Skills match": 0.35,
    "Experience relevance": 0.25,
    "Impact": 0.15,
    "Keywords / ATS": 0.15,
    "Clarity and format": 0.10,
}

WEAK_PHRASES = [
    "responsible for", "worked on", "helped", "assisted", "was part of", "were part of", "involved in",
    "duties included", "tasked with", "participated in", "did ", "handled", "in charge of", "worked with",
]
WEAK_VERBS = {"help", "assist", "work", "do", "handle", "participate", "involve", "be", "have", "get", "make", "try"}
STRONG_VERBS = {
    "achieve", "analyze", "architect", "automate", "boost", "build", "champion", "consolidate", "create", "cut",
    "deliver", "design", "develop", "drive", "engineer", "establish", "expand", "generate", "grow", "implement",
    "improve", "increase", "launch", "lead", "manage", "mentor", "migrate", "optimize", "own", "pioneer", "redesign",
    "reduce", "refactor", "resolve", "scale", "ship", "spearhead", "streamline", "transform", "win", "write",
    "coordinate", "negotiate", "present", "research", "test", "train", "deploy", "integrate", "model", "forecast",
}
IRREGULAR_PAST = {"led": "lead", "built": "build", "wrote": "write", "grew": "grow", "drove": "drive", "won": "win",
                  "cut": "cut", "ran": "run", "made": "make", "did": "do", "got": "get", "had": "have", "was": "be"}
NUMBER_RE = re.compile(r"\d|%|₹|\$|€|£|\bx\d|\d+x\b", re.I)


def clamp(n: float) -> int:
    return int(round(max(0.0, min(100.0, n))))


def band_of(score: int) -> str:
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Strong"
    if score >= 50:
        return "Partial"
    return "Weak"


def overall(sub_scores: list[dict]) -> int:
    total = sum(WEIGHTS.get(s["name"], 0) * s["score"] for s in sub_scores)
    weight = sum(WEIGHTS.get(s["name"], 0) for s in sub_scores) or 1
    return clamp(total / weight)


# ---------- bullets ----------

@dataclass
class BulletReport:
    text: str
    has_number: bool
    strong_verb: bool
    weak_phrase: str | None
    score: float  # 0..1


def verb_base(word: str, lemma: str) -> str:
    """Base form of an opening verb. spaCy's small model sometimes tags a sentence-initial
    'Reduced' as an adjective, so we also try simple past-tense rules."""
    w = word.lower()
    for candidate in (lemma.lower(), IRREGULAR_PAST.get(w, ""), w, w[:-2], w[:-1], w[:-3] + "y"):
        if candidate in STRONG_VERBS or candidate in WEAK_VERBS:
            return candidate
    return lemma.lower()


def analyze_bullets(bullets: list[str]) -> list[BulletReport]:
    """Scores each bullet. spaCy's part-of-speech tags and lemmas tell us if it opens with a verb."""
    nlp = get_nlp()
    reports = []
    for text, doc in zip(bullets, nlp.pipe(bullets)):
        lower = text.lower()
        weak = next((p.strip() for p in WEAK_PHRASES if lower.startswith(p) or f" {p}" in f" {lower[:40]}"), None)
        first = next((t for t in doc if not t.is_punct), None)
        lemma = verb_base(first.text, first.lemma_) if first else ""
        opens_with_verb = bool(first) and (first.pos_ == "VERB" or lemma in STRONG_VERBS)
        strong = opens_with_verb and lemma not in WEAK_VERBS and weak is None
        has_number = bool(NUMBER_RE.search(text))
        score = 0.5 * has_number + 0.35 * strong + 0.15 * (weak is None)
        reports.append(BulletReport(text, has_number, strong, weak, score))
    return reports


# ---------- sub-scores ----------

def skills_score(matched: int, jd_total: int, resume_total: int, has_jd: bool) -> tuple[int, str]:
    if has_jd and jd_total:
        score = 100 * matched / jd_total
        return clamp(score), f"Found {matched} of the {jd_total} skills this job asks for."
    # no JD (or a JD with no recognisable skills): reward a broad, specific skill set
    score = 35 + 5 * resume_total
    return clamp(score), f"{resume_total} recognised skills listed; aim for 10-20 specific, relevant ones."


def experience_score(resume: ResumeText, jd_lines: list[str], years: float, required: int | None) -> tuple[int, str, float]:
    """Semantic coverage: for each JD requirement, how close is the best-matching resume line?

    Cosine similarity of MiniLM embeddings is roughly 0.2 for unrelated text and 0.7+ for
    the same idea in different words, so it is rescaled from [0.25, 0.65] to [0, 1].
    """
    resume_lines = resume.bullets or resume.lines
    if jd_lines and resume_lines:
        sims = similarity_matrix(jd_lines, resume_lines)
        best = sims.max(axis=1)
        coverage = float(np.clip((best - 0.25) / 0.40, 0, 1).mean())
    else:
        coverage = min(1.0, len(resume.bullets) / 12) * 0.8 + (0.2 if years >= 1 else 0)

    if required:
        years_ratio = min(1.0, years / required) if years else 0.4
        score = 100 * (0.75 * coverage + 0.25 * years_ratio)
        years_note = f" Resume shows about {years:g} years vs {required}+ asked." if years else ""
    else:
        score = 100 * coverage
        years_note = f" About {years:g} years of experience found." if years else ""

    if jd_lines:
        note = f"Your experience covers about {round(coverage * 100)}% of the job's requirements.{years_note}"
    else:
        note = f"{len(resume.bullets)} experience bullets found.{years_note}"
    return clamp(score), note.strip(), coverage


def impact_score(reports: list[BulletReport]) -> tuple[int, str]:
    if not reports:
        return 30, "No bullet points found; use bullets to list achievements."
    numbered = sum(r.has_number for r in reports)
    strong = sum(r.strong_verb for r in reports)
    score = 100 * sum(r.score for r in reports) / len(reports)
    return clamp(score), f"{numbered} of {len(reports)} bullets have numbers; {strong} open with a strong action verb."


def jd_keywords(jd: str, jd_skills: list[str], limit: int = 15) -> list[str]:
    """JD skills plus its most repeated noun phrases (e.g. 'stakeholder communication')."""
    if not jd.strip():
        return []
    doc = get_nlp()(jd)
    counts: dict[str, int] = {}
    for chunk in doc.noun_chunks:
        words = [t.lemma_.lower() for t in chunk if not (t.is_stop or t.is_punct or t.like_num)]
        phrase = " ".join(words)
        if 1 <= len(words) <= 3 and len(phrase) > 2:
            counts[phrase] = counts.get(phrase, 0) + 1
    repeated = [p for p, c in sorted(counts.items(), key=lambda kv: -kv[1]) if c >= 2]
    keywords = list(dict.fromkeys(jd_skills + repeated))
    return keywords[:limit]


def keyword_score(resume_text: str, keywords: list[str], ats_pass_rate: float) -> tuple[int, str, list[str]]:
    lower = resume_text.lower()
    missing = [k for k in keywords if k.lower() not in lower]
    if keywords:
        found = len(keywords) - len(missing)
        score = 60 * found / len(keywords) + 40 * ats_pass_rate
        note = f"{found} of {len(keywords)} key terms from the job appear word-for-word."
    else:
        score = 100 * ats_pass_rate
        note = f"{round(ats_pass_rate * 100)}% of ATS checks passed."
    return clamp(score), note, missing


def clarity_score(resume: ResumeText, reports: list[BulletReport]) -> tuple[int, str]:
    words = resume.words
    if 350 <= words <= 900:
        length = 1.0
    elif words < 350:
        length = max(0.2, words / 350)
    else:
        length = max(0.4, 1 - (words - 900) / 1200)

    lengths = [len(r.text.split()) for r in reports] or [0]
    avg = sum(lengths) / len(lengths)
    bullet_len = 1.0 if 8 <= avg <= 28 else 0.6

    core = ["experience", "education", "skills"]
    sections = sum(resume.sections.get(s, False) for s in core) / len(core)
    weak_rate = sum(r.weak_phrase is not None for r in reports) / len(reports) if reports else 0.5

    score = 100 * (0.3 * length + 0.2 * bullet_len + 0.3 * sections + 0.2 * (1 - weak_rate))
    return clamp(score), f"{words} words, average bullet {avg:.0f} words, {round(sections * 3)} of 3 core sections."

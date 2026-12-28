"""The pipeline: resume text + JD in, the full report out.

    parse text -> extract skills -> score bullets -> embeddings -> ATS checks
               -> five sub-scores -> overall score -> feedback -> rewrites (LLM or templates)
"""

import re
import time

from . import ats, feedback, scoring
from .nlp import get_nlp
from .rewrite import rewrite
from .skills import compare, extract_skills
from .text import jd_required_years, jd_requirement_lines, parse_resume, resume_years


def _candidate(lines: list[str], years: float) -> dict:
    """Name = first short line that looks like a name (spaCy PERSON or 2-4 capitalised words)."""
    name, headline = "", ""
    nlp = get_nlp()
    for i, line in enumerate(lines[:4]):
        if re.search(r"[@\d|/]", line) or len(line.split()) > 5:
            continue
        doc = nlp(line)
        looks_like_name = any(e.label_ == "PERSON" for e in doc.ents) or (
            2 <= len(line.split()) <= 4 and all(w[:1].isupper() for w in line.split())
        )
        if looks_like_name:
            name = line
            if i + 1 < len(lines):
                headline = re.split(r"\s[·|•]\s|,", lines[i + 1])[0].strip()
            break
    return {"name": name, "headline": headline if len(headline) < 60 else "", "years_experience": years}


def analyze(resume_text: str, jd: str = "", role: str = "", use_llm: bool = True) -> dict:
    started = time.perf_counter()
    resume = parse_resume(resume_text)
    has_jd = len(jd.strip()) > 0
    # with no JD, a target role still gives us something to compare skills against
    reference = jd if has_jd else role

    resume_skills = extract_skills(resume.raw)
    jd_skills = extract_skills(reference)
    skills = compare(resume_skills, jd_skills)
    if not has_jd:
        skills = {"matched": [], "missing": [], "bonus": resume_skills[:12]}

    reports = scoring.analyze_bullets(resume.bullets)
    checks = ats.run_checks(resume)
    years = resume_years(resume.raw)
    required = jd_required_years(jd) if has_jd else None
    jd_lines = jd_requirement_lines(jd) if has_jd else []

    s_score, s_note = scoring.skills_score(len(skills["matched"]), len(jd_skills), len(resume_skills), has_jd)
    e_score, e_note, coverage = scoring.experience_score(resume, jd_lines, years, required)
    i_score, i_note = scoring.impact_score(reports)
    keywords = scoring.jd_keywords(jd, jd_skills) if has_jd else []
    k_score, k_note, missing_keywords = scoring.keyword_score(resume.raw, keywords, ats.pass_rate(checks))
    c_score, c_note = scoring.clarity_score(resume, reports)

    sub_scores = [
        {"name": "Skills match", "score": s_score, "note": s_note},
        {"name": "Experience relevance", "score": e_score, "note": e_note},
        {"name": "Impact", "score": i_score, "note": i_note},
        {"name": "Keywords / ATS", "score": k_score, "note": k_note},
        {"name": "Clarity and format", "score": c_score, "note": c_note},
    ]
    overall = scoring.overall(sub_scores)
    band = scoring.band_of(overall)
    subs = {s["name"]: s for s in sub_scores}

    fb = feedback.build(subs=subs, skills=skills, reports=reports, checks=checks, missing_keywords=missing_keywords,
                        coverage=coverage if has_jd else None, years=years, required=required, has_jd=has_jd)
    rewrites, rewrite_engine = rewrite(reports, role, use_llm)

    return {
        "candidate": _candidate(resume.lines, years),
        "overall_score": overall,
        "verdict_band": band,
        "summary": feedback.summary(overall=overall, band=band, skills=skills,
                                    coverage=coverage if has_jd else None, has_jd=has_jd, reports=reports),
        "sub_scores": sub_scores,
        "skills": skills,
        **fb,
        "rewrites": rewrites,
        "ats_checks": checks,
        "engine": {
            "analysis": "spaCy en_core_web_sm + all-MiniLM-L6-v2 embeddings + rule-based scoring",
            "rewrites": rewrite_engine,
            "ms": round((time.perf_counter() - started) * 1000),
        },
    }

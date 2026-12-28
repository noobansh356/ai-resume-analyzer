"""Tests for the NLP pipeline. Run from the backend folder: uv run pytest

The LLM is never called here (use_llm=False), so tests are fast and need no Ollama.
"""

import pytest
from fastapi.testclient import TestClient

from app import ats, scoring
from app.analyzer import analyze
from app.main import app
from app.ratelimit import RateLimiter
from app.rewrite import _guard_numbers, template_rewrite
from app.skills import compare, extract_skills
from app.text import jd_required_years, parse_resume, resume_years

RESUME = """Priya Sharma
Software Engineer · priya.sharma@example.com · +91 98765 43210 · linkedin.com/in/priya-example

SUMMARY
Backend engineer with 3 years of experience building APIs in Python.

EXPERIENCE
Software Engineer, Acme Corp — Jan 2022 to Present
- Built REST APIs in FastAPI serving 2 million requests a day
- Reduced query latency by 40% by adding Redis caching
- Responsible for writing unit tests
- Worked on Docker images for deployment

EDUCATION
B.Tech Computer Science, 2021

SKILLS
Python, FastAPI, PostgreSQL, Redis, Docker, Git
"""

JD = """Backend Engineer
- Design and build REST APIs in Python
- 3+ years of experience
- Experience with Kubernetes, AWS and PostgreSQL
- Write unit tests and take part in code review
"""


# ---------- text ----------

def test_sections_and_bullets():
    r = parse_resume(RESUME)
    assert r.sections["experience"] and r.sections["education"] and r.sections["skills"]
    assert len(r.bullets) == 4
    assert r.bullets[0].startswith("Built REST APIs")


def test_years():
    assert resume_years(RESUME) == 3.0  # explicit "3 years of experience" wins
    assert resume_years("Analyst, X — Jun 2019 to Jun 2023\nEDUCATION\nB.Sc 2015 - 2018") == 4.0
    assert jd_required_years(JD) == 3
    assert jd_required_years("No experience needed") is None


# ---------- skills ----------

def test_skill_aliases_are_canonical():
    assert extract_skills("Built apps in ReactJS and node.js on k8s") == ["React", "Node.js", "Kubernetes"]


def test_ambiguous_short_names_need_exact_case():
    assert "Go" not in extract_skills("I go to the office and r u ok")
    assert "Go" in extract_skills("Services written in Go and Rust")


def test_longest_match_wins():
    skills = extract_skills("Excellent stakeholder communication")
    assert skills == ["Stakeholder communication"]


def test_compare():
    result = compare(["Python", "Docker", "Git"], ["Python", "Kubernetes"])
    assert result["matched"] == ["Python"]
    assert result["missing"] == ["Kubernetes"]
    assert set(result["bonus"]) == {"Docker", "Git"}


# ---------- scoring ----------

def test_bullet_analysis():
    reports = scoring.analyze_bullets(["Reduced costs by 30% by migrating to AWS", "Responsible for reports"])
    strong, weak = reports
    assert strong.has_number and strong.strong_verb and strong.weak_phrase is None
    assert not weak.has_number and weak.weak_phrase == "responsible for"
    assert strong.score > weak.score


def test_overall_uses_weights():
    subs = [{"name": n, "score": 100} for n in scoring.WEIGHTS]
    assert scoring.overall(subs) == 100
    subs[0]["score"] = 0  # skills match is 35%
    assert scoring.overall(subs) == 65


@pytest.mark.parametrize("score,band", [(90, "Excellent"), (70, "Strong"), (55, "Partial"), (10, "Weak")])
def test_bands(score, band):
    assert scoring.band_of(score) == band


# ---------- ATS ----------

def test_ats_flags_missing_contact():
    checks = {c["check"]: c["status"] for c in ats.run_checks(parse_resume("EXPERIENCE\n- did things " * 30))}
    assert checks["Contact details"] == "fail"
    assert checks["LinkedIn profile"] == "warn"


# ---------- rewrites ----------

def test_template_rewrite_replaces_weak_opener():
    report = scoring.analyze_bullets(["Responsible for writing unit tests"])[0]
    out = template_rewrite(report)
    assert out["improved"].startswith("Owned writing unit tests")
    assert "[X" in out["improved"]  # placeholder for a missing result


def test_number_guard_blocks_invented_metrics():
    assert _guard_numbers("Cut costs by 30%", "Cut costs by 30% saving 2 hours") == "Cut costs by 30% saving [X] hours"


# ---------- whole pipeline + API ----------

def test_analyze_with_jd():
    out = analyze(RESUME, JD, "Backend Engineer", use_llm=False)
    assert 0 <= out["overall_score"] <= 100
    assert "Kubernetes" in out["skills"]["missing"]
    assert "Python" in out["skills"]["matched"]
    assert len(out["sub_scores"]) == 5
    assert out["engine"]["rewrites"] == "templates"
    assert out["candidate"]["name"] == "Priya Sharma"


def test_analyze_without_jd():
    out = analyze(RESUME, "", "", use_llm=False)
    assert out["skills"]["matched"] == [] and out["skills"]["missing"] == []
    assert out["skills"]["bonus"]


def test_api():
    with TestClient(app) as client:
        assert client.get("/api/health").json()["status"] == "ok"
        res = client.post("/api/analyze", json={"resume": RESUME, "jd": JD, "use_llm": False})
        assert res.status_code == 200 and "overall_score" in res.json()
        assert client.post("/api/analyze", json={"resume": "too short"}).status_code == 422
        assert client.get("/backend/app/main.py").status_code == 404  # source is never served


def test_rate_limiter():
    limiter = RateLimiter(per_minute=2)
    assert limiter.allow("a", now=0) and limiter.allow("a", now=1)
    assert not limiter.allow("a", now=2)  # third in the same minute is blocked
    assert limiter.allow("b", now=2)  # other visitors are unaffected
    assert limiter.allow("a", now=62)  # the window has moved on

"""Bullet rewrites: a local LLM through Ollama when it's running, rule-based templates when not.

The LLM is the ONLY generative part of the system and it is optional. Guardrail: any number
the model writes that wasn't in the original bullet is replaced with a [X] placeholder, so
the rewrite can never invent a metric.
"""

import json
import os
import re

import httpx

from .scoring import BulletReport

LLM_ENABLED = os.getenv("LLM_ENABLED", "true").lower() not in {"0", "false", "no"}
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
TIMEOUT_S = float(os.getenv("OLLAMA_TIMEOUT", "60"))

# weak opening -> stronger verb used by the template fallback
OPENERS = [
    (r"^(was |were )?responsible for (making|creating|preparing)\s+", "Produced "),
    (r"^(was |were )?responsible for\s+", "Owned "),
    (r"^worked on (building|creating|developing)?\s*", "Built "),
    (r"^worked with\s+", "Partnered with "),
    (r"^helped (the )?(team|teams)? ?(with|to|in)?\s*", "Supported the team by delivering "),
    (r"^assisted (in|with)?\s*", "Supported "),
    (r"^(was|were) part of (a |the )?", "Contributed to a "),
    (r"^(was |were )?involved in\s+", "Contributed to "),
    (r"^did (an |the )?analysis of\s+", "Analyzed "),
    (r"^did\s+", "Completed "),
    (r"^participated in\s+", "Took part in "),
    (r"^handled\s+", "Managed "),
    (r"^tasked with\s+", "Led "),
]


def pick_weakest(reports: list[BulletReport], limit: int = 4) -> list[BulletReport]:
    weak = [r for r in reports if r.score < 0.85]
    return sorted(weak, key=lambda r: r.score)[:limit]


def _guard_numbers(original: str, improved: str) -> str:
    """Replace numbers that are not in the original with [X] so no metric is invented."""
    allowed = set(re.findall(r"\d+(?:\.\d+)?", original))
    guarded = re.sub(r"\d+(?:\.\d+)?", lambda m: m.group() if m.group() in allowed else "[X]", improved)
    return guarded.replace("[[X]]", "[X]")


def template_rewrite(report: BulletReport) -> dict:
    text = report.text.rstrip(".")
    improved = text
    for pattern, verb in OPENERS:
        new = re.sub(pattern, verb, improved, count=1, flags=re.I)
        if new != improved:
            improved = new
            break
    improved = improved[0].upper() + improved[1:]
    reasons = []
    if improved != text:
        reasons.append("opens with a stronger action verb")
    if not report.has_number:
        improved += ", resulting in [X% / number / time saved]"
        reasons.append("adds a placeholder for a measurable result")
    return {
        "original": report.text,
        "improved": improved,
        "why": ("Rewrite " + " and ".join(reasons) + ". Fill in the [ ] with your real figure.") if reasons
        else "Already strong; consider adding scope (team size, users, budget).",
    }


def ollama_status() -> dict:
    """Is Ollama running, and is the model downloaded?"""
    try:
        r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        models = [m["name"] for m in r.json().get("models", [])]
        return {"running": True, "model": OLLAMA_MODEL, "model_ready": any(m.startswith(OLLAMA_MODEL) for m in models)}
    except (httpx.HTTPError, ValueError):
        return {"running": False, "model": OLLAMA_MODEL, "model_ready": False}


PROMPT = """You rewrite resume bullet points so they are stronger, WITHOUT adding anything new.
Rules:
- Only rephrase. Keep every fact; do not add actions, tools, results or claims that are not in the original.
- Start with a specific past-tense verb that matches what the person actually did
  (Built, Produced, Analyzed, Wrote, Automated, Reduced). Never start with Assisted, Helped,
  Worked on, Responsible for, Spearheaded or Led unless the original says they led it.
- Where a result is missing, end with a placeholder like "reducing [X] by [X%]" or "used by [X] people".
- One sentence, at most 28 words. The "why" explains the change in under 15 words.
- Target role: {role}

Example
Original: Helped the team with data cleaning for monthly reports.
Improved: Cleaned and validated data for monthly reports, cutting preparation time by [X hours].
Why: Specific verb instead of "helped", plus a measurable result to fill in.

Return JSON only: {{"rewrites": [{{"original": "...", "improved": "...", "why": "..."}}]}}

Bullets:
{bullets}"""

WEAK_START = re.compile(r"^(assisted|helped|worked|responsible|was |were |involved|participated|spearheaded)", re.I)


def llm_rewrite(reports: list[BulletReport], role: str) -> list[dict]:
    bullets = "\n".join(f"- {r.text}" for r in reports)
    body = {
        "model": OLLAMA_MODEL,
        "prompt": PROMPT.format(role=role or "not specified", bullets=bullets),
        "format": "json",
        "stream": False,
        "options": {"temperature": 0.3},
    }
    r = httpx.post(f"{OLLAMA_URL}/api/generate", json=body, timeout=TIMEOUT_S)
    r.raise_for_status()
    items = json.loads(r.json()["response"]).get("rewrites", [])

    results = []
    for report, item in zip(reports, items):  # trust our own originals, not the model's copy
        improved = str(item.get("improved", "")).strip()
        if not improved or WEAK_START.match(improved):  # model didn't follow the rules: use the template
            results.append(template_rewrite(report))
            continue
        improved = _guard_numbers(report.text, improved)
        if not re.search(r"\d|\[", improved):  # still no result: add a placeholder to fill in
            improved = improved.rstrip(".") + ", resulting in [X% / number / time saved]."
        results.append({
            "original": report.text,
            "improved": improved,
            "why": str(item.get("why", "")).strip() or "Stronger verb and clearer result.",
        })
    results += [template_rewrite(r) for r in reports[len(results):]]
    return results


def rewrite(reports: list[BulletReport], role: str, use_llm: bool) -> tuple[list[dict], str]:
    """Returns (rewrites, engine label)."""
    weakest = pick_weakest(reports)
    if not weakest:
        return [], "none needed"
    if use_llm and ollama_status()["model_ready"]:
        try:
            return llm_rewrite(weakest, role), f"ollama:{OLLAMA_MODEL}"
        except (httpx.HTTPError, ValueError, KeyError, json.JSONDecodeError):
            pass  # fall back to templates
    return [template_rewrite(r) for r in weakest], "templates"

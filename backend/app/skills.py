"""Skill extraction with a spaCy PhraseMatcher over a curated taxonomy (data/skills.json).

Why a taxonomy instead of 'find every noun'? It gives clean, canonical names: 'ReactJS',
'React.js' and 'react' all become 'React', so a resume and a JD can be compared fairly.

Short or ambiguous names ('Go', 'R', 'C', 'Swift', 'Spark') are matched case-sensitively,
so 'go to the office' doesn't count as the Go language.
"""

import json
from functools import lru_cache
from pathlib import Path

from spacy.matcher import PhraseMatcher
from spacy.util import filter_spans

from .nlp import get_nlp

TAXONOMY_PATH = Path(__file__).resolve().parent.parent / "data" / "skills.json"

# matched with exact case only
CASE_SENSITIVE = {"Go", "R", "C", "Swift", "Rust", "Spark", "Lean", "Node", "Torch", "Rails", "Express",
                  "Spring", "Lambda", "CV", "DL", "ML", "TF", "TS", "JS", "UI", "UX", "QA", "S3", "EC2", "Hive",
                  "Sales", "Operations", "Presentation", "Shell", "Oracle", "Sketch", "Looker", "Excel"}

SOFT_SKILL_CATEGORY = "Soft skills"


@lru_cache(maxsize=1)
def load_taxonomy() -> dict[str, dict]:
    """Returns {alias: {"name": canonical, "category": ...}} for every name and alias."""
    data = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    index: dict[str, dict] = {}
    for category, entries in data.items():
        if category.startswith("_"):
            continue
        for entry in entries:
            names = entry if isinstance(entry, list) else [entry]
            for alias in names:
                index[alias] = {"name": names[0], "category": category}
    return index


@lru_cache(maxsize=1)
def _matchers() -> tuple[PhraseMatcher, PhraseMatcher]:
    nlp = get_nlp()
    lower = PhraseMatcher(nlp.vocab, attr="LOWER")
    exact = PhraseMatcher(nlp.vocab, attr="ORTH")
    for alias in load_taxonomy():
        target = exact if alias in CASE_SENSITIVE else lower
        target.add(alias, [nlp.make_doc(alias)])
    return lower, exact


def extract_skills(text: str) -> list[str]:
    """Canonical skill names found in the text, in order of first appearance, no duplicates."""
    if not text.strip():
        return []
    nlp = get_nlp()
    doc = nlp.make_doc(text)  # tokenizer only: fast
    lower, exact = _matchers()
    taxonomy = load_taxonomy()

    spans = [span for matcher in (lower, exact) for span in matcher(doc, as_spans=True)]
    # 'stakeholder communication' should count once, not also as 'communication': keep longest
    spans = filter_spans(spans)

    seen, ordered = set(), []
    for span in sorted(spans, key=lambda s: s.start):
        name = taxonomy[span.label_]["name"]
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def is_soft_skill(name: str) -> bool:
    return any(v["name"] == name and v["category"] == SOFT_SKILL_CATEGORY for v in load_taxonomy().values())


def compare(resume_skills: list[str], jd_skills: list[str]) -> dict[str, list[str]]:
    """Matched = in both, missing = JD only, bonus = resume only (technical first)."""
    resume_set, jd_set = set(resume_skills), set(jd_skills)
    matched = [s for s in jd_skills if s in resume_set]
    missing = [s for s in jd_skills if s not in resume_set]
    bonus = [s for s in resume_skills if s not in jd_set]
    bonus.sort(key=is_soft_skill)  # hard skills first
    return {"matched": matched, "missing": missing, "bonus": bonus[:10]}

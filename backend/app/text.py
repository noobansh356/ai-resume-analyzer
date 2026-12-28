"""Plain-text helpers: sections, bullets, contact details, dates and years of experience.

Everything here is rule-based (regular expressions), so it is fast and easy to test.
"""

import re
from dataclasses import dataclass, field
from datetime import date

BULLET_CHARS = "-•*▪‣◦●○■□➢➤►–—"

SECTION_HEADINGS = {
    "summary": r"(professional\s+)?summary|profile|objective|about(\s+me)?|career\s+objective",
    "experience": r"(work|professional|relevant)?\s*experience|employment(\s+history)?|work\s+history|internships?",
    "education": r"education|academic(s|\s+background)?|qualifications",
    "skills": r"(technical\s+|key\s+|core\s+)?skills|technologies|tech\s+stack|competencies|tools",
    "projects": r"(academic\s+|personal\s+|key\s+)?projects",
    "certifications": r"certifications?|licen[cs]es|courses",
    "achievements": r"achievements|awards|honou?rs|accomplishments",
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}")
LINKEDIN_RE = re.compile(r"linkedin\.com/in/[\w-]+", re.I)
GITHUB_RE = re.compile(r"github\.com/[\w-]+", re.I)

MONTHS = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
DATE_PATTERNS = {
    "Mon YYYY": re.compile(rf"\b{MONTHS}\s+(?:19|20)\d{{2}}\b", re.I),
    "MM/YYYY": re.compile(r"\b(?:0?[1-9]|1[0-2])[/.-](?:19|20)\d{2}\b"),
    "YYYY": re.compile(r"(?<![/\d])\b(?:19|20)\d{2}\b(?![/\d])"),
}
RANGE_RE = re.compile(
    rf"((?:{MONTHS}\s+)?(?:19|20)\d{{2}})\s*(?:-|–|—|to)\s*((?:{MONTHS}\s+)?(?:19|20)\d{{2}}|present|current|now|till\s+date|today)",
    re.I,
)
JD_YEARS_RE = re.compile(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:years?|yrs?)", re.I)


@dataclass
class ResumeText:
    """The resume split into the pieces the scorers need."""

    raw: str
    lines: list[str] = field(default_factory=list)
    sections: dict[str, bool] = field(default_factory=dict)
    bullets: list[str] = field(default_factory=list)
    words: int = 0


def clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    text = re.sub(r"[ \u00a0]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def word_count(text: str) -> int:
    return len(re.findall(r"\b\w[\w'+#./-]*\b", text))


def is_heading(line: str, name: str) -> bool:
    """A heading is a short line that matches a known section name (e.g. 'EXPERIENCE', 'Skills:')."""
    stripped = line.strip().strip(":").strip()
    if not stripped or len(stripped.split()) > 5:
        return False
    return re.fullmatch(SECTION_HEADINGS[name], stripped, re.I) is not None


def find_sections(lines: list[str]) -> dict[str, bool]:
    return {name: any(is_heading(line, name) for line in lines) for name in SECTION_HEADINGS}


def strip_bullet(line: str) -> str:
    return line.lstrip(BULLET_CHARS + " ").strip()


def extract_bullets(lines: list[str]) -> list[str]:
    """Lines that start with a bullet symbol; if a resume uses none, fall back to long sentences."""
    bullets = [strip_bullet(line) for line in lines if line[:1] in BULLET_CHARS or re.match(r"^\d+[.)]\s", line)]
    bullets = [b for b in bullets if word_count(b) >= 4]
    if bullets:
        return bullets
    return [line for line in lines if word_count(line) >= 8 and not EMAIL_RE.search(line)]


def parse_resume(text: str) -> ResumeText:
    text = clean(text)
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return ResumeText(
        raw=text,
        lines=lines,
        sections=find_sections(lines),
        bullets=extract_bullets(lines),
        words=word_count(text),
    )


def contacts(text: str) -> dict[str, bool]:
    phone_found = any(len(re.sub(r"\D", "", m)) >= 10 for m in PHONE_RE.findall(text))
    return {
        "email": bool(EMAIL_RE.search(text)),
        "phone": phone_found,
        "linkedin": bool(LINKEDIN_RE.search(text)),
        "github": bool(GITHUB_RE.search(text)),
    }


def date_formats(text: str) -> dict[str, int]:
    """How many dates of each style appear. Mixed styles are an ATS warning."""
    counts = {name: len(p.findall(text)) for name, p in DATE_PATTERNS.items()}
    # a 'Mon YYYY' or 'MM/YYYY' date also contains a bare year; don't double count it
    counts["YYYY"] = max(0, counts["YYYY"] - counts["Mon YYYY"])
    return {k: v for k, v in counts.items() if v}


def _year_of(token: str) -> int:
    t = token.lower()
    if t in {"present", "current", "now", "today"} or t.startswith("till"):
        return date.today().year
    return int(re.search(r"(?:19|20)\d{2}", t).group())


def resume_years(text: str) -> float:
    """Years of experience: an explicit '3 years of experience', else the span of date ranges."""
    explicit = re.search(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*years?\s+(?:of\s+)?(?:experience|exp)", text, re.I)
    if explicit:
        return float(explicit.group(1))

    # only count ranges in the experience part, so education dates don't inflate it
    lower = text.lower()
    edu = re.search(r"\n\s*(education|academic)", lower)
    exp_text = text[: edu.start()] if edu else text
    spans = [(_year_of(a), _year_of(b)) for a, b in RANGE_RE.findall(exp_text)]
    spans = [(a, b) for a, b in spans if 1980 <= a <= b <= date.today().year]
    if not spans:
        return 0.0
    return float(max(b for _, b in spans) - min(a for a, _ in spans))


def jd_required_years(jd: str) -> int | None:
    found = [int(n) for n in JD_YEARS_RE.findall(jd) if 0 < int(n) <= 20]
    return min(found) if found else None


def jd_requirement_lines(jd: str) -> list[str]:
    """The JD lines that describe the job (responsibilities, requirements), not headings or fluff."""
    lines = [strip_bullet(line) for line in clean(jd).split("\n")]
    return [line for line in lines if word_count(line) >= 4][:40]

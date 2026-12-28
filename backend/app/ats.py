"""Applicant-tracking-system (ATS) checks: can a machine read and file this resume?

Each check returns pass / warn / fail with a one-line reason. All rule-based.
"""

import re

from .text import ResumeText, contacts, date_formats

ODD_SYMBOLS = re.compile(r"[★☆✓✔✗✘❖◆◇♦♠♣♥➔→⇒©®™]")


def run_checks(resume: ResumeText) -> list[dict]:
    c = contacts(resume.raw)
    s = resume.sections
    checks = []

    def add(check: str, status: str, detail: str):
        checks.append({"check": check, "status": status, "detail": detail})

    add("Readable text", "pass" if resume.words >= 80 else "fail",
        f"{resume.words} words extracted." if resume.words >= 80
        else "Very little text was found. If this is a scanned PDF, export it as a text PDF.")

    if c["email"] and c["phone"]:
        add("Contact details", "pass", "Email and phone number found.")
    else:
        missing = [k for k in ("email", "phone") if not c[k]]
        add("Contact details", "fail", f"No {' or '.join(missing)} found near the top of the resume.")

    add("LinkedIn profile", "pass" if c["linkedin"] else "warn",
        "LinkedIn URL found." if c["linkedin"] else "Add your LinkedIn URL; recruiters check it.")

    core = {"experience": "Experience", "education": "Education", "skills": "Skills"}
    absent = [label for key, label in core.items() if not s.get(key)]
    if not absent:
        add("Standard section headings", "pass", "Experience, Education and Skills headings found.")
    else:
        add("Standard section headings", "fail" if "Experience" in absent else "warn",
            f"Missing a clear heading for: {', '.join(absent)}. ATS systems look for standard names.")

    formats = date_formats(resume.raw)
    if not formats:
        add("Dates", "warn", "No dates found. Add start and end dates to each role.")
    elif len([k for k in formats if k != "YYYY"]) > 1:
        add("Dates", "warn", f"Mixed date styles ({', '.join(formats)}). Pick one, e.g. 'Jun 2023'.")
    else:
        add("Dates", "pass", "Dates use a consistent style.")

    if 350 <= resume.words <= 900:
        add("Length", "pass", f"{resume.words} words: about 1-2 pages.")
    elif resume.words < 350:
        add("Length", "warn", f"Only {resume.words} words. Add detail to your experience and projects.")
    else:
        add("Length", "warn", f"{resume.words} words is long. Trim to the most relevant 2 pages.")

    add("Bullet points", "pass" if len(resume.bullets) >= 5 else "warn",
        f"{len(resume.bullets)} bullets found." if len(resume.bullets) >= 5
        else "Use bullet points for achievements; they are easier to scan.")

    symbols = set(ODD_SYMBOLS.findall(resume.raw))
    add("Special characters", "warn" if symbols else "pass",
        f"Decorative symbols ({' '.join(sorted(symbols))}) can confuse ATS parsers." if symbols
        else "No decorative symbols that could confuse a parser.")

    return checks


def pass_rate(checks: list[dict]) -> float:
    if not checks:
        return 0.0
    points = {"pass": 1.0, "warn": 0.5, "fail": 0.0}
    return sum(points[c["status"]] for c in checks) / len(checks)

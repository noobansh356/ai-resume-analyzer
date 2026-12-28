"""Turns the measurements into human feedback: strengths, weaknesses, next actions and a summary.

Template-based: every sentence is built from a real number or a quote from the resume,
so the feedback can always be traced back to the data.
"""

from .scoring import BulletReport


def _quote(text: str, n: int = 70) -> str:
    return f"“{text if len(text) <= n else text[: n - 1].rstrip() + '…'}”"


def build(*, subs: dict[str, dict], skills: dict, reports: list[BulletReport], checks: list[dict],
          missing_keywords: list[str], coverage: float | None, years: float, required: int | None,
          has_jd: bool) -> dict:
    strengths, weaknesses, actions = [], [], []
    score = {name: s["score"] for name, s in subs.items()}

    # --- skills
    if has_jd and skills["matched"]:
        total = len(skills["matched"]) + len(skills["missing"])
        if score["Skills match"] >= 60:
            strengths.append({"title": "Strong skills overlap",
                              "detail": f"You list {len(skills['matched'])} of {total} skills the job names, including {', '.join(skills['matched'][:4])}."})
    if has_jd and skills["missing"]:
        weaknesses.append({"title": "Missing skills the job asks for",
                           "detail": f"Not found in your resume: {', '.join(skills['missing'][:6])}."})
        actions.append(f"If you have used {', '.join(skills['missing'][:3])}, add them to your Skills section and to a bullet that shows where you used them.")
    if skills["bonus"]:
        strengths.append({"title": "Extra skills you bring",
                          "detail": f"Beyond the job's list you also show {', '.join(skills['bonus'][:4])}."})

    # --- experience
    if coverage is not None:
        if coverage >= 0.6:
            strengths.append({"title": "Relevant experience",
                              "detail": f"Your bullets cover about {round(coverage * 100)}% of the job's responsibilities in meaning, not just keywords."})
        elif coverage < 0.45:
            weaknesses.append({"title": "Experience reads as a weak fit",
                               "detail": f"Only about {round(coverage * 100)}% of the job's responsibilities have a similar line in your resume."})
            actions.append("Rewrite your top bullets using the job description's own language for work you have actually done.")
    if required and years and years < required:
        weaknesses.append({"title": "Fewer years than requested",
                           "detail": f"The job asks for {required}+ years; your resume shows about {years:g}. Highlight scope and ownership to close the gap."})

    # --- impact
    if reports:
        unquantified = [r for r in reports if not r.has_number]
        weak = [r for r in reports if r.weak_phrase]
        strong = [r for r in reports if r.has_number and r.strong_verb]
        if strong:
            strengths.append({"title": "Quantified achievements",
                              "detail": f"{len(strong)} bullets lead with an action verb and a number, e.g. {_quote(strong[0].text)}."})
        if len(unquantified) >= max(2, len(reports) // 2):
            weaknesses.append({"title": "Results aren't quantified",
                               "detail": f"{len(unquantified)} of {len(reports)} bullets have no number, e.g. {_quote(unquantified[0].text)}."})
            actions.append(f"Add a number (%, time saved, revenue, users) to at least {min(len(unquantified), 4)} bullets.")
        if weak:
            weaknesses.append({"title": "Passive, duty-style wording",
                               "detail": f"{len(weak)} bullets start with phrases like “{weak[0].weak_phrase}”, which describe duties rather than results."})
            actions.append("Start each bullet with a strong verb (Built, Led, Reduced, Launched) instead of 'Responsible for' or 'Worked on'.")

    # --- keywords / ATS
    fails = [c for c in checks if c["status"] == "fail"]
    if fails:
        weaknesses.append({"title": "ATS problems", "detail": "; ".join(f"{c['check']}: {c['detail']}" for c in fails[:2])})
        actions.insert(0, f"Fix the ATS issue first: {fails[0]['detail']}")
    elif score["Keywords / ATS"] >= 75:
        strengths.append({"title": "ATS-friendly", "detail": "Standard sections and contact details are easy for tracking systems to read."})
    if has_jd and missing_keywords:
        new_terms = [k for k in missing_keywords if k not in skills.get("missing", [])][:4]
        if new_terms:
            weaknesses.append({"title": "Job keywords missing word-for-word",
                               "detail": f"Terms the job repeats that your resume doesn't use: {', '.join(new_terms)}."})

    # --- clarity
    if score["Clarity and format"] >= 80:
        strengths.append({"title": "Clear structure", "detail": subs["Clarity and format"]["note"]})
    elif score["Clarity and format"] < 60:
        weaknesses.append({"title": "Structure and length", "detail": subs["Clarity and format"]["note"]})

    if not actions:
        actions.append("Tailor your summary's first line to the exact job title you're applying for.")
    actions += ["Ask a friend in the target role to read it in 30 seconds and say what stood out.",
                "Re-run this analysis after editing to check your score improved."]

    if not strengths:
        strengths.append({"title": "A starting point", "detail": "Your resume has the basics in place; the steps below will lift it quickly."})
    if not weaknesses:
        weaknesses.append({"title": "No major gaps", "detail": "Polish wording and add scope (team size, users, budget) to stand out further."})

    return {"strengths": strengths[:5], "weaknesses": weaknesses[:5], "next_actions": actions[:3]}


def summary(*, overall: int, band: str, skills: dict, coverage: float | None, has_jd: bool, reports: list[BulletReport]) -> str:
    parts = []
    if has_jd:
        total = len(skills["matched"]) + len(skills["missing"])
        parts.append(f"{band} match ({overall}/100).")
        if total:
            parts.append(f"You cover {len(skills['matched'])} of {total} skills the job lists")
            parts[-1] += f" and about {round(coverage * 100)}% of its responsibilities." if coverage is not None else "."
        if skills["missing"]:
            parts.append(f"Biggest gaps: {', '.join(skills['missing'][:3])}.")
    else:
        parts.append(f"Overall resume quality: {band.lower()} ({overall}/100).")
    if reports:
        numbered = sum(r.has_number for r in reports)
        parts.append(f"{numbered} of {len(reports)} bullets show measurable results.")
    return " ".join(parts)

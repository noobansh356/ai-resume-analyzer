# AI Resume Analyzer — Business Requirements Document

Version 1.1 (hybrid engine) · December 2026

## Executive summary

The AI Resume Analyzer is a web app that reads a resume and a job description (JD) and returns, in under 30 seconds, a match score, gap analysis and concrete rewrite suggestions. It targets job seekers who apply to many roles and cannot tell why their resume is not getting callbacks.

Version 1 is a single-page, no-login web app with a futuristic 3D interface, backed by the project's own hybrid analysis engine: an NLP pipeline (spaCy, sentence embeddings and rule-based scoring) does all the measuring, and a small local language model (Llama 3.2 3B through Ollama) only rewrites bullet points. No third-party AI service is used. The user uploads a resume (PDF, DOCX or TXT), pastes a JD, and receives a scored, structured report they can act on immediately.

| Item | Value |
| --- | --- |
| Product | AI Resume Analyzer (working name) |
| Document type | Business Requirements Document (BRD) |
| Version | 1.1 (hybrid engine) |
| Release in scope | MVP (v1) |
| Primary user | Individual job seeker |
| Delivery | Hosted web page, desktop and mobile browsers |

## Business objectives and success metrics

The product succeeds if users get an analysis they trust within 30 seconds and act on at least one suggestion.

**Problem.** Most resumes are screened by applicant tracking systems (ATS) and recruiters in seconds. Job seekers rarely learn why they were rejected, and generic resume advice does not say what to change for a specific role.

**Objectives**

1. Give every user a clear, numeric match score against a specific JD.
2. Show exactly which skills and keywords are missing, and where to add them.
3. Turn weak bullet points into stronger, quantified rewrites.
4. Flag formatting and parsing problems that block ATS systems.
5. Deliver a memorable, modern experience that users want to share.

| Metric | Target (first 90 days) | How it is measured |
| --- | --- | --- |
| Time from Analyze click to full report | ≤ 30 s (p90) | Client timing |
| Analysis success rate | ≥ 97% of submissions | Errors / submissions |
| Report usefulness rating | ≥ 4.2 / 5 | In-page thumbs or 1–5 rating |
| Users who copy at least one rewrite | ≥ 40% | Copy-button clicks |
| Repeat analyses per user | ≥ 2.0 | Analyses per session |
| Text-extraction accuracy | ≥ 95% of resumes parsed with readable text | Manual sample review |

## Scope

The MVP covers one complete loop: upload a resume, paste a JD, get a report. Accounts, storage and recruiter features come later.

**In scope (MVP, v1)**

- Resume upload by click or drag-and-drop: PDF, DOCX, TXT, up to 5 MB.
- Paste-in resume text as a fallback when a file cannot be read.
- JD input as pasted text, up to 15,000 characters.
- AI analysis returning a structured report: overall match score, sub-scores, keyword gaps, strengths, weaknesses, bullet rewrites, ATS checks and a summary verdict.
- Analysis without a JD (general resume quality review), with the JD-specific parts hidden.
- Animated 3D results view: score gauge, sub-score bars, keyword chips.
- Copy buttons for rewrites and for the full report as text.
- Responsive layout for desktop, tablet and phone.

**Out of scope (v1)**

- User accounts, login, saved history.
- Storing resumes on a server.
- Batch screening of many resumes (recruiter mode).
- Automatic generation of a full new resume file.
- Job-board integration or automatic job search.
- Paid plans and billing.

**Future phases**

| Phase | Adds |
| --- | --- |
| v1.1 | Export report as PDF, analysis history in the browser, sample resume and JD for a demo |
| v2 | Accounts, saved resume versions, side-by-side comparison of versions, cover-letter generator |
| v3 | Recruiter mode: rank many resumes against one JD, shortlist export, team workspace |
| v4 | One-click "tailor my resume" producing an edited DOCX, LinkedIn profile review, interview-question generator |

## Stakeholders and user personas

The primary persona is the active job seeker; the other two shape later phases.

| Stakeholder | Role | Interest |
| --- | --- | --- |
| Product owner | Sets scope and priorities, signs off releases | Adoption, usefulness rating |
| Engineering | Builds frontend, parsing and AI integration | Clear requirements, stable AI output format |
| Design | Owns the futuristic 3D look and interaction | Performance of 3D on low-end devices |
| End users | Job seekers using the tool | Accurate, specific, private feedback |

**Persona 1: Priya, active job seeker (primary).** Software engineer, 3 years' experience, applying to 10–20 roles a week. Wants to know why she isn't getting callbacks and what to change for each role, in minutes, without paying a coach.

**Persona 2: Rahul, fresh graduate.** Little work experience, mostly projects and internships. Needs help phrasing achievements and learning which skills employers expect. Often has no specific JD, so needs the general-review mode.

**Persona 3: Meera, career switcher.** Moving from marketing to product management. Needs to see which transferable skills match the JD and which gaps to close or reframe.

## User journeys and use cases

The core journey takes five steps and under a minute of user effort.

**Core journey: analyze a resume against a JD**

1. User lands on the page and sees the 3D hero with a short value statement and the input panel.
2. User drops a resume file. The app extracts text in the browser and shows file name, page count and word count.
3. User pastes the JD.
4. User clicks Analyze. A staged progress animation shows reading, matching, scoring and writing suggestions.
5. The report appears: score gauge first, then sub-scores, keyword gaps, rewrites and ATS checks. User copies rewrites or the full report.

| ID | Use case | Trigger | Expected result |
| --- | --- | --- | --- |
| UC-01 | Match resume to JD | File + JD, click Analyze | Full report with match score |
| UC-02 | General resume review | File, no JD | Quality report; JD sections hidden |
| UC-03 | Unreadable file | Scanned PDF or empty text | Clear message and paste-text fallback |
| UC-04 | Re-analyze after edits | User edits pasted text, clicks Analyze again | New report replaces old one |
| UC-05 | Copy a rewrite | Click Copy on a bullet | Text on clipboard, confirmation shown |
| UC-06 | Try with sample data | Click "Load sample" | Sample resume and JD filled in |
| UC-07 | AI unavailable or rate-limited | Analyze fails | Friendly error, Retry button, inputs kept |

## Functional requirements

There are 24 requirements: 20 are Must for the MVP, 4 are Should or Could. Priority uses MoSCoW (Must, Should, Could).

| ID | Requirement | Priority |
| --- | --- | --- |
| **Input** | | |
| FR-01 | Accept resume upload by file picker and drag-and-drop | Must |
| FR-02 | Support PDF, DOCX and TXT; reject other types with a message | Must |
| FR-03 | Reject files over 5 MB with a message | Must |
| FR-04 | Extract text from the file in the browser; show name, pages and word count | Must |
| FR-05 | Detect empty or near-empty extraction (< 100 words) and offer paste-text fallback | Must |
| FR-06 | Provide a JD text area with character counter (max 15,000) | Must |
| FR-07 | Allow analysis without a JD (general review mode) | Must |
| FR-08 | Provide a "Load sample" button with a realistic resume and JD | Should |
| FR-09 | Optional target role field (e.g. "Senior Data Analyst") | Could |
| **Analysis** | | |
| FR-10 | Send resume text and JD to the analysis API, which returns a fixed JSON schema | Must |
| FR-11 | Validate the request; if the local LLM fails or returns invalid output, fall back to template rewrites | Must |
| FR-12 | Compute overall match score 0–100 and five sub-scores (see output specification) | Must |
| FR-13 | List matched and missing hard skills and keywords from the JD | Must |
| FR-14 | List 3–5 strengths and 3–5 weaknesses, each with a reason | Must |
| FR-15 | Return 3–6 bullet rewrites: original, improved version, reason | Must |
| FR-16 | Return ATS checks (sections present, contact info, dates, length, formatting risks) as pass / warn / fail | Must |
| FR-17 | Return a one-paragraph verdict and top 3 next actions | Must |
| FR-18 | Base every claim on the resume text; do not invent experience | Must |
| **Output and interaction** | | |
| FR-19 | Show staged progress during analysis (≤ 30 s typical) | Must |
| FR-20 | Render report with animated score gauge, sub-score bars and keyword chips | Must |
| FR-21 | Copy button per rewrite and for the whole report | Must |
| FR-22 | Keep inputs after an error; offer Retry | Must |
| FR-23 | "New analysis" resets the form | Should |
| FR-24 | Export report as PDF | Could (v1.1) |

## Analysis output specification

Every analysis returns one JSON object with a fixed shape, so the interface can render it reliably.

**Scoring model**

| Sub-score | Weight | How it is computed |
| --- | --- | --- |
| Skills match | 35% | Share of the JD's skills found in the resume, using a spaCy PhraseMatcher over a curated taxonomy of about 300 skills and aliases |
| Experience relevance | 25% | For each JD requirement, cosine similarity of all-MiniLM-L6-v2 embeddings to the closest resume line (rescaled 0.25–0.65 → 0–100%), blended 75/25 with years of experience vs. the JD's ask |
| Impact | 15% | Per bullet: has a number (50%), opens with a strong action verb by part-of-speech tag and lemma (35%), no weak phrase such as "responsible for" (15%) |
| Keywords / ATS | 15% | JD skills and repeated noun phrases present word-for-word (60%) plus ATS check pass rate (40%) |
| Clarity and format | 10% | Word count (350–900 ideal), average bullet length (8–28 words), core sections present, weak-phrase rate |

Overall score = weighted sum, rounded to a whole number. Bands: 0–49 Weak match, 50–69 Partial match, 70–84 Strong match, 85–100 Excellent match. In general-review mode (no JD), skills and experience are judged against the target role or the resume's own field.

**JSON schema (v1)**

```json
{
  "candidate": { "name": "string", "headline": "string", "years_experience": 0 },
  "overall_score": 0,
  "verdict_band": "Weak | Partial | Strong | Excellent",
  "summary": "string",
  "sub_scores": [{ "name": "Skills match", "score": 0, "note": "string" }],
  "skills": { "matched": ["string"], "missing": ["string"], "bonus": ["string"] },
  "strengths": [{ "title": "string", "detail": "string" }],
  "weaknesses": [{ "title": "string", "detail": "string" }],
  "rewrites": [{ "original": "string", "improved": "string", "why": "string" }],
  "ats_checks": [{ "check": "string", "status": "pass | warn | fail", "detail": "string" }],
  "next_actions": ["string"],
  "engine": { "analysis": "string", "rewrites": "ollama:llama3.2:3b | templates", "ms": 0 }
}
```


## Non-functional requirements

The app must feel fast, keep resumes private and stay usable on mid-range phones despite the 3D visuals.

| ID | Category | Requirement |
| --- | --- | --- |
| NFR-01 | Performance | First screen interactive in ≤ 3 s on a 4G connection |
| NFR-02 | Performance | Text extraction ≤ 3 s for a 3-page PDF |
| NFR-03 | Performance | NLP scoring ≤ 1 s; full report with local-LLM rewrites ≤ 30 s at p90; progress shown throughout |
| NFR-04 | Performance | 3D scene holds ≥ 45 fps on a 2022 mid-range laptop; pauses when the tab is hidden |
| NFR-05 | Privacy | Resume files are parsed in the browser; only extracted text is sent to the project's own analysis server; no third-party AI service is used |
| NFR-06 | Privacy | No resume or JD text is stored on any server in v1 |
| NFR-07 | Privacy | The page states plainly what is sent and that nothing is saved |
| NFR-08 | Security | All AI output is inserted as text, never as HTML, to block injected markup |
| NFR-09 | Security | The local LLM only rewrites bullets; any number it adds that is not in the original is replaced with an [X] placeholder |
| NFR-10 | Reliability | LLM failures fall back to template rewrites; a server that can't be reached is shown as a clear error |
| NFR-11 | Accessibility | WCAG 2.1 AA contrast; full keyboard use; visible focus; 44 px touch targets |
| NFR-12 | Accessibility | 3D motion turns off under prefers-reduced-motion |
| NFR-13 | Compatibility | Latest two versions of Chrome, Safari, Edge, Firefox; iOS and Android browsers |
| NFR-14 | Responsiveness | Usable from 360 px wide to large desktop |
| NFR-15 | Quality | AI feedback cites the resume's own wording; no invented employers, dates or skills |

## UI/UX and visual design direction

The look is a dark, holographic "scanner": a live 3D object reacts as the resume is analyzed, and results appear as glowing instrument panels.

**Visual language**

- **Ground:** near-black deep space (#05070D) with a faint perspective grid receding to a horizon.
- **Colour:** electric cyan (#3CF2FF) as the main glow, signal magenta (#FF3D9A) for gaps and warnings, lime (#B6FF3C) for passes. Colour always carries meaning, never decoration.
- **Type:** Space Grotesk for headings, Inter for body text, JetBrains Mono for scores and small data.
- **Surfaces:** frosted-glass panels (backdrop blur, 1 px light border) that tilt slightly toward the cursor in 3D.

**3D and motion**

- Hero: a rotating wireframe icosahedron "core" inside particle rings, built with Three.js.
- While analyzing, the core spins faster and pulses; a scan line sweeps the uploaded file card.
- Results: score gauge animates from 0 to the score; sub-score bars fill in sequence; keyword chips drop in.
- The core's colour shifts with the final band: magenta (weak) to cyan (strong) to lime (excellent).
- All motion stops under prefers-reduced-motion, and the scene renders at reduced pixel ratio on phones.

**Layout**

| Area | Contents |
| --- | --- |
| Header | Product name, privacy note |
| Hero (first screen) | 3D core on one side; title, one-line value statement and input panel on the other |
| Input panel | Drop zone, file summary, JD text area, optional target role, Analyze and Load sample buttons |
| Report | Score gauge + verdict, sub-score bars, skills chips (matched / missing / bonus), strengths and weaknesses, rewrites with Copy, ATS checklist, next actions |
| Footer | Privacy statement, version |

## Technical architecture and AI approach

The analysis engine is the project's own Python backend: a deterministic NLP pipeline measures and scores the resume in about 0.1 s, and a small local LLM is used only to rewrite weak bullets.

```mermaid
flowchart LR
  subgraph Browser["Browser (frontend)"]
    I["Resume + JD<br/>PDF.js reads the file"]
    R["Report + 3D view<br/>scores, gaps, rewrites"]
  end
  subgraph Backend["FastAPI backend (Python)"]
    S["Skill extraction<br/>spaCy PhraseMatcher, 300-skill taxonomy"] --> M["Semantic matching<br/>MiniLM embeddings, cosine similarity"]
    M --> SC["Scoring + ATS checks<br/>5 weighted sub-scores, 8 rule checks"]
    SC --> F["Feedback + rewrites<br/>templates; number guard on LLM text"]
  end
  I --> S
  F <--> L(["Local LLM (optional)<br/>Ollama, Llama 3.2 3B<br/>bullet rewrites only"])
  F --> R
```

The browser reads the file and sends only text. Every score comes from the pipeline; if Ollama is not running, rewrites fall back to rule-based templates and the report is otherwise identical.

| Layer | v1 (built) | Production (later) |
| --- | --- | --- |
| Frontend | HTML, CSS, JavaScript modules; Three.js for 3D | Same, hosted on GitHub Pages or Vercel |
| Parsing | PDF.js, Mammoth.js in the browser | Same, plus server-side OCR for scanned PDFs |
| Backend | FastAPI (Python 3.12), served with Uvicorn | Docker image on Render or Railway |
| NLP | spaCy en_core_web_sm, sentence-transformers all-MiniLM-L6-v2, curated skills taxonomy | Larger taxonomy (ESCO), tuned thresholds from beta data |
| Generative AI | Ollama running Llama 3.2 3B locally, optional | Same model on a GPU host, or switchable per deployment |
| Storage | None | Postgres for accounts and history (v2) |

**AI approach**

- **Measure with NLP, write with an LLM.** Skills, similarity, scores and ATS checks are deterministic: the same resume always gets the same score, and every number can be traced to a rule.
- **Semantic, not just keyword, matching.** Embeddings let "built Tableau dashboards" match "self-serve dashboards in Looker or Tableau" even without shared words.
- **Guarded generation.** The LLM gets a strict prompt with an example; any number it adds that is not in the original becomes [X], and a rewrite that still opens weakly is replaced by the template version.
- **Graceful fallback.** With no Ollama, the app still returns the full report with template rewrites.
- **Tested.** 18 pytest tests cover parsing, skill matching, scoring, ATS checks, the number guard and the API.

## Risks, assumptions, constraints and dependencies

The biggest risks are unreliable AI scoring and unreadable files; both have a defined fallback.

| Risk | Impact | Likelihood | Mitigation |
| --- | --- | --- | --- |
| Skills missing from the taxonomy are not detected | Medium | Medium | Curated list of about 300 skills with aliases, easy to extend; ESCO import planned |
| Similarity thresholds misjudge fit for some fields | Medium | Medium | Thresholds in one place; tune them on beta data; show the coverage % behind the score |
| Local LLM invents facts in rewrites | High | Medium | LLM used for rewrites only; number guard; weak-opener check; template fallback |
| Ollama not installed or slow on the user's machine | Medium | Medium | Optional toggle; status shown in the form; template rewrites keep the report complete |
| Scanned or image-only PDFs give no text | Medium | Medium | Detect < 100 words; paste-text fallback; OCR in a later phase |
| 3D scene slow on old phones | Medium | Medium | Lower pixel ratio, fewer particles on small screens, pause when hidden |
| Users worry about privacy | High | Medium | In-browser parsing; analysis on our own server; nothing stored; privacy note on screen |

**Assumptions**

- Most resumes are 1–3 pages of English text in a text-based PDF or DOCX.
- Users will paste a JD copied from a job posting.
- The machine running the backend has about 2 GB of free memory for the embedding model and, for rewrites, about 4 GB for Llama 3.2 3B.

**Constraints**

- v1 has no database and no user accounts.
- No third-party AI service: all analysis runs on the project's own backend.
- The frontend loads libraries from public CDNs; the backend needs Python 3.12.

**Dependencies**

- FastAPI and Uvicorn for the API; uv for Python packaging.
- spaCy with en_core_web_sm; sentence-transformers with all-MiniLM-L6-v2.
- Ollama with Llama 3.2 3B (optional) for rewrites.
- PDF.js and Mammoth.js for in-browser parsing; Three.js for the 3D scene; Google Fonts.

## Release plan and acceptance criteria

Milestones M1 and M2 are complete; each milestone must pass its acceptance criteria before the next begins.

1. **M1 — Interactive prototype (done).** 3D interface, upload and JD input, in-browser parsing and a hosted AI prototype to validate the report format.
2. **M2 — Hybrid engine (done).** FastAPI backend with spaCy skill extraction, embedding-based matching, rule scoring, ATS checks, local-LLM rewrites with guardrails, and tests.
3. **M3 — Hardening and deploy.** Accessibility pass, phone performance, Docker image, hosted backend and a public frontend link.
4. **M4 — Beta.** 20–50 real users; collect usefulness ratings and failure cases; tune thresholds and expand the taxonomy.

**MVP acceptance criteria**

- [ ] A text-based PDF, DOCX and TXT resume each extract correctly and show word count.
- [ ] A scanned PDF triggers the paste-text fallback message.
- [ ] With resume + JD, a full report appears in ≤ 30 s with all sections of the schema filled.
- [ ] Without a JD, the report appears with JD-only sections hidden.
- [ ] Every missing-skill chip is a term that appears in the JD and not in the resume.
- [ ] No rewrite adds an employer, title, date or number not present in the original resume.
- [ ] Copy buttons put the expected text on the clipboard.
- [ ] An AI failure shows an error and Retry, and keeps the inputs.
- [ ] Layout works at 360 px, 768 px and 1440 px widths.
- [ ] With reduced motion on, the 3D scene is still and the page remains fully usable.

**Open questions**

- Final product name and domain.
- Whether v2 is free with limits or uses a paid plan.
- Which languages other than English to support, and when.

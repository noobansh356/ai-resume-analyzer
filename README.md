# AI Resume Analyzer

Upload a resume, paste a job description, and get an AI-generated report: a match score, the skills you're missing, stronger rewrites of your bullet points and ATS (applicant tracking system) checks, all in a futuristic 3D interface.

![Screenshot of the AI Resume Analyzer home screen](docs/screenshot.png)

## Features

- **Resume upload**: drag and drop a PDF, DOCX or TXT file (up to 5 MB), or paste the text. The file is read in the browser and never uploaded.
- **Match score (0–100)**: a weighted score from five sub-scores: skills match, experience relevance, impact, keywords/ATS, and clarity and format.
- **Skill gap analysis**: matched, missing and bonus skills shown as chips.
- **Strengths and weaknesses**: specific feedback based on your resume's own wording.
- **Bullet rewrites**: weak bullet points rewritten to be stronger, with a one-click Copy button.
- **ATS checks**: pass, warn or fail checks for sections, contact info, dates, length and formatting.
- **General review mode**: leave the job description empty to get a quality review against a target role.
- **3D interface**: a Three.js scene that spins faster while analyzing and changes colour to match your score.

## How it works

```mermaid
flowchart LR
  A[Resume file] --> B[Text extraction<br/>PDF.js / Mammoth.js]
  B --> C[Prompt builder<br/>rubric + JSON format]
  J[Job description] --> C
  C --> D([Claude])
  D --> E[Validate JSON<br/>retry once]
  E --> F[Score + report UI]
```

1. **Read**: `parser.js` turns the uploaded file into plain text in the browser.
2. **Prompt**: `prompt.js` builds the instructions for the AI. These include the scoring rubric, rules against inventing facts, and the exact JSON format to return.
3. **Analyze**: `ai.js` sends the prompt to Claude (Anthropic's large language model) and parses the JSON reply, retrying once if it is invalid.
4. **Score**: `scoring.js` combines the five sub-scores into one overall score with fixed weights.
5. **Show**: `render.js` draws the gauge, bars, chips and cards.

## Project structure

```
├── index.html          Page structure (no inline styles or app code)
├── css/
│   └── styles.css      Dark futuristic theme, glass panels, layout
├── js/
│   ├── main.js         Entry point: wires up the form and buttons
│   ├── scene.js        Three.js 3D background (core, rings, grid)
│   ├── tilt.js         3D tilt effect on panels
│   ├── parser.js       PDF / DOCX / TXT → text
│   ├── prompt.js       AI instructions, rubric and JSON format
│   ├── ai.js           Calls Claude, retries on bad output
│   ├── scoring.js      Weights, overall score, score bands
│   ├── render.js       Draws the report
│   ├── sample-data.js  Fictional resume + JD for the demo button
│   └── utils.js        Small DOM helpers
└── docs/
    └── BRD.md          Business Requirements Document
```

## Tech stack

| Part | Technology |
| --- | --- |
| Frontend | HTML, CSS, JavaScript (ES modules), no build step |
| 3D | [Three.js](https://threejs.org/) r128 |
| PDF parsing | [PDF.js](https://mozilla.github.io/pdf.js/) 3.11 |
| DOCX parsing | [Mammoth.js](https://github.com/mwilliamson/mammoth.js) 1.6 |
| AI | Claude by Anthropic |
| Fonts | Space Grotesk, Inter, JetBrains Mono |

## Running it

**Live demo:** the app runs as a Claude artifact. Open it on claude.ai while signed in; the AI analysis uses claude.ai's built-in Claude access, so no API key is needed.

**Locally:** ES modules need a web server (opening `index.html` directly from disk won't work):

```bash
git clone https://github.com/noobansh356/ai-resume-analyzer.git
cd ai-resume-analyzer
python3 -m http.server 8000
# then open http://localhost:8000
```

Locally, the interface, 3D scene and file parsing all work. The **Analyze** step needs the claude.ai runtime, so outside claude.ai it shows a message instead. Adding an "use your own Anthropic API key" option is on the roadmap.

## Roadmap

- [x] BRD and MVP design
- [x] File parsing, AI analysis, 3D report UI
- [ ] Bring-your-own Anthropic API key, so the app works anywhere (e.g. GitHub Pages)
- [ ] Export report as PDF
- [ ] Analysis history saved in the browser
- [ ] Next.js version with a server-side Claude API route
- [ ] Recruiter mode: rank many resumes against one job

See the Business Requirements Document for the full requirements, scoring model and release plan: [Markdown](docs/BRD.md) · [PDF](docs/BRD.pdf).

## License

[MIT](LICENSE)

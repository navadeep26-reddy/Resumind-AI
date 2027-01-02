<div align="center">

<img src="static/images/logo.svg" alt="Resumind AI logo" width="82">

# Resumind AI 5.3

**Resume analysis, ATS evaluation, document correction & career matching**

Compare a resume with a job description, review suggested edits and export a revised copy.

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-Web%20Application-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Local%20Storage-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Deployment-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

[Live demo](https://resumind-ai-production.up.railway.app/) · [Screenshots](#screenshots) · [Features](#features) · [Workflow](#review-and-correction-workflow) · [Technology stack](#technology-stack) · [Technical skills](#technical-skills) · [Packages](#packages-and-dependencies) · [Run locally](#start-on-windows) · [Deployment](#deployment) · [Tests](#tests)

</div>

Resumind AI is a Flask app for resume analysis, ATS checks, document correction, and job matching. It uses rule-based scoring and requires no external AI API.

## Skills demonstrated

[![Python](https://img.shields.io/static/v1?label=&message=Python&color=ddf4ff&style=flat)](https://github.com/topics/python) [![Flask](https://img.shields.io/static/v1?label=&message=Flask&color=ddf4ff&style=flat)](https://github.com/topics/flask) [![SQLite](https://img.shields.io/static/v1?label=&message=SQLite&color=ddf4ff&style=flat)](https://github.com/topics/sqlite) [![Docker](https://img.shields.io/static/v1?label=&message=Docker&color=ddf4ff&style=flat)](https://github.com/topics/docker) [![OCR](https://img.shields.io/static/v1?label=&message=OCR&color=ddf4ff&style=flat)](https://github.com/topics/ocr) [![Resume parser](https://img.shields.io/static/v1?label=&message=Resume%20parser&color=ddf4ff&style=flat)](https://github.com/topics/resume-parser) [![Job matching](https://img.shields.io/static/v1?label=&message=Job%20matching&color=ddf4ff&style=flat)](https://github.com/topics/job-matching)

Python, Flask, SQLite, OCR, PDF and DOCX processing, rule-based scoring and Docker.

## Live demo

Upload a sample PDF or DOCX up to 10 MB in the [live Railway demo](https://resumind-ai-production.up.railway.app/). Try the Resume Builder and Job Matcher from the sidebar.

Use sample resumes without personal information and download anything you want to keep. Guest work may disappear after a restart.

## Try a review with a sample resume

1. Open **Resume Analyzer** and upload a sample PDF or DOCX. Compare the extracted text with the original, especially dates and columns.
2. Open **Job Matcher** and paste a job description. Pick one missing skill that the sample experience actually supports.
3. Revise one bullet to show how that skill was used. Review the preview before exporting, then compare the revised document against the same job description.

The score reflects this app's rules. An employer's screening system may weigh different criteria.

| Goal | Start here |
| --- | --- |
| Keep documents on your computer | [Windows setup](#start-on-windows) and [workspace storage](#workspace) |
| Check document rendering | [PDF and DOCX preview](#original-resume-preview-pdf-and-docx) |
| Understand the scoring logic | [How it works](#how-it-works) and [analyzer modules](analyzer/) |

## Screenshots

| Guest dashboard before a resume review | Dashboard after analyzing a synthetic sample resume |
| :---: | :---: |
| <img src="docs/screenshots/dashboard-guest.jpg" width="390" alt="Resumind AI dashboard showing quick links, suggested roles, and empty score history"> | <img src="docs/screenshots/dashboard-review.jpg" width="390" alt="Resumind AI dashboard showing a resume score, ATS estimate, suggested roles, and next steps"> |

| Resume Analyzer | Resume Builder | Job Matcher |
| :---: | :---: | :---: |
| <img src="docs/screenshots/resume-analyzer.jpg" width="260" alt="Resume Analyzer results for a sample resume, showing the resume score and ATS compatibility estimate"> | <img src="docs/screenshots/resume-builder.jpg" width="260" alt="Resume Builder with editing controls and an A4 preview of a built-in sample"> | <img src="docs/screenshots/job-matcher.jpg" width="260" alt="Job Matcher showing suggested roles, match percentages, and skills to learn"> |

## Features

| Module | Capabilities |
| --- | --- |
| Workspace dashboard | Responsive score dashboard, ATS estimate, detected skills, improvement priorities, progress and role suggestions. |
| Resume Analyzer | PDF/DOCX extraction, OCR for scanned pages, resume score, ATS estimate, evidence cards for actions and measured results, skill detection, original page preview and downloadable analysis report. |
| Resume Correction | Original-document handoff without re-upload; spelling, grammar, wording, font-size, alignment and margin suggestions; before-and-after comparisons, Fix My Resume, manual edits and undo, automatic live corrected preview and PDF/DOCX export. |
| Resume Builder | Thirteen resume styles, eleven sample resumes, draft editing, responsive live preview, exact rendered PDF print preview and PDF/DOCX export. |
| Job Matcher | Automatically shows up to eight roles for the latest analyzed resume, with skills you have and skills to learn. |

The current sidebar focuses on these workflows. Additional workspace routes implement career exploration, skill-gap analysis, interview practice, cover letters, application tracking, saved resumes and progress analytics.

### Review and correction workflow

```mermaid
flowchart LR
    Upload["Upload PDF or DOCX"] --> Analyze["Analyze resume"]
    Analyze --> Fix["Apply or edit corrections"]
    Fix --> Verify["Verify PDF and DOCX exports"]
    Verify --> Download["Download verified files"]
```

1. **Upload** a PDF or DOCX. A replacement upload gets a new session token even when the filename stays the same.
2. **Analyze** the current file and open Review corrections. Career suggestions and duplicate-line review are optional.
3. **Fix** with **Fix My Resume**. You can edit wording manually or undo. Each edit invalidates the previous export.
4. **Verify** both formats automatically. The app reads the serialized files with the upload parser, including English OCR when needed. Each format has its own original, resolved and remaining text error counts. Related changes may count as one difference. Check unconfirmed replacements and any new issues before sending.
5. **Download** the exact bytes checked in the browser session. The corrected preview renders the verified PDF. Native Word files retain editable paragraphs, tables and runs. LibreOffice rendering may differ from Microsoft Word when fonts or pagination differ.

The analysis and correction screens share the same editing rules. The verifier tries at most three export passes, stops on repeated edits or no improvement and retains the best result. It only retries previously selected changes that can be located safely. OCR can misread a word or split a line differently. A verification warning means a manual check is needed. Layout checks and career advice are separate from text error counts. Verification does not change scoring or generate credentials.

PDF text edits require usable fonts and adequate space. For image-only pages, English OCR identifies words and flags confidence below 85% for manual review. Local replacements use an approximate font over the original image on clear white backgrounds. This is a visual correction and does not securely redact underlying image content. Rotated pages, mixed image and text layers, complex backgrounds or long replacements may require editing the original. PDF and corrected scan exports to Word contain page images. They preserve appearance at the cost of text editability and may be unsuitable for ATS parsing. Check all pages before sending.

See the [changelog](CHANGELOG.md).

The original document is retained only in memory for up to 15 minutes (subject to a shared 40 MiB cache, replacement or restart). Expired originals require re-upload; saved analyses contain text and the report, not the original uploaded file.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | HTML5, CSS3, vanilla JavaScript, responsive web design |
| Backend | Python 3.11 / 3.12, Flask, Werkzeug |
| Template engine | Jinja2 |
| Database | SQLite (Python sqlite3) |
| AI and NLP | Rule-based text analysis, regular expressions, keyword extraction, TF-IDF, cosine similarity |
| ATS and resume scoring | Custom deterministic scoring algorithms |
| OCR and image processing | Tesseract, tesserocr, Pillow |
| PDF processing | PyMuPDF, ReportLab |
| Word processing and conversion | python-docx, LibreOffice Writer |
| Testing | Python unittest, Playwright, browser integration and regression tests |
| Development and version control | VS Code, Git, GitHub |
| Deployment | Docker, Gunicorn, Railway; alternative Render configuration |

The application uses a Flask-based full-stack architecture without requiring an external AI API.

**Core stack:** Python · Flask · HTML5 · CSS3 · JavaScript · Jinja2 · SQLite · NLP · OCR · PyMuPDF · Git

## Technical skills

| Domain | Skills and technologies demonstrated |
| --- | --- |
| Backend engineering | Python, Flask, HTTP routes, form handling, input validation, Jinja templating and session management |
| Frontend development | HTML5, CSS3, vanilla JavaScript, responsive UI, client-side file previews and browser local storage |
| Applied NLP and information retrieval | Regular expressions, keyword extraction, rule-based language checks, TF-IDF and cosine similarity (implemented in Python) |
| Document processing | PDF parsing and editing, DOCX parsing and generation, page rendering, image processing, Tesseract word localization and confidence scoring and layout-aware correction |
| Data and security | SQLite, local account management, password hashing, CSRF protection, session controls and upload-size validation |
| Software quality | Python unittest, browser integration tests, regression tests and modular architecture |
| DevOps and deployment | Git, GitHub, Docker, Gunicorn, Render Blueprint, virtual environments and Windows command scripting |

## Packages and dependencies

Direct dependencies below match the pinned versions in [requirements.txt](requirements.txt) and [requirements-prod.txt](requirements-prod.txt). This is not a list of every transitive dependency.

| Package | Version | Used for |
| --- | --- | --- |
| Flask | 3.1.3 | Web application, routing, request handling and template rendering |
| Werkzeug | 3.1.9 | Password hashing and web utilities |
| PyMuPDF | 2.3 | PDF text extraction, page rendering, OCR integration and layout-aware editing |
| python-docx | 1.2.0 | DOCX extraction, formatting and document generation |
| tesserocr | 2.13.0 | English OCR word boxes and confidence |
| Playwright | 1.66.1 | Optional Chrome workflow tests |
| Pillow | 13.0.0 | Image preprocessing for OCR |
| ReportLab | 5.2.0 | PDF reports and generated documents |
| websocket-client | 1.9.2 | Local Edge browser integration tests |
| scikit-learn | 1.9.1 | Windows-only fallback for the MSVC runtime; the matcher itself uses custom Python TF-IDF |
| Gunicorn | 27.0.1 | Production WSGI server (production requirements only) |

**Other components:** Jinja2 (via Flask), Python's built-in `sqlite3`, `re`, `math`, `collections` and `unittest`; bundled English Tesseract OCR language data (`tessdata/eng.traineddata`); LibreOffice Writer for DOCX previews and converted PDF exports (install on Windows; included by the Dockerfile).

## Architecture

```text
Browser (HTML / CSS / JavaScript + Jinja templates)
           |
           v
Flask application (app.py / workspace.py)
           |
           +-- Resume parsing & OCR
           +-- Scoring, ATS checks & skill extraction
           +-- Job matching & career recommendations
           +-- Visual document review & PDF/DOCX exports
           +-- Accounts, review state & SQLite storage
```

| Path | Responsibility |
| --- | --- |
| `app.py` | Uploads, analysis, original preview and correction endpoints |
| `analyzer/` | Parsing, OCR, scoring, ATS, matching, editing and document generation |
| `templates/`, `static/` | Jinja pages, styles, scripts and visual assets |
| `workspace.py`, `review_state.py` | Workspace tools and review lifecycle |
| `accounts.py`, `storage.py`, `tracker.py` | Accounts, local database and tracking |
| `tests/` | Application, workspace, preview, hosted and browser checks |
| `Start.cmd`, `launch.py` | Windows startup |
| `Dockerfile`, `wsgi.py`, `render.yaml` | Containerized hosting and Render demo configuration |

## Start on Windows

1. Clone this repository or extract the entire ZIP to a folder (do not launch files inside the ZIP).
2. Install 64-bit Python 3.12 or 3.11 if it is not already installed.
3. Double-click **Start.cmd**.

Run Setup.cmd to install dependencies and check English OCR and LibreOffice. The tesserocr wheel supplies the Windows OCR engine. If Writer is missing, run `winget install --id TheDocumentFoundation.LibreOffice -e` and reopen Start.cmd.

The launcher creates `.venv`, checks and installs the pinned requirements, starts the app on the local computer and opens your default browser at http://127.0.0.1:5000. The first run needs internet to install dependencies. English OCR data is included. Keep the console open while using the app; press Ctrl+C to stop it. If port 5000 is already occupied, close the previous server first.

From PowerShell, navigate to the directory containing `Start.cmd`, then run:

```powershell
.\Start.cmd
```

For manual startup from PowerShell in this project directory:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe launch.py

No PowerShell activation is necessary. The application remains bound to loopback. Upload a PDF or DOCX up to 10 MiB.

## Original resume preview (PDF and DOCX)

PDF files are previewed directly. For Word documents, install free LibreOffice Writer so
Resumind can convert a temporary copy to PDF locally and display the original page layout
instead of a plain-text reconstruction. The launcher reports whether LibreOffice is detected.

On Windows, install it from PowerShell:

    winget install --id TheDocumentFoundation.LibreOffice -e

Or download the installer from https://www.libreoffice.org/download/download-libreoffice/.
Restart `Start.cmd` after installation. Choose a PDF or DOCX in the Resume Analyzer to
see its preview before analysis. The original page preview is also available in the
analysis results. Word conversion may differ slightly from Microsoft Word, especially
when the original fonts are not installed. For the most faithful preview, export a PDF
directly from the original application. If conversion fails, text analysis remains available.

## Workspace

Open http://127.0.0.1:5000/tools/dashboard or select the sidebar icon. Guest users can analyze resumes, compare a job, explore 20 roles, prepare for interviews and build documents. Use Settings to register locally. The server initializes instance/workspace.sqlite on startup using Python's built-in sqlite3. The SQLite file is private to this installation but is not encrypted. Restrict access to the project directory. No GPU, external AI key, cloud database or Google login is required.

### Decisions and data

- Account passwords use Werkzeug password hashing. Sessions expire after eight hours of inactivity or a server restart. Password changes invalidate prior sessions. A CSRF token accompanies signed-in POSTs and account forms. Use JavaScript for these forms. Use the local development server locally; for hosted mode follow DEPLOYMENT.md.
- The analyzer save checkbox stores extracted text, filename, analysis scores, skill counts and the PDF. The match save checkbox stores the job label, score and report. Interview saves contain the difficulty, category and score. Practice answers and uploaded binaries are not saved in SQLite. My Resumes lets you delete individual entries. Settings exports account data in JSON with base64 report files. Account deletion removes the database records and clears that account's draft and checklist in the current browser on redirect. Remove local site data on any other browsers manually.
- Browser drafts and checklists are scoped by local user number. They remain accessible to someone with browser storage access. Guest drafts are shared within that browser profile. Avoid shared browser profiles and use Clear draft before leaving a public device.
- The tracker saves your entries including notes. Status filters operate locally. CSV includes all applications. Upcoming reminders appear in the tracker when you open it. No notifications are sent externally.
- The learning plan prioritizes required keywords. Its progress checkboxes and the career preparation checklists are browser-local. A detected skill does not prove experience. Job Matcher reuses the latest analyzer upload in the session and scores 20 illustrative profiles using 80% core and 20% supporting skills. The separate career explorer uses five topics per role.
- Job matching uses a two-document TF-IDF cosine similarity (weight 10), required and preferred skill coverage (60 and 10), years and degree level (10 each). Missing job criteria are excluded and remaining weights normalized. Unlabeled skills default to required. Explicit year mentions and degree names are approximations. The result is a keyword alignment measure, not an estimate of getting hired.
- The builder exports thirteen styles to A4 PDF and DOCX, with sample starting points for software, AI/ML, data, cybersecurity, cloud, product, business analysis, UX and marketing roles. Live editing approximates the page; **Print preview** renders the actual exported PDF including pagination. The editor uses a small spelling dictionary and pattern rules. Review its suggestions and all cover letter text before sharing. Use the resume review link or open /tools/improve.
- Interview questions use a local bank. Scores reflect four writing checks worth 25 points each. Dictation is optional where supported. Browser speech recognition may use an external provider and asks for confirmation. Neither audio nor appearance contributes to scoring.
- Charts read actual records. Resume comparison requires two saved analyses. Skill growth is the number of recognized keywords across documents, not an assessment of proficiency.

## How it works

- GET / serves the upload form. POST /analyze returns the dashboard with a ReportLab PDF embedded for download. Builder drafts, learning checklists and theme preferences use browser local storage. Flask can temporarily spool larger uploads to disk during a request. The latest original upload stays temporarily in a session-bound, bounded in-memory cache for correction, expires after 15 minutes, and is not saved in SQLite. Signing out, replacement or process restart removes access. Signed-in users can explicitly save extracted text and reviews. Treat downloaded reports as private.
- PyMuPDF reads PDF pages individually. Empty text, broken text encoding, substantial images or sparse pages with many shapes can trigger full-page English OCR at 300 DPI. A PDF can contain both digital and scanned pages. Verify names, dates and numbers in the extracted text. DOCX processing reads paragraphs, tables, text boxes, headers and footers, trying embedded raster images when no text is present.
- The English model lives in tessdata/eng.traineddata. If missing, the first OCR request fetches it from the [official Tesseract fast model repository](https://github.com/tesseract-ocr/tessdata_fast) and verifies the expected SHA-256. No resume data is sent. The bundled model works offline. For offline setup keep the model in place. Windows installations missing the C++ runtime use the existing scikit-learn DLL directory.
- To control memory, the parser serializes work, limits expanded Word packages to 80 MiB and OCR images to 26 megapixels. Resize oversized pages to A4 or Letter. Password-protected documents require an unlocked copy.
- Scores are deterministic English-language rules. Contact 10, education 15, skills 20, experience 15, projects 15, certifications 5, length 10 and measurable impact 10. Expand each category to see lost points. Skills use a curated vocabulary. Suggestions are conditional and example bullets are derived from the resume.
- The separate ATS estimate averages verifiable checks using full, half and zero credit for pass, warning and fail. It cannot predict proprietary screening decisions. Columns, table layout, dates, reading order and heading detection are approximate. Mixed layouts and unusual wording can lead to missed or misclassified content.
- Console diagnostics report formats, sizes, page counts, OCR decisions and timings. No external AI service or API key is required.

## Deployment

The [Railway demo](https://resumind-ai-production.up.railway.app/) runs in Docker with Gunicorn, LibreOffice Writer, and compatible fonts. For an alternative host, use the [Render Blueprint](render.yaml). See the [deployment guide](DEPLOYMENT.md) for configuration, health checks, and hosting limits.

## Tests

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    .\.venv\Scripts\python.exe -m tests.browser_check

The suite includes session isolation, expiry, no-reupload PDF/DOCX handoff, corrected export, matcher modes and print-preview regression checks. The optional browser checks require Microsoft Edge at its standard Windows path. Tests use locally generated documents and Arial. No real resume is required.
Run the additional workspace controls and layout checks with `.\.venv\Scripts\python.exe -m tests.ui_check`. Account and tracker tests use temporary SQLite files.

For the optional cross-platform browser smoke test, start the app locally (install LibreOffice first) and run:

    .\.venv\Scripts\python.exe -m pip install playwright
    .\.venv\Scripts\python.exe -m playwright install chromium
    .\.venv\Scripts\python.exe -m tests.browser_upgrade

It uses synthetic editable and scanned PDF/DOCX files. It checks the correction handoff, preview and download, reuploads both formats, and exercises both matching modes, builder print preview and a 390 px viewport. The verification tests also cover repeated cycles, stale tokens, unsafe edits and retries.

## Author

**Mothe Navadeep Reddy** — [GitHub profile](https://github.com/navadeep26-reddy)

## License

Original project code: MIT License, copyright (c) 2026 Mothe Navadeep Reddy.
See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for bundled OCR data and separately licensed dependencies.

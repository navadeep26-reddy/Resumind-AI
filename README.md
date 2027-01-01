# Resumind AI

Analyze resumes, check ATS readability, build editable documents, and explore matching job roles. The Flask app processes resumes without an external AI API.

**[Try the live demo on Railway](https://resumind-ai-production.up.railway.app/)** · [Run locally](#run-locally-on-windows) · [Deployment guide](DEPLOYMENT.md)

Use a sample resume in the public demo. Guest history and edits may disappear when the service restarts.

## Screenshots

| Guest dashboard | Dashboard after a sample review |
| :---: | :---: |
| <img src="docs/screenshots/dashboard-guest.jpg" width="390" alt="Guest dashboard with shortcuts and empty score history"> | <img src="docs/screenshots/dashboard-review.jpg" width="390" alt="Dashboard with a resume score, suggested roles, and next steps"> |

| Resume Analyzer | Resume Builder | Job Matcher |
| :---: | :---: | :---: |
| <img src="docs/screenshots/resume-analyzer.jpg" width="260" alt="Resume analysis results with score and ATS estimate"> | <img src="docs/screenshots/resume-builder.jpg" width="260" alt="Resume editor and preview of a built-in sample"> | <img src="docs/screenshots/job-matcher.jpg" width="260" alt="Suggested roles with match percentages and skill gaps"> |

## Features

- **Resume Analyzer** scores PDF and DOCX resumes, checks ATS readability, and exports a feedback report.
- **Resume Correction** suggests edits and lets you preview and export the corrected document.
- **Resume Builder** offers sample resumes, layout options, a live preview, and PDF and DOCX exports.
- **Job Matcher** suggests roles from your analyzed resume and highlights skills you have and skills to learn.

## Run locally on Windows

1. Clone the repository and install 64-bit Python 3.12 or 3.11.
2. Run [Start.cmd](Start.cmd) from the project folder. The first run installs dependencies and opens the app at [localhost:5000](http://localhost:5000).
3. Install LibreOffice Writer if you want DOCX layout previews and PDF conversion.

Built with Python, Flask, SQLite, PyMuPDF, and Tesseract. See the [deployment guide](DEPLOYMENT.md), [tests](tests/), and [changelog](CHANGELOG.md).

## License

[MIT](LICENSE) © Mothe Navadeep Reddy. See [third-party notices](THIRD_PARTY_NOTICES.md) for bundled dependencies and OCR data.

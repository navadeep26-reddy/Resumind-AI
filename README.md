# Resumind AI 4.0

Local Flask resume review for Windows. Analyze. Improve. Get Hired.

## Start on Windows

1. Extract the entire ZIP to a folder (do not launch files inside the ZIP).
2. Install 64-bit Python 3.12 or 3.11 if it is not already installed.
3. Double-click **Start.cmd**.

The launcher creates `.venv`, checks and installs the pinned requirements, starts the app on the local computer and opens your default browser at http://127.0.0.1:5000. The first run needs internet to install dependencies. English OCR data is included. Keep the console open while using the app; press Ctrl+C to stop it. If port 5000 is already occupied, close the previous server first.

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

- Account passwords use Werkzeug password hashing. Sessions expire after eight hours of inactivity or a server restart. Password changes invalidate prior sessions. A CSRF token accompanies signed-in POSTs and account forms. Use JavaScript for these forms. Use the local development server only.
- The analyzer save checkbox stores extracted text, filename, analysis scores, skill counts and the PDF. The match save checkbox stores the job label, score and report. Interview saves contain the difficulty, category and score. Practice answers and uploaded binaries are not saved in SQLite. My Resumes lets you delete individual entries. Settings exports account data in JSON with base64 report files. Account deletion removes the database records and clears that account's draft and checklist in the current browser on redirect. Remove local site data on any other browsers manually.
- Browser drafts and checklists are scoped by local user number. They remain accessible to someone with browser storage access. Guest drafts are shared within that browser profile. Avoid shared browser profiles and use Clear draft before leaving a public device.
- The tracker saves your entries including notes. Status filters operate locally. CSV includes all applications. Upcoming reminders appear in the tracker when you open it. No notifications are sent externally.
- The learning plan prioritizes required keywords. Its progress checkboxes and the career preparation checklists are browser-local. A detected skill does not prove experience. Role rankings use the overlap with five topics per role.
- Job matching uses a two-document TF-IDF cosine similarity (weight 30), required and preferred skill coverage (40 and 10), years and degree level (10 each). Missing job criteria are excluded and remaining weights normalized. Unlabeled skills default to required. Explicit year mentions and degree names are approximations. The result is a keyword alignment measure, not an estimate of getting hired.
- The builder exports five styles to A4 PDF and DOCX. The preview approximates formatting and does not simulate exact pagination. The editor uses a small spelling dictionary and pattern rules. Review its suggestions and all cover letter text before sharing. Use the resume review link or open /tools/improve.
- Interview questions use a local bank. Scores reflect four writing checks worth 25 points each. Dictation is optional where supported. Browser speech recognition may use an external provider and asks for confirmation. Neither audio nor appearance contributes to scoring.
- Charts read actual records. Resume comparison requires two saved analyses. Skill growth is the number of recognized keywords across documents, not an assessment of proficiency.

## How it works

- GET / serves the upload form. POST /analyze returns the dashboard with a ReportLab PDF embedded for download. Builder drafts, learning checklists and theme preferences use browser local storage. Flask can temporarily spool larger uploads to disk during a request. Original uploaded files are discarded. Signed-in users can explicitly save extracted text and reviews. Treat downloaded reports as private.
- PyMuPDF reads PDF pages individually. Empty text, broken text encoding, substantial images or sparse pages with many shapes can trigger full-page English OCR at 300 DPI. A PDF can contain both digital and scanned pages. Verify names, dates and numbers in the extracted text. DOCX processing reads paragraphs, tables, text boxes, headers and footers, trying embedded raster images when no text is present.
- The English model lives in tessdata/eng.traineddata. If missing, the first OCR request fetches it from the [official Tesseract fast model repository](https://github.com/tesseract-ocr/tessdata_fast) and verifies the expected SHA-256. No resume data is sent. The bundled model works offline. For offline setup keep the model in place. Windows installations missing the C++ runtime use the existing scikit-learn DLL directory.
- To control memory, the parser serializes work, limits expanded Word packages to 80 MiB and OCR images to 26 megapixels. Resize oversized pages to A4 or Letter. Password-protected documents require an unlocked copy.
- Scores are deterministic English-language rules. Contact 10, education 15, skills 20, experience 15, projects 15, certifications 5, length 10 and measurable impact 10. Expand each category to see lost points. Skills use a curated vocabulary. Suggestions are conditional and example bullets are derived from the resume.
- The separate ATS estimate averages verifiable checks using full, half and zero credit for pass, warning and fail. It cannot predict proprietary screening decisions. Columns, table layout, dates, reading order and heading detection are approximate. Mixed layouts and unusual wording can lead to missed or misclassified content.
- Console diagnostics report formats, sizes, page counts, OCR decisions and timings. No external AI service or API key is required.

## Tests

    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    .\.venv\Scripts\python.exe -m tests.browser_check

The optional browser checks require Microsoft Edge at its standard Windows path. Tests use locally generated documents and Arial. No real resume is required.
Run the additional workspace controls and layout checks with `.\.venv\Scripts\python.exe -m tests.ui_check`. Account and tracker tests use temporary SQLite files.

## License

Original project code: MIT License, copyright (c) 2026 Mothe Navadeep Reddy.
See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for bundled OCR data and separately licensed dependencies.

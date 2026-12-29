& {
$ErrorActionPreference = "Stop"

Set-Location "C:\Users\navad\Resumind-AI"

$python = ".\.venv\Scripts\python.exe"

if (!(Test-Path $python)) {
    throw "Virtual environment not found."
}

Write-Host "Backing up existing files..." -ForegroundColor Cyan

$backup = "backup_$(Get-Date -Format yyyyMMdd_HHmmss)"

New-Item -ItemType Directory -Path $backup | Out-Null

Copy-Item app.py "$backup\app.py"

New-Item -ItemType Directory -Force analyzer,tessdata | Out-Null

if (Test-Path "analyzer\resume_parser.py") {
    Copy-Item "analyzer\resume_parser.py" "$backup\resume_parser.py"
}

Write-Host "Installing libraries..." -ForegroundColor Cyan

& $python -m pip install --upgrade flask pymupdf python-docx

if ($LASTEXITCODE -ne 0) {
    throw "Library installation failed."
}

Write-Host "Downloading OCR language data..." -ForegroundColor Cyan

Invoke-WebRequest -Uri "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata" -OutFile ".\tessdata\eng.traineddata.new"

if ((Get-Item ".\tessdata\eng.traineddata.new").Length -lt 1000000) {
    throw "OCR download failed."
}

Move-Item ".\tessdata\eng.traineddata.new" ".\tessdata\eng.traineddata" -Force

Write-Host "Updating resume parser..." -ForegroundColor Cyan

@'
import pymupdf
from pathlib import Path
from io import BytesIO
from docx import Document

OCR_PATH = str(
    Path(__file__).resolve().parent.parent / "tessdata"
)

def extract_resume_text(filename, data):
    filename = filename.lower()
    content = []

    if filename.endswith(".pdf"):
        with pymupdf.open(stream=data, filetype="pdf") as pdf:

            if pdf.needs_pass:
                raise ValueError("Password-protected PDF.")

            if len(pdf) > 10:
                raise ValueError("Maximum 10 pages allowed.")

            for page in pdf:
                text = page.get_text("text", sort=True)

                if not text.strip():
                    print("OCR activated...", flush=True)

                    if page.rect.get_area() > 1000000:
                        raise ValueError("Page dimensions too large.")

                    tp = page.get_textpage_ocr(
                        language="eng",
                        dpi=300,
                        full=True,
                        tessdata=OCR_PATH
                    )

                    text = page.get_text(
                        "text",
                        textpage=tp
                    )

                content.append(text)

    elif filename.endswith(".docx"):
        doc = Document(BytesIO(data))

        for paragraph in doc.paragraphs:
            content.append(paragraph.text)

        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    content.append(cell.text)

    else:
        raise ValueError("Upload a PDF or DOCX file.")

    result = "\n".join(content).strip()
    print("Words extracted:", len(result.split()))
    return result
'@ | Set-Content "analyzer\resume_parser.py" -Encoding UTF8

Write-Host "Updating Flask backend..." -ForegroundColor Cyan

@'
from flask import Flask, render_template, request
from analyzer.resume_parser import extract_resume_text
from werkzeug.serving import make_server
import webbrowser

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    file = request.files.get("resume")

    if not file or not file.filename:
        return "Please upload a resume.", 400

    try:
        text = extract_resume_text(
            file.filename,
            file.read()
        )

        if not text.strip():
            return "OCR could not detect readable text.", 422

        return render_template(
            "results.html",
            filename=file.filename,
            text=text,
            word_count=len(text.split()),
            character_count=len(text)
        )

    except ValueError as error:
        return str(error), 400

    except Exception:
        app.logger.exception("Extraction failed")
        return "Extraction failed. Check the terminal.", 500

if __name__ == "__main__":
    for port in (5000, 5001, 0):
        try:
            server = make_server("127.0.0.1", port, app)
            break
        except (SystemExit, OSError):
            if port == 0:
                raise

    url = f"http://127.0.0.1:{server.server_port}/"
    print("RESUMIND AI 2.0 - OCR ENABLED")
    print(url)
    webbrowser.open(url)
    server.serve_forever()
'@ | Set-Content "app.py" -Encoding UTF8

Write-Host "Checking Python files..." -ForegroundColor Yellow

& $python -m py_compile app.py analyzer\resume_parser.py

if ($LASTEXITCODE -ne 0) {
    throw "Code verification failed. Original files are in $backup"
}

Write-Host "RESUMIND AI UPDATED SUCCESSFULLY" -ForegroundColor Green
Write-Host "Backup saved in $backup" -ForegroundColor Green
Write-Host "Launching website..." -ForegroundColor Cyan

& $python app.py
}from io import BytesIO

import os
import sysconfig
from pathlib import Path

try:
    import pymupdf
except ImportError:
    # Some Windows installations only have the C++ runtime bundled with sklearn.
    runtime = Path(sysconfig.get_path("platlib")) / "sklearn" / ".libs"
    if os.name != "nt" or not (runtime / "msvcp140.dll").is_file():
        raise
    with os.add_dll_directory(str(runtime)):
        import pymupdf

from docx import Document
from flask import Flask, render_template, request

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    file = request.files.get("resume")
    if not file or not file.filename:
        return "Please upload a resume.", 400

    filename = file.filename.lower()
    try:
        if filename.endswith(".pdf"):
            with pymupdf.open(stream=file.read(), filetype="pdf") as pdf:
                text = "\n".join(page.get_text() for page in pdf)
        elif filename.endswith(".docx"):
            document = Document(BytesIO(file.read()))
            text = "\n".join(paragraph.text for paragraph in document.paragraphs)
        else:
            return "Please upload a PDF or DOCX file.", 400
    except Exception:
        return "Unable to read the resume.", 400

    if not text.strip():
        return "No readable text found in the resume.", 400

    return render_template(
        "results.html", filename=file.filename, word_count=len(text.split()), text=text
    )


if __name__ == "__main__":
    app.run()

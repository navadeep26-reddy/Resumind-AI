"""Resumind AI local Flask application."""
import logging
from base64 import b64encode
from pathlib import Path
from threading import Lock

from flask import Flask, abort, redirect, render_template, request, url_for

from analyzer.ocr import OcrUnavailable
from analyzer.resume_parser import ResumeError, extract
from analyzer.report_generator import report
import review_state
import workspace

LIMIT = 10 * 1024 * 1024
app = Flask(__name__)
# Allow multipart headers in addition to the exact file limit enforced below.
app.config.update(MAX_CONTENT_LENGTH=LIMIT + 256 * 1024, SEND_FILE_MAX_AGE_DEFAULT=86400)
parse_lock = Lock()
workspace.install(app, parse_lock)
review_state.install_reviews(app)


@app.url_defaults
def asset_version(endpoint, values):
    if endpoint == "static" and "filename" in values and "v" not in values:
        asset = Path(app.static_folder) / values["filename"]
        if asset.is_file():
            values["v"] = asset.stat().st_mtime_ns


@app.get("/favicon.ico")
def favicon():
    return app.send_static_file("images/logo.svg")


def original_preview(data, edits, text, meta):
    from collections import defaultdict, deque
    from analyzer.visual_review import inspect

    view = inspect(data, "pdf")
    pages = [{"image": image, "marks": []} for image in view["pages"]]
    positions = defaultdict(deque)
    layout = []
    for row in view["rows"]:
        positions[row["text"].strip()].append(row)
        if row["tips"]:
            row["index"] = len(layout)
            layout.append(row)
    # Consume even unflagged occurrences so duplicate lines point to the right page.
    by_line = {edit["line"]: edit for edit in edits}
    for number, line in enumerate(text.split("\n"), 1):
        matches = positions.get(line.strip())
        if matches:
            row = matches.popleft()
            if number in by_line:
                row["edit"] = by_line[number]
                by_line[number]["page"] = row["page"] + 1
    for row in view["rows"]:
        if "edit" not in row and not row["tips"]:
            continue
        target = "edit-" + str(row["edit"]["line"]) if "edit" in row else "layout-" + str(row["index"])
        x,y,w,h = row["box"]
        pages[row["page"]]["marks"].append(dict(target=target,
            box=[round(v*100,4) for v in (x,y,w,h)], text=row["text"][:120],
            automatic=row.get("edit",{}).get("automatic",False)))
    try:
        margins = margin_report(data, "pdf", meta)
    except Exception:
        margins = []
    return dict(pages=pages, layout=layout, margins=margins)


def render_review(item, *, new=False, original_pdf=None, preview_error=None):
    pdf = report(item["filename"], item["today"], item["a"], item["ats"], item["rec"])
    if new:
        review_state.remember(item, pdf, request.form.get("save") in {"1", "on"})
    from analyzer.editor import recommendations
    edits = recommendations(item["text"])
    preview = corrected = None
    if original_pdf is not None:
        from analyzer.visual_review import prepare_download
        try:
            with parse_lock:
                output = prepare_download(original_pdf, edits)
            if output:
                corrected = b64encode(output).decode("ascii")
        except Exception:
            app.logger.warning("Could not prepare a layout-preserving copy.")
        try:
            with parse_lock:
                preview = original_preview(original_pdf, edits, item["text"], item["meta"])
        except Exception:
            app.logger.warning("Unable to render the original PDF preview.")
    from flask import make_response
    response = make_response(render_template("results.html", pdf=b64encode(pdf).decode("ascii"),
        recommended_edits=edits, preview=preview, corrected_pdf=corrected, fresh_pdf=original_pdf is not None, preview_error=preview_error,
        **item))
    response.cache_control.no_store = True
    return response


@app.get("/")
def home():
    if request.args.get("report") == "1":
        item = review_state.current()
        if item:
            return render_review(item)
    return render_template("index.html")


@app.errorhandler(413)
def too_large(error):
    return render_template("index.html", error="Choose a file of 10 MiB or less."), 413


def margin_report(data, kind, meta):
    from io import BytesIO
    from docx import Document
    from analyzer.resume_parser import pymupdf

    notes = []
    def describe(label, values):
        sides = ("left", "right", "top", "bottom")
        sizes = [side + (f" {v:.2f} in" if v is not None else " unknown")
                 for side, v in zip(sides, values)]
        narrow = [side for side, v in zip(sides, values) if v is not None and v < .5]
        notes.append(label + " · " + ", ".join(sizes))
        if narrow:
            notes.append("Consider at least 0.5 in of space on the " + ", ".join(narrow) + ".")

    if kind == "docx":
        for i, section in enumerate(Document(BytesIO(data)).sections, 1):
            if i > 30:
                notes.append("Only the first 30 sections were checked.")
                break
            margins = (section.left_margin, section.right_margin, section.top_margin, section.bottom_margin)
            describe(f"Section {i} margins", [m.inches if m is not None else None for m in margins])
    elif meta["ocr"]:
        notes.append("OCR was needed. Check margins visually in the original scan.")
    else:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            for page in pdf:
                words = page.get_text("words")
                if not words:
                    notes.append(f"Page {page.number + 1} has no measurable text.")
                    continue
                box = pymupdf.Rect(words[0][:4])
                for word in words[1:]:
                    box |= pymupdf.Rect(word[:4])
                box = box * page.rotation_matrix
                describe(f"Page {page.number + 1} estimated text gaps",
                         [v / 72 for v in (box.x0, page.rect.width - box.x1,
                                          box.y0, page.rect.height - box.y1)])
    return notes or ["No margin settings found. Check the original document."]


def preview_pdf(data, kind):
    if kind == "pdf":
        return data
    import os
    import shutil
    import subprocess
    import tempfile
    from zipfile import ZipFile
    from io import BytesIO
    with ZipFile(BytesIO(data)) as archive:
        if sum(info.file_size for info in archive.infolist()) > 100 * 1024 * 1024:
            raise ValueError("Document is too large to render.")
    candidates = [shutil.which("soffice"), shutil.which("libreoffice")]
    for key in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(key):
            candidates.append(str(Path(os.environ[key]) / "LibreOffice/program/soffice.exe"))
    executable = next((p for p in candidates if p and Path(p).is_file()), None)
    if not executable:
        raise ValueError("Install LibreOffice to preview Word resumes in their original layout.")
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        source = folder / "resume.docx"
        source.write_bytes(data)
        subprocess.run([executable, "-env:UserInstallation=" + (folder / "profile").as_uri(),
                        "--headless", "--convert-to", "pdf:writer_pdf_Export",
                        "--outdir", directory, str(source)],
                       capture_output=True, timeout=45, check=True)
        return (folder / "resume.pdf").read_bytes()


@app.post("/workspace/preview")
def upload_preview():
    from flask import jsonify
    from analyzer.resume_parser import pymupdf
    upload = request.files.get("resume")
    kind = Path(upload.filename or "").suffix.lower().lstrip(".") if upload else ""
    if kind not in {"pdf", "docx"}:
        return {"error": "Choose a PDF or DOCX."}, 400
    data = upload.read(LIMIT + 1)
    if len(data) > LIMIT:
        return {"error": "Choose a file up to 10 MiB."}, 413
    try:
        with parse_lock:
            pdf = preview_pdf(data, kind)
            with pymupdf.open(stream=pdf, filetype="pdf") as doc:
                if doc.needs_pass or len(doc) > 30:
                    raise ValueError("Preview supports unlocked documents up to 30 pages.")
                pages = []
                for page in doc:
                    scale = min(1.6, 1400 / max(page.rect.width, page.rect.height))
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
                    pages.append(b64encode(pix.tobytes("png")).decode("ascii"))
        response = jsonify(pages=pages)
        response.cache_control.no_store = True
        return response
    except ValueError as exc:
        return {"error": str(exc)}, 400
    except Exception:
        app.logger.exception("Upload preview failed")
        return {"error": "Unable to render this document. Analysis is still available."}, 400


@app.post("/workspace/check-text")
def check_resume_text():
    from flask import jsonify
    from analyzer.editor import recommendations
    text = request.form.get("text", "")
    if not text.strip() or len(text) > 60000:
        return {"error": "Provide resume text up to 60,000 characters."}, 400
    item = review_state.current()
    if not item or item["text"].strip() != text.strip():
        item = review_state.make_review(text, "Resume draft")
    response = jsonify(edits=recommendations(text), priorities=item["rec"]["tips"][:3])
    response.cache_control.no_store = True
    return response


@app.post("/workspace/correction")
def correction():
    from flask import jsonify, send_file
    from io import BytesIO
    import json
    from analyzer.visual_review import inspect, export_review

    upload = request.files.get("resume")
    kind = Path(upload.filename or "").suffix.lower().lstrip(".") if upload else ""
    if kind not in {"pdf", "docx"}:
        return {"error": "Choose a PDF or DOCX resume."}, 400
    data = upload.read(LIMIT + 1)
    if len(data) > LIMIT:
        return {"error": "Choose a resume up to 10 MiB."}, 413
    try:
        with parse_lock:
            text, meta = extract(data, kind)
            if len(text) > 60000:
                return {"error": "Choose a shorter resume (60,000 characters maximum)."}, 400
            if "edits" in request.form:
                edits = json.loads(request.form["edits"])
                if not isinstance(edits,dict) or not all(isinstance(v,str) for v in edits.values()):
                    return {"error":"Invalid edits."},400
                result = export_review(data,kind,edits,json.loads(request.form.get("resize","[]")))
                response = send_file(BytesIO(result),as_attachment=True,
                                     download_name="resume-corrected."+kind)
                response.cache_control.no_store = True
                return response
            view = inspect(data,kind)
            try:
                notes = margin_report(data, kind, meta)
            except Exception:
                notes = ["Margins unavailable. Check the original document."]
    except ResumeError as exc:
        return {"error": str(exc)}, 400
    except OcrUnavailable:
        return {"error": "OCR unavailable. Try a searchable PDF or DOCX."}, 503
    except Exception:
        app.logger.exception("Document preview failed")
        return {"error":"Cannot preview this document. Try a searchable PDF."},400
    if meta["columns"] or meta["tables"]:
        notes.append("Possible columns or tables. Verify the reading order in the extracted text.")
    if meta["ocr"]:
        notes.append("Check names, numbers and spelling after OCR.")
    from analyzer.editor import check_rows, recommendations
    check_rows(view["rows"])
    scan_edits = recommendations(text) if meta["ocr"] else []
    priorities = review_state.make_review(text, upload.filename, meta)["rec"]["tips"][:3]
    response = jsonify(text=text, notes=notes, view=view, scan_edits=scan_edits, priorities=priorities)
    response.cache_control.no_store = True
    return response


@app.post("/analyze")
def analyze():
    upload = request.files.get("resume")
    if not upload or not upload.filename:
        return render_template("index.html", error="Choose a PDF or DOCX resume."), 400
    name = upload.filename.replace("\\", "/").rsplit("/", 1)[-1]
    kind = name.rpartition(".")[2].lower()
    if "." not in name or kind not in {"pdf", "docx"}:
        return render_template("index.html", error="Use a PDF or DOCX file."), 400
    data = upload.read(LIMIT + 1)
    if len(data) > LIMIT:
        abort(413)
    try:
        with parse_lock:
            text, meta = extract(data, kind)
    except ResumeError as exc:
        return render_template("index.html", error=str(exc)), 400
    except OcrUnavailable:
        return render_template("index.html", error=(
            "OCR could not read this document. Check tessdata/eng.traineddata "
            "or export a searchable PDF."
        )), 503
    original_pdf = data if kind == "pdf" else None
    preview_error = None
    if kind == "docx":
        try:
            with parse_lock:
                original_pdf = preview_pdf(data, kind)
        except Exception:
            app.logger.exception("Word preview conversion failed")
            preview_error = "Word preview unavailable. Install LibreOffice and restart the app, or upload a PDF exported from Word."
    return render_review(review_state.make_review(text, name, meta), new=True,
                         original_pdf=original_pdf, preview_error=preview_error)


@app.post("/workspace/analyze")
def analyze_edits():
    text = request.form.get("text", "").strip()
    if not text or len(text) > 60000:
        return "Provide resume text up to 60,000 characters.", 400
    name = request.form.get("name", "").strip()[:100] or "Resume draft"
    return render_review(review_state.make_review(text, name), new=True)


@app.post("/workspace/select")
def select_review():
    key = request.form.get("id", type=int)
    if key is None:
        abort(400)
    review_state.state()["current"] = review_state.load_saved(key)
    return redirect(url_for("home", report=1))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="127.0.0.1", port=5000)

"""Resumind AI local Flask application."""
import logging
from base64 import b64encode, b64decode
from pathlib import Path
from threading import Lock

from flask import Flask, abort, redirect, render_template, request, url_for, make_response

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


@app.get("/robots.txt")
def robots_txt():
    response = make_response("User-agent: *\nAllow: /\nSitemap: https://resumind-ai-production.up.railway.app/sitemap.xml\n")
    response.mimetype = "text/plain"
    return response


@app.get("/sitemap.xml")
def sitemap_xml():
    response = make_response(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        '<url><loc>https://resumind-ai-production.up.railway.app/</loc></url>'
        '</urlset>'
    )
    response.mimetype = "application/xml"
    return response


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


def render_review(item, *, new=False, original_pdf=None, preview_error=None, original_data=None, original_kind=None):
    pdf = report(item["filename"], item["today"], item["a"], item["ats"], item["rec"])
    if new:
        review_state.remember(item, pdf, request.form.get("save") in {"1", "on"})
        if original_data is not None:
            review_state.remember_original(item, original_data, original_kind)
            review_state.state()["analyzed"] = {k:item[k] for k in ("text","filename","key")}
    from analyzer.editor import recommendations
    edits = recommendations(item["text"])
    preview = corrected = verified = None
    if original_pdf is not None:
        from analyzer.visual_review import prepare_download
        try:
            with parse_lock:
                output = prepare_download(original_pdf, edits)
                if output:
                    from collections import Counter
                    from analyzer.verification import check_file, issues, compact
                    expected = Counter(compact(e["after"]) for e in edits if e.get("automatic"))
                    verified = check_file(output, "pdf", issues(item["text"]), expected)
                    if verified["missing"] or verified["remaining"]:
                        output = None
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
        recommended_edits=edits, preview=preview, corrected_pdf=corrected, verified=verified,
        fresh_pdf=original_pdf is not None, preview_error=preview_error,
        correction_token=item.get("original_token"), **item))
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
    from analyzer.word_preview import convert_word
    return convert_word(data)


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


def correction_payload(data, kind, name, *, replace=False):
    from analyzer.visual_review import inspect, pdf_edit_eligibility
    from analyzer.editor import check_rows, recommendations
    text, meta = extract(data, kind)
    if len(text) > 60000:
        raise ResumeError("Choose a shorter resume (60,000 characters maximum).")
    view = inspect(data, kind)
    try:
        notes = margin_report(data, kind, meta)
    except Exception:
        notes = ["Margins unavailable. Check the original document."]
    check_rows(view["rows"])
    preview_error = None
    if kind == "pdf":
        pdf_edit_eligibility(data, view["rows"])
    else:
        # Keep DOCX paragraph indices for export. Render the actual Word file,
        # never substitute an HTML reconstruction of the document.
        try:
            from collections import Counter
            render_pdf = preview_pdf(data, kind)
            rendered = inspect(render_pdf, "pdf")
            view["pages"] = rendered["pages"]
            by_text = {r["text"].strip(): r for r in rendered["rows"]}
            counts = Counter(r["text"].strip() for r in rendered["rows"])
            word_counts = Counter(r["text"].strip() for r in view["rows"])
            for row in view["rows"]:
                key = row["text"].strip()
                if key and counts[key] == word_counts[key] == 1:
                    position = by_text[key]
                    row.update(page=position["page"], box=position["box"])
        except Exception as exc:
            preview_error = str(exc) if isinstance(exc, ValueError) else "Word preview unavailable. Export to PDF or install LibreOffice."
            view["pages"] = []
    if meta["columns"] or meta["tables"]:
        notes.append("Possible columns or tables. Verify the reading order in the original document.")
    if meta["ocr"]:
        notes.append("Some text was recovered using OCR. Check names, numbers and spelling against the original.")
        if kind == "pdf" or not preview_error:
            from analyzer.scans import scan_words, replacement_size
            words = scan_words(data if kind == "pdf" else render_pdf)
            check_rows(words)
            for word in words:
                word["fits"] = word["spacing"] or bool(replacement_size(word["suggested"], word["aspect"], 1))
            view["image_based"] = bool(words)
            view["rows"].extend(words)
    # Include report-level suggestions that could not be matched to visible rows.
    row_text = {r["text"].strip() for r in view["rows"]}
    # Wrapped DOCX paragraphs and PDF extraction order often differ. Do not
    # duplicate edits already shown in the actual original document.
    manual = [e for e in recommendations(text) if e["before"].strip()
              and not any(e["before"].strip() in line for line in row_text)
              and e["before"] != e["after"]] if meta["ocr"] else []
    for row in view["rows"]:
        if kind == "docx" and not row["editable"] and row["text"] != row["suggested"]:
            row["advice"].append("This paragraph has a link, drawing or field. Make this change in Word to preserve it.")
    review = review_state.make_review(text, name, meta)
    payload = dict(name=name, text=text, notes=notes, view=view, manual_edits=manual,
                   scan_edits=manual if meta["ocr"] else [], preview_error=preview_error,
                   priorities=review["rec"]["tips"][:3])
    if replace:
        review_state.remember(review, None, False)
        payload["review_token"] = review_state.remember_original(review, data, kind)
    return payload


@app.get("/workspace/correction/current")
def current_correction():
    from flask import jsonify
    item = review_state.original(request.args.get("review"))
    if item is None:
        return {"error": "The original upload has expired or was replaced. Please upload the original document again."}, 404
    try:
        with parse_lock:
            payload = correction_payload(item["data"], item["kind"], item["name"])
        payload["review_token"] = item["token"]
        return jsonify(payload)
    except (ResumeError, ValueError) as exc:
        return {"error": str(exc)}, 400
    except OcrUnavailable:
        return {"error": "OCR unavailable. Try a searchable PDF or DOCX."}, 503
    except Exception:
        app.logger.exception("Correction handoff failed")
        return {"error": "Unable to review this document. Try uploading the original again."}, 400


@app.post("/workspace/correction")
def correction():
    from flask import jsonify, send_file
    from io import BytesIO
    import json
    from analyzer.verification import verify

    token = request.form.get("review")
    if token:
        item = review_state.original(token)
        if item is None:
            return {"error": "The original upload has expired or was replaced. Upload the document again."}, 404
        data, kind, name = item["data"], item["kind"], item["name"]
    else:
        upload = request.files.get("resume")
        kind = Path(upload.filename or "").suffix.lower().lstrip(".") if upload else ""
        if kind not in {"pdf", "docx"}:
            return {"error": "Choose a PDF or DOCX resume."}, 400
        data = upload.read(LIMIT + 1)
        name = Path(upload.filename.replace("\\", "/")).name
    if len(data) > LIMIT:
        return {"error": "Choose a resume up to 10 MiB."}, 413
    try:
        with parse_lock:
            if "edits" in request.form:
                edits = json.loads(request.form["edits"])
                if not isinstance(edits,dict) or not all(isinstance(v,str) for v in edits.values()):
                    return {"error":"Invalid edits."},400
                resize = json.loads(request.form.get("resize","[]"))
                # Validate parsing and limits even for direct upload export requests.
                text, _ = extract(data, kind)
                if len(text) > 60000:
                    raise ResumeError("Choose a shorter resume (60,000 characters maximum).")
                bundle = request.form.get("verify") == "1"
                output_kind = request.form.get("format", kind)
                if output_kind not in {"docx", "pdf"}:
                    raise ResumeError("Invalid export format.")
                render = request.form.get("render") != "0" if bundle else output_kind == "pdf"
                payload = verify(data, kind, text, edits, resize,
                                 json.loads(request.form.get("indent","[]")), render)
                if bundle:
                    response = jsonify(payload)
                elif payload["warning"]:
                    raise ResumeError(payload["warning"])
                elif request.form.get("preview") == "1":
                    if output_kind != "pdf":
                        raise ResumeError("Preview requires a PDF rendering.")
                    response = jsonify(pages=payload["pages"], reports=payload["reports"])
                else:
                    verification = payload["reports"][output_kind]
                    if verification.get("error") or verification["missing"]:
                        raise ResumeError("Open Resume Correction to review unconfirmed edits before downloading.")
                    response = send_file(BytesIO(b64decode(payload["files"][output_kind])),
                                         as_attachment=True, download_name="resume-corrected."+output_kind)
                    response.headers["X-Remaining-Errors"] = str(verification["remaining"])
                response.cache_control.no_store = True
                return response
            payload = correction_payload(data, kind, name, replace=not token)
        return jsonify(payload)
    except (ResumeError, ValueError) as exc:
        return {"error": str(exc)}, 400
    except OcrUnavailable:
        return {"error": "OCR unavailable. Try a searchable PDF or DOCX."}, 503
    except Exception:
        app.logger.exception("Document preview failed")
        return {"error":"Cannot preview this document. Try a searchable PDF."},400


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
        except ValueError as exc:
            preview_error = str(exc)
        except Exception:
            app.logger.exception("Word preview conversion failed")
            preview_error = "Word preview unavailable. Try exporting your resume as PDF."
    return render_review(review_state.make_review(text, name, meta), new=True,
                         original_pdf=original_pdf, preview_error=preview_error, original_data=data, original_kind=kind)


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

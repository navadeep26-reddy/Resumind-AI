import logging
import os
import re
import sysconfig
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

try:
    import pymupdf
except ImportError:
    runtime = Path(sysconfig.get_path("platlib")) / "sklearn" / ".libs"
    if os.name != "nt" or not (runtime / "msvcp140.dll").is_file():
        raise
    with os.add_dll_directory(str(runtime)):
        import pymupdf

from .ocr import OcrUnavailable, ensure_language
from docx import Document
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from .ocr import recognize


def _paragraphs(root):
    # Walk the XML so nested tables and drawing text boxes are included.
    for paragraph in root.xpath(".//w:p"):
        # Word may store a second copy of a drawing for older readers.
        if paragraph.xpath("ancestor::*[local-name()='Fallback'][../*[local-name()='Choice']//w:txbxContent//w:t]"):
            continue
        parts = []
        for node in paragraph.xpath(".//w:t | .//w:tab | .//w:br | .//w:cr"):
            # An anchored text box has its own paragraphs inside an outer one.
            if next(node.iterancestors(qn("w:p"))) is paragraph:
                parts.append((node.text or "") if node.tag == qn("w:t") else " ")
        text = "".join(parts).strip()
        if text:
            yield text


def extract_docx(stream, meta):
    with ZipFile(stream) as archive:
        if sum(i.file_size for i in archive.infolist()) > 80 * 1024**2:
            raise ResumeError("This Word document expands beyond 80 MB. Export it as PDF.")
    document = Document(stream)
    meta["tables"] = bool(document.element.body.xpath(".//w:tbl"))
    meta["columns"] = bool(document.element.body.xpath('.//w:cols[@w:num > 1]'))
    lines = []
    for kind in (RT.HEADER, None, RT.FOOTER):
        if kind is None:
            lines.extend(_paragraphs(document.element.body))
        else:
            for rel in document.part.rels.values():
                if rel.reltype == kind and not rel.is_external:
                    lines.extend(_paragraphs(rel.target_part.element))

    if len(" ".join(lines).split()) < 35:
        from PIL import Image
        candidates = []
        for part in document.part.package.parts:
            if not part.content_type.startswith("image/") or "/media/" not in part.partname:
                continue
            try:
                with Image.open(BytesIO(part.blob)) as image:
                    width, height = image.size
                if width < 48 or height < 12 or width * height > 26000000:
                    continue
                candidates.append((width * height, part))
            except (OSError, ValueError, Image.DecompressionBombError):
                continue
        # Prioritize substantial images rather than spending OCR on decorative icons.
        selected = sorted(candidates, key=lambda item: item[0], reverse=True)[:60]
        selected_ids = {id(part) for _, part in selected}
        for _, part in candidates:
            if id(part) not in selected_ids:
                continue
            meta["ocr"] += 1
            try:
                recognized = recognize(part.blob)
            except OcrUnavailable:
                raise
            except (OSError, ValueError):
                continue
            if recognized.strip():
                lines.append(recognized)
        if len(candidates) > len(selected):
            log.warning("OCR limited to 60 substantial embedded images.")
    return "\n".join(lines)


class ResumeError(ValueError):
    pass


log = logging.getLogger("resumind")


def ocr_lines(textpage):
    """Preserve OCR word boundaries even when one visual row has several spans."""
    rows = []
    prev = None
    for word in textpage.extractWORDS():
        x, y, _, bottom, token, block, line, _ = word
        same_row = prev and block == prev[5] and (
            line == prev[6] or (x >= prev[2] and abs(bottom-prev[3]) < (bottom-y)*.4)
        )
        if not same_row:
            rows.append([])
        rows[-1].append(token)
        prev = word
    return "\n".join(" ".join(row) for row in rows)


def has_grid(paths):
    """Detect intersecting borders, including tables with empty cells."""
    horizontal, vertical = [], []
    for path in paths:
        for item in path["items"]:
            if item[0] != "l":
                continue
            (x1, y1), (x2, y2) = item[1:3]
            if abs(y2-y1) < 1 and abs(x2-x1) > 25:
                horizontal.append((y1, min(x1,x2), max(x1,x2)))
            elif abs(x2-x1) < 1 and abs(y2-y1) > 25:
                vertical.append((x1, min(y1,y2), max(y1,y2)))
    rows = {round(y) for y, left, right in horizontal
            if len({round(x) for x, top, bottom in vertical
                    if left-1 <= x <= right+1 and top-1 <= y <= bottom+1}) >= 3}
    return len(rows) >= 3


def read_pdf(data, meta):
    pages = []
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass:
            raise ResumeError("This PDF is locked. Upload an unlocked copy.")
        meta["pages"] = len(pdf)
        if len(pdf)>30:
            raise ResumeError("Choose a resume with up to 30 pages.")
        for page in pdf:
            native = page.get_textpage(flags=pymupdf.TEXTFLAGS_TEXT)
            raw = native.extractText().strip()
            blocks = native.extractBLOCKS() if raw else ()
            middle = page.rect.width / 2
            left = [b for b in blocks if b[2] < middle and b[3]-b[1] > 32]
            right = [b for b in blocks if b[0] > middle and b[3]-b[1] > 32]
            if any(min(a[3], b[3])-max(a[1], b[1]) > 30 for a in left for b in right):
                meta["columns"] = True
            area = page.rect.get_area()
            images = page.get_image_info()
            scan = bool(raw) and (any(pymupdf.Rect(i["bbox"]).get_area() > area * .25
                       for i in images) or (len(raw)<32 and bool(images)))
            sparse = len(raw.split()) < 35
            artifacts = raw.count("\ufffd") > len(raw) * .03
            shapes = bool(raw) and sparse and len(page.get_bboxlog()) > 60
            if raw and not scan and not shapes and not meta["tables"]:
                # Avoid table analysis on pages composed of thousands of glyph paths.
                paths = page.get_cdrawings()
                if 0 < len(paths) < 200 and sum(len(p["items"]) for p in paths) < 500:
                    try:
                        if has_grid(paths) or page.find_tables(strategy="lines_strict").tables:
                            meta["tables"] = True
                    except Exception as exc:
                        log.info("Table detection skipped: %s", type(exc).__name__)
            use_ocr = not re.search(r"\w", raw) or artifacts or scan or shapes
            if use_ocr:
                if meta.get("attempts",0)>=12:
                    raise ResumeError("Upload at most 12 scanned pages at a time.")
                meta["attempts"]=meta.get("attempts",0)+1
                if area * (300 / 72)**2 > 26000000:
                    raise ResumeError("This page is too large for OCR. Export at A4 or Letter size.")
                try:
                    tp = page.get_textpage_ocr(language="eng", dpi=300, full=True,
                                                tessdata=str(ensure_language()))
                    result = ocr_lines(tp)
                except Exception as exc:
                    log.warning("OCR failure: %s", type(exc).__name__)
                    raise OcrUnavailable() from exc
                if artifacts or len(result.split()) > len(raw.split()) or not raw:
                    raw = result
                    meta["ocr"] += 1
            log.info("PDF page %d/%d OCR attempted=%s words=%d", page.number+1,
                     len(pdf), use_ocr, len(raw.split()))
            if not raw:
                meta["blank"] += 1
            pages.append(raw)
    return "\n".join(pages)


def extract(data, kind):
    meta = dict(kind=kind, ocr=0, blank=0, pages=None, tables=None, columns=None)
    if not data:
        raise ResumeError("The file is empty. Choose a saved copy of your resume.")
    if data.startswith(bytes.fromhex("D0CF11E0")):
        raise ResumeError("This document may be locked or in an older Word format. Save an unlocked DOCX.")
    if kind == "pdf" and b"%PDF-" not in data[:1024]:
        raise ResumeError("This file does not appear to be a PDF. Export a new copy.")
    try:
        text = read_pdf(data, meta) if kind == "pdf" else extract_docx(BytesIO(data), meta)
    except (ResumeError, OcrUnavailable):
        raise
    except Exception as exc:
        log.warning("Parser failed format=%s error=%s", kind, type(exc).__name__)
        raise ResumeError("We couldn't open this document. Check for damage or password protection and export a new copy.") from exc
    text = text.replace("\x00", "").strip()
    if not any(c.isalnum() for c in text):
        raise ResumeError("No readable words found. Try a sharper scan or export a searchable PDF.")
    log.info("Format=%s bytes=%d words=%d OCR units=%d blank pages=%d",
             kind, len(data), len(text.split()), meta["ocr"], meta["blank"])
    return text, meta

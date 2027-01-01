"""Word-level OCR with server-verified locations on scanned pages."""
from io import BytesIO


from docx import Document
from docx.enum.section import WD_SECTION
from docx.shared import Pt

from .ocr import ensure_language
from .resume_parser import ResumeError, pymupdf as pdf


def replacement_size(value, width, height):
    if not value.isascii() or not value.isprintable() or not value.strip() or len(value) > 100:
        return 0
    size = min(height * 1.06, width / pdf.get_text_length(value, fontsize=1))
    return size if size >= height * .72 else 0


def scan_words(data, replacements=None, retry_words=(), evidence=None):
    from collections import defaultdict
    from tesserocr import PyTessBaseAPI
    from .editor import JOIN
    from .raster import image_page, raster, read_words, gap_plan, add_gap, searchable
    rows = []
    pending = dict(replacements or {})
    with pdf.open(stream=data, filetype="pdf") as doc, PyTessBaseAPI(
        path=str(ensure_language()), lang="eng"
    ) as engine:
        for page in doc:
            if not image_page(page) or page.rotation or any(a.type[1]=="Redact" for a in page.annots()):
                continue
            image, scale = raster(page)
            words = read_words(engine,image)
            grouped = defaultdict(list)
            for word in words:
                grouped[word["line"]].append(word)
            shifts = []
            redraw = False
            for word in words:
                text, bounds = word["text"], word["bounds"]
                x, y, right, bottom = bounds
                x, y, right, bottom = x-2, y-2, right+2, bottom+2
                width, height = right-x, bottom-y
                crop = image.crop(bounds)
                rim = image.crop((x-1,y-1,right+1,bottom+1)).convert("L")
                edges = [(0,0,width+2,1),(0,height+1,width+2,height+2),
                         (0,0,1,height+2),(width+1,0,width+2,height+2)]
                ink = min(crop.resize((32,16)).get_flattened_data(), key=sum)
                safe = (height >= 12 and width > height and max(ink) < 150
                        and all(rim.crop(e).getextrema()[0] >= 210 for e in edges))
                match = None if "@" in text or "/" in text else JOIN.search(text)
                plan = gap_plan(image,word,grouped[word["line"]],match.start()) if match else None
                box = [x/image.width,y/image.height,width/image.width,height/image.height]
                key = "scan" + str(len(rows))
                rows.append(dict(text=text,page=page.number,box=box,key=key,
                                 confidence=word["confidence"],editable=bool(plan) or safe,
                                 spacing=bool(plan), corroborated=bool(plan and (word.get("corroborated")
                                    or plan[-1] or word["confidence"]>=80)),
                                 aspect=width/height,sizes=[],tips=[]))
                if key not in pending:
                    continue
                value = pending.pop(key)
                if evidence is not None:
                    evidence.append((page.number,text,value,box))
                if plan and value == JOIN.sub(" ",text):
                    shifts.append(plan)
                    continue
                if not safe:
                    raise ResumeError("Use a short replacement on a clear white background.")
                rect = pdf.Rect(x/scale,y/scale,right/scale,bottom/scale)
                size = replacement_size(value, rect.width, rect.height)
                if not size:
                    raise ResumeError(f"Replacement for {text} is too wide. Shorten it or undo.")
                baseline = .18 if " ".join(value.split()) in retry_words else .21
                page.draw_rect(rect,color=None,fill=(1,1,1))
                page.insert_text((rect.x0,rect.y1-size*baseline),value,fontsize=size,
                                 color=tuple(c/255 for c in ink))
                redraw = True
            if replacements is not None and words:
                if redraw:
                    image,_ = raster(page)
                for plan in sorted(shifts,reverse=True):
                    add_gap(image,plan)
                final = read_words(engine,image) if redraw or shifts else words
                if not final:
                    raise ResumeError("No visible text could be verified.")
                blank = doc.get_new_xref()
                doc.update_object(blank,"<<>>")
                doc.update_stream(blank,b"")
                page.set_contents(blank)
                searchable(page,image,final)
                page.clean_contents()
        if pending:
            raise ResumeError("OCR locations changed. Reopen the original.")
        if replacements is not None:
            return doc.tobytes(garbage=4,deflate=True)
    return rows


def page_docx(data):
    """Place corrected pages at original size in Word, without reflow."""
    doc = Document()
    with pdf.open(stream=data, filetype="pdf") as source:
        for page in source:
            section = doc.add_section(WD_SECTION.NEW_PAGE) if page.number else doc.sections[0]
            w, h = page.rect.width, page.rect.height
            if not (72 <= w <= 1584 and 72 <= h <= 1584):
                raise ResumeError("Page size outside Word limits. Download the PDF.")
            section.page_width, section.page_height = Pt(w), Pt(h)
            section.top_margin = section.bottom_margin = Pt(0)
            section.left_margin = section.right_margin = Pt(0)
            p = doc.add_paragraph()
            p.paragraph_format.space_after = p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = Pt(h-2)
            scale = min(2.5, 2400/max(w,h))
            image = page.get_pixmap(matrix=pdf.Matrix(scale,scale)).tobytes("png")
            p.add_run().add_picture(BytesIO(image), width=Pt(w*(h-3)/h), height=Pt(h-3))
    out = BytesIO()
    doc.save(out)
    return out.getvalue()

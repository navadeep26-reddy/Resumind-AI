"""Visual review of original documents. Never reconstruct an upload from plain text."""
from base64 import b64encode
from collections import Counter
from io import BytesIO
from zipfile import ZipFile
from difflib import SequenceMatcher

from docx import Document
from docx.oxml.ns import qn
from docx.text.run import Run
from docx.shared import Pt
from docx.text.paragraph import Paragraph
from docx.table import Table
from .resume_parser import pymupdf as pdf, ResumeError


def pdf_view(data):
    pages, lines = [], []
    with pdf.open(stream=data, filetype='pdf') as doc:
        if doc.needs_pass or len(doc) > 30:
            raise ResumeError("Visual review supports unlocked documents up to 30 pages.")
        for page in doc:
            w, h = page.rect.width, page.rect.height
            scale = min(1350, 5600 / len(doc) ** .5) / max(w, h)
            pix = page.get_pixmap(matrix=pdf.Matrix(scale, scale), alpha=False)
            pages.append(b64encode(pix.tobytes("png")).decode())
            group = []
            for block in page.get_text("dict", flags=0)["blocks"]:
                for line in block.get("lines", []):
                    spans = [s for s in line["spans"] if s["text"].strip()]
                    if not spans:
                        continue
                    rect = pdf.Rect(line["bbox"]) * page.rotation_matrix
                    sizes = sorted({round(s["size"], 1) for s in spans})
                    group.append(dict(text="".join(s["text"] for s in line["spans"]),
                        page=page.number, sizes=sizes, left=round(rect.x0),
                        box=[rect.x0/w,rect.y0/h,rect.width/w,rect.height/h],
                        source=line["bbox"], tips=[]))
            common = Counter(round(r["left"]/3)*3 for r in group)
            if common:
                edge, count = common.most_common(1)[0]
                for row in group:
                    delta = row["left"] - edge
                    if count >= 3 and 4 <= abs(delta) <= 14 and common[round(row["left"]/3)*3] == 1:
                        row["tips"].append(f"Alignment · starts {abs(delta)} pt {'right' if delta>0 else 'left'} of the common left edge. Check the indent.")
                    x,y,rw,rh = row["box"]
                    if min(x*w, (1-x-rw)*w, y*h, (1-y-rh)*h) < 36:
                        row["tips"].append("Margin · text is within 0.5 in of the page edge.")
            lines.extend(group)
    return dict(kind="pdf", pages=pages, rows=lines)


def inherited(style, attr, prop):
    for _ in range(12):
        if style is None:
            break
        value = getattr(getattr(style, attr), prop)
        if value is not None:
            return value
        style = style.base_style


def word_view(data):
    doc = Document(BytesIO(data))
    section = doc.sections[0]
    def pts(value, default):
        return round(value.pt,1) if value is not None else default
    rows = []
    def paragraph(p, in_table=False):
        if len(rows) >= 3000:
            raise ResumeError("Too many paragraphs for visual review.")
        fmt = p.paragraph_format
        align = fmt.alignment
        if align is None:
            align = inherited(p.style,"paragraph_format","alignment")
        align = {1:"center",2:"right",3:"justify"}.get(align,"left")
        runs = []
        for node in p._p.xpath(".//w:r"):
            run = Run(node,p)
            if not run.text:
                continue
            def font(prop):
                value = getattr(run.font,prop)
                if value is None:
                    value = inherited(run.style,"font",prop)
                if value is None:
                    value = inherited(p.style,"font",prop)
                return value
            color = run.font.color.rgb
            runs.append(dict(text=run.text,size=pts(font("size"),None),
                bold=bool(font("bold")),italic=bool(font("italic")),name=font("name"),
                color=str(color) if color else None))
        indent = fmt.left_indent
        if indent is None:
            indent = inherited(p.style,"paragraph_format","left_indent")
        row = dict(text="".join(s["text"] for s in runs),runs=runs,align=align,
            sizes=sorted({s["size"] for s in runs if s["size"]}),left=pts(indent,0),
            after=pts(fmt.space_after,5),tips=[],style=p.style.name,
            plain=not in_table and not bool(p._p.xpath(".//w:numPr | .//w:tab | .//w:drawing | .//w:fldChar")) and not p.style.name.lower().startswith(("heading","list","title")),
            editable=not bool(p._p.xpath(".//w:fldChar | .//w:drawing | .//w:instrText | .//w:hyperlink")))
        rows.append(row)
        return len(rows)-1

    blocks = []
    for item in doc.iter_inner_content():
        if isinstance(item,Paragraph):
            blocks.append(paragraph(item))
        elif isinstance(item,Table):
            blocks.append([[[paragraph(p, True) for p in cell.paragraphs] for cell in row.cells]
                           for row in item.rows])
    positions = Counter((r["style"],r["align"],r["left"]) for r in rows if r["text"].strip() and r["plain"])
    for row in rows:
        key = (row["style"],row["align"],row["left"])
        if row["text"].strip() and row["plain"] and positions[key] == 1:
            for (style,align,left),count in positions.most_common(8):
                if style == row["style"] and count >= 3:
                    row["tips"].append(f"Alignment · {row['align']}, {row['left']} pt indent. Other {style} paragraphs use {align}, {left} pt. Check consistency.")
                    if align==row["align"]=="left" and 4 <= abs(left-row["left"]) <= 14 and row["editable"]:
                        row["indent_target"] = left
                    break
    return dict(kind="docx",rows=rows,blocks=blocks,width=pts(section.page_width,612),height=pts(section.page_height,792),
        padding=[pts(getattr(section,k+"_margin"),54) for k in ("top","right","bottom","left")])


def inspect(data,kind):
    view = pdf_view(data) if kind=="pdf" else word_view(data)
    for row in view["rows"]:
        sizes = row["sizes"]
        if sizes and sizes[0] < 10:
            row["tips"].append(f"Font size · {sizes[0]:g} pt. Consider 10–12 pt for body text.")
        if len(sizes)>1 and sizes[-1]-sizes[0] >= 2:
            row["tips"].append("Typography · mixed sizes on this line. Check the emphasis.")
    return view


def _face(name):
    import re
    name = re.sub('[^a-z0-9]', '', name.split('+')[-1].lower())
    return name.removesuffix('mt').removesuffix('regular')


def _font_for(page, span, text, cache):
    name = span["font"].split("+")[-1]
    key = (page.number, name)
    if key in cache:
        font, alias, buffer = cache[key]
    else:
        font = None
        buffer = None
        for xref, _, _, base, *_ in page.get_fonts():
            if xref and _face(base) == _face(name):
                try:
                    buffer = page.parent.extract_font(xref)[3]
                    if buffer:
                        font = pdf.Font(fontbuffer=buffer)
                        alias = f"Resumind{xref}"
                        break
                except Exception:
                    continue
        if font is None:
            standard = {pdf.Font(fontname=n).name:n for n in
                        ("helv","hebo","heit","hebi","tiro","tibo","tiit","tibi","cour","cobo","coit","cobi")}
            alias = standard.get(name)
            if not alias:
                raise ResumeError(f"Cannot reuse {name}. Deselect this edit or use the Word original.")
            font = pdf.Font(fontname=alias)
            buffer = None
        cache[key] = font, alias, buffer
    if any(not font.has_glyph(ord(ch)) or (not buffer and ord(ch)>255) for ch in text):
        raise ResumeError(f"The embedded {name} font lacks a required character. Deselect this edit or use Word.")
    return font, alias, buffer


def _split_edits(spans, replacement):
    # Retain each run's style when a suggestion spans bold and regular text.
    parts = [s["text"] for s in spans]
    original = "".join(parts)
    starts = []
    pos = 0
    for part in parts:
        starts.append(pos)
        pos += len(part)
    for op,a,b,c,d in reversed(SequenceMatcher(None,original,replacement).get_opcodes()):
        if op == "equal":
            continue
        for i,lo in enumerate(starts):
            hi = lo + len(spans[i]["text"])
            here = lo <= a < hi or (i == len(parts)-1 and a == len(original))
            if not here and (hi <= a or lo >= b):
                continue
            parts[i] = parts[i][:max(0,a-lo)] + (replacement[c:d] if here else "") + parts[i][max(0,b-lo):]
    return parts


def _plan_line(page, line, value, spans_on_page, fonts):
    if (tuple(line["dir"]) != (1,0) or len(value)>5000 or
            any(ch in value for ch in "\r\n\x00")):
        raise ResumeError(f"Cannot safely edit this line on page {page.number+1}.")
    strips, writes = [], []
    for i,(span,new) in enumerate(zip(line["spans"],_split_edits(line["spans"],value))):
        if new == span["text"]:
            continue
        rect = pdf.Rect(span["bbox"])
        origin = pdf.Point(span["origin"])
        size = span["size"]
        # A narrow strip removes only glyphs on the intended baseline.
        strip = pdf.Rect(rect.x0+.05,origin.y-size*.38,rect.x1-.05,origin.y-size*.22)
        if strip.is_empty or any(other is not span and other["text"].strip() and
                pdf.Rect(other["bbox"]).intersects(strip) for other in spans_on_page):
            raise ResumeError(f"Overlapping text on page {page.number+1}. Deselect the edit near “{span['text'][:35]}”.")
        strips.append(strip)
        if not new.strip():
            continue
        font, alias, buf = _font_for(page,span,new,fonts)
        width = font.text_length(new,fontsize=size)
        # A trailing span may grow into genuinely empty space on its own baseline.
        # Never cross the next text block, original page margin or a drawing edge.
        limit = rect.x1
        if i == len(line["spans"])-1 and not page.rotation:
            limit = max(limit, min(rect.x1 + 48, page.rect.width - 36))
            for other in spans_on_page:
                if other is span or not other["text"].strip():
                    continue
                bounds = pdf.Rect(other["bbox"])
                if bounds.x0 >= rect.x1 and bounds.y0 < rect.y1 and bounds.y1 > rect.y0:
                    limit = min(limit, bounds.x0 - 2)
            for drawing in page.get_drawings():
                bounds = drawing["rect"]
                if bounds.y0 < rect.y1 and bounds.y1 > rect.y0:
                    for edge in (bounds.x0, bounds.x1):
                        if edge >= rect.x1:
                            limit = min(limit, edge - 2)
            limit = max(limit, rect.x1)
        scale = min(1, (limit-origin.x)/max(.01,width))
        if scale < .8:
            raise ResumeError(f"Correction would overflow page {page.number+1} near “{new[:35]}”. Deselect it or edit the Word original.")
        writes.append((origin,new,alias,buf,size,scale,pdf.sRGB_to_pdf(span["color"])))
    return strips, writes


def pdf_edit_eligibility(data, rows):
    """Flag only replacements that pass the same layout checks as export."""
    fonts = {}
    index = 0
    with pdf.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            lines = [line for block in page.get_text("dict", flags=0)["blocks"]
                     for line in block.get("lines", [])
                     if any(s["text"].strip() for s in line["spans"])]
            spans = [span for line in lines for span in line["spans"]]
            pending = any(mark.type[1] == "Redact" for mark in page.annots())
            for line in lines:
                row = rows[index]
                index += 1
                row["editable"] = False
                if row["suggested"] == row["text"]:
                    continue
                try:
                    if pending:
                        raise ResumeError("Resolve pending redactions in the original before editing.")
                    _plan_line(page, line, row["suggested"], spans, fonts)
                    row["editable"] = True
                except ResumeError as exc:
                    row["advice"].append(str(exc))
    return rows


def correct_pdf(data, edits, *, skipped=None):
    index = 0
    used = set()
    fonts = {}
    with pdf.open(stream=data,filetype="pdf") as doc:
        for page in doc:
            changes = []
            spans_on_page = []
            for block in page.get_text("dict",flags=0)["blocks"]:
                for line in block.get("lines",[]):
                    spans = line["spans"]
                    if not any(s["text"].strip() for s in spans):
                        continue
                    spans_on_page.extend(spans)
                    key = str(index)
                    index += 1
                    if key not in edits:
                        continue
                    used.add(key)
                    changes.append((key,line,edits[key]))
            # Strip review annotations from the copy, retaining links and forms.
            for mark in list(page.annots()):
                if mark.type[1] in {"Highlight","Text","FreeText","Underline","StrikeOut","Squiggly","Caret","Ink","Popup"}:
                    page.delete_annot(mark)
                elif mark.type[1] == "Redact" and changes:
                    raise ResumeError("Resolve pending redactions in the original PDF before editing.")
            if not changes:
                continue
            writes, strips = [], []
            for key,line,value in changes:
                try:
                    boxes, replacements = _plan_line(page,line,value,spans_on_page,fonts)
                except ResumeError:
                    if skipped is None:
                        raise
                    skipped.add(key)
                    continue
                strips.extend(boxes)
                writes.extend(replacements)
            if not strips:
                continue
            for strip in strips:
                page.add_redact_annot(strip,fill=False,cross_out=False)
            page.apply_redactions(images=0,graphics=0,text=0)
            for origin,new,alias,buf,size,scale,color in writes:
                if buf:
                    page.insert_font(fontname=alias,fontbuffer=buf)
                page.insert_text(origin,new,fontname=alias,fontsize=size,color=color,
                                 morph=(origin,pdf.Matrix(scale,1)))
            # Never return an apparently successful file with missing glyphs.
            visible = "".join(page.get_text().split())
            for _,new,*_ in writes:
                if "".join(new.split()) not in visible:
                    raise ResumeError(f"Could not verify the replacement on page {page.number+1}. Use the Word original.")
        if set(edits) != used:
            raise ResumeError("The selected line was not found. Reopen the document.")
        return doc.tobytes(garbage=4,deflate=True)


def export_review(data,kind,edits,resize,indent=None):
    if not isinstance(edits,dict) or len(edits)>1000:
        raise ResumeError("Invalid selection.")
    if kind=="pdf":
        return correct_pdf(data,edits)
    doc = Document(BytesIO(data))
    paragraphs = []
    for item in doc.iter_inner_content():
        if isinstance(item,Paragraph):
            paragraphs.append(item)
        elif isinstance(item,Table):
            paragraphs.extend(p for row in item.rows for cell in row.cells for p in cell.paragraphs)
    if not isinstance(resize,list) or len(resize)>1000:
        raise ResumeError("Invalid font selection.")
    if indent is not None:
        if not isinstance(indent,list) or len(indent)>1000:
            raise ResumeError("Invalid indentation selection.")
        rows = word_view(data)["rows"] if indent else []
        for index in indent:
            if type(index) is not int or not 0 <= index < len(rows) or "indent_target" not in rows[index]:
                raise ResumeError("This paragraph has no safe indentation suggestion.")
            paragraphs[index].paragraph_format.left_indent = Pt(rows[index]["indent_target"])
    for index in resize:
        if type(index) is not int or not 0 <= index < len(paragraphs):
            raise ResumeError("Unknown paragraph.")
        p = paragraphs[index]
        for node in p._p.xpath(".//w:r"):
            run = Run(node,p)
            size = run.font.size or inherited(run.style,"font","size") or inherited(p.style,"font","size")
            if size and size.pt < 10 and run.text:
                run.font.size = Pt(10)
    for key,value in edits.items():
        if not key.isdigit() or int(key)>=len(paragraphs):
            raise ResumeError("Unknown paragraph.")
        p = paragraphs[int(key)]
        if len(value)>5000 or p._p.xpath(".//w:fldChar | .//w:drawing | .//w:instrText | .//w:hyperlink"):
            raise ResumeError("This paragraph contains complex Word fields or links. Edit it in Word.")
        # Keep tabs, breaks, run properties and paragraph formatting intact.
        import re
        segments = [[]]
        separators = []
        for node in p._p.xpath(".//w:r/w:t | .//w:r/w:tab | .//w:r/w:br | .//w:r/w:cr"):
            if node.tag == qn("w:t"):
                segments[-1].append(node)
            else:
                separators.append("\t" if node.tag == qn("w:tab") else "\n")
                segments.append([])
        parts = re.split(r"([\t\n])", value)
        if parts[1::2] != separators:
            raise ResumeError("Keep the original Word tabs and line breaks.")
        for nodes, replacement in zip(segments, parts[::2]):
            original = "".join(n.text or "" for n in nodes)
            if original == replacement:
                continue
            if not nodes or len(original)>5000:
                raise ResumeError("Cannot safely insert into an empty Word segment.")
            for node, new in zip(nodes, _split_edits([{"text":n.text or ""} for n in nodes], replacement)):
                node.text = new
                node.set("{http://www.w3.org/XML/1998/namespace}space","preserve")
    result = BytesIO()
    with ZipFile(BytesIO(data)) as src, ZipFile(result,"w") as dst:
        for item in src.infolist():
            dst.writestr(item,doc.part.blob if item.filename=="word/document.xml" else src.read(item))
    return result.getvalue()


def prepare_download(data, suggestions):
    """Match exact report lines to PDF runs, preserving ambiguous or repeated lines."""
    pending = {e["before"].strip(): e for e in suggestions
               if e["after"].strip() and e["after"] != e["before"]}
    if not pending:
        return None
    lines = []
    with pdf.open(stream=data,filetype="pdf") as doc:
        for page in doc:
            for block in page.get_text("dict",flags=0)["blocks"]:
                for line in block.get("lines",[]):
                    text = "".join(s["text"] for s in line["spans"]).strip()
                    if text:
                        lines.append(text)
    counts = Counter(lines)
    found = {str(i):pending[line] for i,line in enumerate(lines)
             if line in pending and counts[line] == 1}
    if not found:
        return None
    skipped = set()
    result = correct_pdf(data,{k:e["after"] for k,e in found.items()},skipped=skipped)
    if len(skipped) == len(found):
        return None
    for k,e in found.items():
        if k not in skipped:
            e["automatic"] = True
    return result

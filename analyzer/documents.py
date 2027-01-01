"""Render the same ordered blocks to PDF and Word."""
from io import BytesIO
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

from .report_generator import FONT

STYLES = {
    "ATS Classic": ("171735", "Arial", "Helvetica", False, "classic"),
    "Modern Professional": ("7046EB", "Arial", "Helvetica", False, "classic"),
    "Minimal Developer": ("096A65", "Courier New", "Courier", False, "classic"),
    "Corporate": ("153F71", "Times New Roman", "Times-Roman", True, "classic"),
    "Graduate Fresher": ("9A411E", "Georgia", "Times-Roman", False, "classic"),
    "Executive Slate": ("334155", "Arial", "Helvetica", True, "classic"),
    "Research Academic": ("6D285B", "Georgia", "Times-Roman", True, "classic"),
    "Creative Clean": ("0F766E", "Arial", "Helvetica", False, "classic"),
    "Timeline Sidebar": ("8B1E24", "Arial", "Helvetica", False, "timeline"),
    "Navy Sidebar": ("1976D2", "Georgia", "Times-Roman", False, "navy"),
    "Peach Editorial": ("8A3D32", "Georgia", "Times-Roman", True, "peach"),
    "Monochrome Ledger": ("343A40", "Arial", "Helvetica", False, "ledger"),
    "Blue Bands": ("244B62", "Arial", "Helvetica", True, "blue"),
}


SIDEBAR_SECTIONS = {"education", "skills", "technical skills", "certifications",
                    "training / courses", "languages", "interests", "links"}


def _split_blocks(blocks):
    title, contact, sections, current = "", [], [], None
    for level, value in blocks:
        if level == 1 and not title:
            title = value
        elif level == 2:
            current = [value, []]
            sections.append(current)
        elif current is None:
            contact.append(value)
        else:
            current[1].append(value)
    return title, contact, sections


def _paragraph(value, style):
    font = style.fontName if value.isascii() else FONT
    if font != style.fontName:
        style = ParagraphStyle("unicode", parent=style, fontName=font)
    return Paragraph(escape(value).replace("\n", "<br/>"), style)


def _shade_paragraph(paragraph, fill):
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def _docx_columns(doc, blocks, style, layout):
    color, family, _, center, _ = STYLES[style]
    title, contacts, sections = _split_blocks(blocks)
    p = doc.add_paragraph()
    p.alignment = 1 if center else 0
    run = p.add_run(title or "My Resume")
    run.bold = True
    run.font.name, run.font.size = family, Pt(19)
    run.font.color.rgb = RGBColor.from_string(color)
    if contacts:
        p = doc.add_paragraph("  |  ".join(contacts))
        p.alignment = 1 if center else 0
        p.paragraph_format.space_after = Pt(8)
        for run in p.runs:
            run.font.size = Pt(8)
    side, main = [], []
    for section in sections:
        (side if section[0].strip().lower() in SIDEBAR_SECTIONS else main).append(section)
    left, right = (side, main) if layout == "timeline" else (main, side)
    ratios = (.34, .66) if layout == "timeline" else (.66, .34)
    table = doc.add_table(rows=0, cols=2)
    table.autofit = False
    widths = [Mm(174 * ratios[0]), Mm(174 * ratios[1])]
    for i in range(max(len(left), len(right))):
        cells = table.add_row().cells
        for col, group in enumerate((left, right)):
            cells[col].width = widths[col]
            if layout == "navy" and col == 1:
                tcpr = cells[col]._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd")
                shd.set(qn("w:fill"), "203E5A")
                tcpr.append(shd)
            elif layout == "timeline" and col == 0:
                tcpr = cells[col]._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd")
                shd.set(qn("w:fill"), "FFF8F7")
                tcpr.append(shd)
            if i < len(group):
                name, lines = group[i]
                heading = cells[col].paragraphs[0]
                heading.paragraph_format.space_before = Pt(4)
                heading.paragraph_format.space_after = Pt(3)
                if layout == "peach":
                    _shade_paragraph(heading, "F4C2B4")
                elif layout == "blue":
                    _shade_paragraph(heading, "D9E4E9")
                h = heading.add_run(name.upper() if layout in ("peach", "blue", "ledger") else name)
                h.bold = True
                h.font.name, h.font.size = family, Pt(9)
                h.font.color.rgb = RGBColor.from_string("FFFFFF" if layout == "navy" and col == 1 else color)
                for line in lines:
                    body = cells[col].add_paragraph(line)
                    body.paragraph_format.space_after = Pt(2)
                    for run in body.runs:
                        run.font.name, run.font.size = family, Pt(8)
                        if layout == "navy" and col == 1:
                            run.font.color.rgb = RGBColor.from_string("FFFFFF")


def render(blocks, style, kind, *, match_pdf=True):
    color, family, face, center, layout = STYLES[style]
    if (kind == 'pdf' or match_pdf) and layout != 'classic':
        from .designed_pdf import designed_pdf
        return designed_pdf(layout, *_split_blocks(blocks), word=kind=='docx')
    buffer = BytesIO()
    if kind == "docx":
        doc = Document()
        section = doc.sections[0]
        section.page_width, section.page_height = Mm(210), Mm(297)
        section.top_margin = section.bottom_margin = Mm(17)
        section.left_margin = section.right_margin = Mm(18)
    else:
        doc = SimpleDocTemplate(buffer, pagesize=A4,leftMargin=45,rightMargin=45,
                                topMargin=42,bottomMargin=42)
        story = []
    if layout in ("timeline", "navy"):
        _docx_columns(doc, blocks, style, layout)
        doc.save(buffer)
        return buffer.getvalue()
    for level, value in blocks:
        size = (10.5,19,13)[level]
        ink = color if level else "171735"
        align = int(center and level==1)
        if kind=="docx":
            p = doc.add_paragraph()
            p.alignment = align
            p.paragraph_format.keep_with_next = bool(level)
            p.paragraph_format.space_after = Pt(5)
            run = p.add_run(value)
            run.bold = bool(level)
            run.font.name, run.font.size = family, Pt(size)
            run.font.color.rgb = RGBColor.from_string(ink)
            if level == 2 and layout == "peach":
                _shade_paragraph(p, "F4C2B4")
            elif level == 2 and layout == "blue":
                _shade_paragraph(p, "D9E4E9")
            elif level == 2 and layout == "ledger":
                p.paragraph_format.space_before = Pt(8)
        elif not value:
            story.append(Spacer(1,10))
        else:
            font = face if value.isascii() else FONT
            if level and font in ("Helvetica","Courier","Times-Roman"):
                font = font.split("-")[0]+"-Bold"
            background = "#F4C2B4" if level == 2 and layout == "peach" else "#D9E4E9" if level == 2 and layout == "blue" else None
            fmt = ParagraphStyle("block",fontName=font,fontSize=size,leading=size*1.35,
                                 spaceBefore=7 if level else 0,spaceAfter=4,
                                 keepWithNext=bool(level),alignment=align,textColor=HexColor("#"+ink),
                                 backColor=HexColor(background) if background else None,
                                 borderWidth=.5 if level == 2 and layout == "ledger" else 0,
                                 borderColor=HexColor("#9CA3AF"),borderPadding=3 if background else 0)
            story.append(_paragraph(value,fmt))
    if kind=="docx":
        doc.save(buffer)
    else:
        doc.build(story)
    return buffer.getvalue()


def blocks_from_form(form):
    entries = []
    for key,value in zip(form.getlist("section"),form.getlist("content")):
        if not value.strip():
            continue
        lines = value.strip().splitlines()
        if key == "Personal information":
            entries.append((1,lines.pop(0)))
        elif key:
            entries.append((2,key.strip()[:80]))
        entries.extend((0,line.strip()) for line in lines)
    return entries

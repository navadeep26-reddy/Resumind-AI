"""Render the same ordered blocks to PDF and Word."""
from io import BytesIO
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Mm, Pt, RGBColor
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

from .report_generator import FONT

STYLES = {
    "ATS Classic": ("171735", "Arial", "Helvetica", False),
    "Modern Professional": ("7046EB", "Arial", "Helvetica", False),
    "Minimal Developer": ("096A65", "Courier New", "Courier", False),
    "Corporate": ("153F71", "Times New Roman", "Times-Roman", True),
    "Graduate Fresher": ("9A411E", "Georgia", "Times-Roman", False),
    "Executive Slate": ("334155", "Arial", "Helvetica", True),
    "Research Academic": ("6D285B", "Georgia", "Times-Roman", True),
    "Creative Clean": ("0F766E", "Arial", "Helvetica", False),
}


def render(blocks, style, kind):
    color, family, face, center = STYLES[style]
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
        elif not value:
            story.append(Spacer(1,10))
        else:
            font = face if value.isascii() else FONT
            if level and font in ("Helvetica","Courier","Times-Roman"):
                font = font.split("-")[0]+"-Bold"
            fmt = ParagraphStyle("block",fontName=font,fontSize=size,leading=size*1.35,
                                 spaceBefore=7 if level else 0,spaceAfter=4,
                                 keepWithNext=bool(level),alignment=align,textColor=HexColor("#"+ink))
            story.append(Paragraph(escape(value),fmt))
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

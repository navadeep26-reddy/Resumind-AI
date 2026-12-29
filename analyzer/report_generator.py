from functools import lru_cache
from io import BytesIO
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

FONT = "Helvetica"
arial = Path("C:/Windows/Fonts/arial.ttf")
if arial.exists():
    pdfmetrics.registerFont(TTFont("ResumeSans", str(arial)))
    FONT = "ResumeSans"


@lru_cache(maxsize=2048)
def _width(font, size, char):
    # Cache font metrics only, never resume text or reports.
    return pdfmetrics.stringWidth(char, font, size)


def _rows(value, font, size, width):
    start = 0
    while start < len(value):
        used = 0
        split = start
        for i in range(start, len(value)):
            used += _width(font, size, value[i])
            if used > width:
                stop = split if split > start else i
                yield value[start:stop]
                start = stop + int(value[stop] == " ")
                break
            if value[i] == " ":
                split = i
        else:
            yield value[start:]
            return


def _draw(lines, date=""):
    out = BytesIO()
    canvas = Canvas(out, pagesize=A4)
    canvas.setTitle("Resumind AI | Review")
    y = 0
    started = False
    for value, title in lines:
        font, size, step = ("Helvetica-Bold", 15, 21) if title else (FONT, 10, 15)
        if title and any(ord(c)>255 for c in value):
            font = FONT
        if title:
            y -= 10
        for row in _rows(value, font, size, 495):
            if y < (82 if title else 50):
                if started:
                    canvas.showPage()
                started = True
                canvas.setFillColorRGB(.44, .27, .92)
                canvas.setFont("Helvetica-Bold", 13)
                canvas.drawString(50, 805, "Resumind AI")
                canvas.setFont("Helvetica", 9)
                canvas.drawRightString(545, 805, f"{date}    /    {canvas.getPageNumber()}")
                y = 766
            canvas.setFillColorRGB(*((.44,.27,.92) if title else (.09,.09,.21)))
            canvas.setFont(font,size)
            canvas.drawString(50, y, row)
            y -= step
        y -= 5
    canvas.save()
    return out.getvalue()


def report(filename, date, a, ats, rec):
    lines = []
    def line(value, heading=False):
        lines.append((value, heading))

    line("Resume analysis", True)
    line(filename)
    line(f"Resume {a['score']}/100  |  {a['label']}  |  Estimated ATS compatibility {ats['score']}/100")
    line(f"{a['words']} words   /   {a['count']} skills   /   {len(rec['tips'])} recommendations")
    line("Category breakdown", True)
    for c in a["categories"]:
        line(f"{c['name']}   {c['score']}/{c['maximum']}   " + "   ".join(c["reasons"]))
    line("Detected skills", True)
    for group, items in a["groups"].items():
        line(group + ": " + ", ".join(items))
    if not a["groups"]:
        line("No skills detected.")
    for key in ("strengths", "weaknesses"):
        line(key.title(), True)
        for item in rec[key] or ["None identified."]:
            line(item)
    line("Recommendations", True)
    for priority, name, tip in rec["tips"]:
        line(f"{priority} / {name} - {tip}")
    if not rec["tips"]:
        line("No outstanding checks.")
    for item in rec["examples"]:
        line("Example bullet: " + item)
    line("ATS checklist", True)
    line("Heuristic estimate only. Unverified checks are excluded.")
    for check in ats["checks"]:
        line(f"{check['status']} / {check['name']} - {check['detail']}")
    return _draw(lines, date)


def simple_pdf(heading, lines):
    return _draw([(heading,True)] + [(line,False) for line in lines if line.strip()])

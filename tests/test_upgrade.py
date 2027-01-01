"""Regression coverage for the Resumind 5.0 workflows."""
import re
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
from html import unescape

from app import app
from analyzer.resume_parser import pymupdf
from analyzer.word_preview import find_libreoffice
from analyzer.visual_review import pdf_view
from analyzer.documents import STYLES
from docx import Document
from docx.shared import Pt


def pdf_sample():
    with pymupdf.open() as doc:
        page = doc.new_page(width=560, height=750)
        page.draw_rect(pymupdf.Rect(30, 25, 530, 135), color=(0, 0, 0.5))
        page.insert_text((48, 56), "Sample Resume", fontsize=16, color=(0, 0, .5))
        page.insert_text((48, 92), "Python programing", fontsize=11)
        doc.new_page().insert_text((45, 75), "Unchanged content")
        return doc.tobytes()


def word_sample():
    doc = Document()
    doc.sections[0].left_margin = Pt(45)
    doc.add_heading("Sample Resume", 0)
    p = doc.add_paragraph()
    p.add_run("Python ").bold = True
    p.add_run("programing").font.size = Pt(11)
    doc.add_table(1, 2).rows[0].cells[0].text = "Projects"
    out = BytesIO()
    doc.save(out)
    return out.getvalue()


class Upgrade(unittest.TestCase):
    def setUp(self):
        self.c, self.other = app.test_client(), app.test_client()

    def analyze(self, data, name):
        response = self.c.post("/analyze", data={"resume": (BytesIO(data),name)})
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        href = unescape(re.search(r'id="open-review" href="([^"]+)"',html)[1])
        self.assertEqual(urlsplit(href).path, "/tools/builder")
        args = parse_qs(urlsplit(href).query)
        self.assertEqual(args["tab"], ["correction"])
        token = args["review"][0]
        self.assertEqual(self.c.get(href).status_code,200)
        return token

    def current(self, token, client=None):
        return (client or self.c).get("/workspace/correction/current",query_string={"review":token})

    def test_pdf_handoff_and_clean_export(self):
        data = pdf_sample()
        token = self.analyze(data,"original.pdf")
        response = self.current(token)
        self.assertTrue(response.cache_control.no_store)
        result = response.json
        self.assertEqual(result["view"]["pages"],pdf_view(data)["pages"])
        row = next((i,r) for i,r in enumerate(result["view"]["rows"]) if r["text"]=="Python programing")
        self.assertTrue(row[1]["editable"])
        self.assertEqual(row[1]["suggested"],"Python programming")
        form=dict(review=token,edits='{"%d":"Python programming"}'%row[0],resize="[]",format="pdf")
        corrected=self.c.post("/workspace/correction",data=form)
        self.assertEqual(corrected.status_code,200)
        with pymupdf.open(stream=corrected.data,filetype="pdf") as doc:
            self.assertEqual(len(doc),2)
            self.assertEqual(doc[0].rect.width,560)
            self.assertIn("Python programming",doc[0].get_text())
            self.assertIn("Unchanged content",doc[1].get_text())
            self.assertIsNone(doc[0].first_annot)
            self.assertTrue(doc[0].get_drawings())
        self.assertEqual(self.c.post("/workspace/correction",data=dict(form,preview="1")).json["pages"],pdf_view(corrected.data)["pages"])
        self.assertEqual(self.current(token,self.other).status_code,404)
        self.assertEqual(self.other.post("/workspace/correction",data=form).status_code,404)
        second=self.analyze(data,"second.pdf")
        self.assertNotEqual(second,token)
        self.assertEqual(self.current(token).status_code,404)

    def test_original_expires(self):
        token=self.analyze(pdf_sample(),"original.pdf")
        with patch("review_state.ORIGINAL_TTL",0):
            self.assertEqual(self.current(token).status_code,404)

    def test_no_word_reconstruction_without_converter(self):
        with patch("analyzer.word_preview.find_libreoffice",return_value=None):
            token=self.analyze(word_sample(),"original.docx")
            result=self.current(token).json
        self.assertFalse(result["view"]["pages"])
        self.assertIn("LibreOffice",result["preview_error"])
        self.assertEqual(result["view"]["kind"],"docx")

    @unittest.skipUnless(find_libreoffice(), "LibreOffice unavailable")
    def test_word_handoff_and_exports(self):
        from analyzer.word_preview import convert_word
        data=word_sample()
        token=self.analyze(data,"original.docx")
        result=self.current(token).json
        self.assertEqual(result["view"]["pages"],pdf_view(convert_word(data))["pages"])
        i, row=next((i,r) for i,r in enumerate(result["view"]["rows"]) if r["text"]=="Python programing")
        self.assertEqual(row["suggested"],"Python programming")
        form=dict(review=token,edits='{"%d":"Python programming"}'%i,resize="[]")
        corrected=self.c.post("/workspace/correction",data=form)
        self.assertEqual(corrected.status_code,200)
        output=Document(BytesIO(corrected.data))
        self.assertEqual(output.paragraphs[1].text,"Python programming")
        self.assertTrue(output.paragraphs[1].runs[0].bold)
        self.assertEqual(output.sections[0].left_margin.pt,45)
        self.assertEqual(output.tables[0].cell(0,0).text,"Projects")
        pdf=self.c.post("/workspace/correction",data=dict(form,format="pdf"))
        self.assertEqual(pdf.status_code,200)
        with pymupdf.open(stream=pdf.data,filetype="pdf") as doc:
            self.assertIn("Python programming",doc[0].get_text())

    def test_match_modes_and_builder_print_preview(self):
        r=self.c.post("/tools/matcher",data=dict(source="paste",mode="roles",text="Python Flask SQL Git Pytest"))
        self.assertIn(b"Python Developer",r.data)
        self.assertIn(b"Practice project",r.data)
        r=self.c.post("/tools/matcher",data=dict(source="paste",mode="description",text="Python Flask SQL",jd="Required Python SQL. Preferred Docker.",role="Junior developer"))
        self.assertIn(b"Keyword alignment",r.data)
        self.assertIn(b"Matched required",r.data)
        r=self.c.post("/tools/matcher",data=dict(source="paste",mode="description",text="Python"))
        self.assertIn(b"Paste the job description",r.data)
        self.assertGreaterEqual(len(STYLES),8)
        for style in STYLES:
            form=dict(style=style,section=["Personal information","Skills"],content=["Example Candidate","Python Flask"],format="pdf")
            preview=self.c.post("/workspace/builder-preview",data=form)
            export=self.c.post("/export",data=form)
            self.assertEqual(preview.status_code,200)
            self.assertEqual(preview.json["pages"],pdf_view(export.data)["pages"])

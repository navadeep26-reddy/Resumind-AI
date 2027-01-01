"""Regression cases for regenerated errors, stale uploads and repeated exports."""
from base64 import b64decode
from collections import Counter
from io import BytesIO
import unittest
from unittest.mock import patch

from docx import Document
from app import app
from analyzer.editor import recommendations
from analyzer.resume_parser import extract
from analyzer.verification import verify, issues, render_pair, check_file
from analyzer.visual_review import pdf_view
from tests.test_upgrade import pdf_sample, word_sample
from tests.test_scans import samples


class Verification(unittest.TestCase):
    def test_applied_scan_spacing_survives_missing_ocr_text(self):
        targets = Counter({"Medchal May":1})
        with patch("analyzer.verification.extract", return_value=("Other text", {"ocr":0})):
            report = check_file(b"", "pdf", Counter(), targets,
                                {"Medchal May"}, Counter({"Medchal May":1}))
        self.assertEqual(report["missing"], [])

    def test_rules_converge_and_advice_is_optional(self):
        bad = "I  has teh teh experiance ."
        fixed = recommendations(bad)[0]["after"]
        self.assertEqual(fixed, "I have the experience.")
        self.assertFalse(issues(fixed))
        self.assertFalse(issues("Developed a service for clients"))
        self.assertEqual(issues(bad+"\n"+bad).total(), 2*issues(bad).total())
        self.assertFalse(issues("Python 2024 2024"))

    def test_fresh_upload_and_repeated_cycles(self):
        client = app.test_client()
        data = pdf_sample()
        for cycle in range(3):
            client.post("/analyze", data={"resume":(BytesIO(data),"same.pdf")})
            current = client.get("/workspace/correction/current").json
            if cycle:
                self.assertEqual(client.get("/workspace/correction/current",
                                            query_string={"review":token}).status_code, 404)
                self.assertFalse(issues(current["text"]))
            token = current["review_token"]
            response = client.post("/workspace/correction", data={
                "verify":"1", "review":token, "edits":'{"1":"Python programming"}' if not cycle else '{}'})
            self.assertTrue(response.cache_control.no_store)
            result = response.json
            data = b64decode(result["files"]["pdf"])
            self.assertEqual(result["pages"],pdf_view(data)["pages"])
            for kind, encoded in result["files"].items():
                actual = extract(b64decode(encoded),kind)[0]
                self.assertIn("Python programming",actual)
                self.assertFalse(issues(actual))
                report = result["reports"][kind]
                self.assertEqual(report["remaining"],0)
                self.assertEqual(report["resolved"],int(not cycle))
                self.assertFalse(report["missing"])

    def test_retry_and_stop_on_no_progress(self):
        data = word_sample()
        text = extract(data,"docx")[0]
        args = data,"docx",text,{"1":"Python programming"},[],[],False
        with patch("analyzer.verification.render_pair",return_value={"docx":data}) as write:
            result = verify(*args)
            self.assertEqual(write.call_count,2)
            self.assertEqual(result["reports"]["docx"]["remaining"],1)
            self.assertTrue(result["reports"]["docx"]["missing"])
        with patch("analyzer.verification.render_pair",side_effect=[
                {"docx":data},render_pair(data,"docx",args[3],[],[],False)]):
            result = verify(*args)
        self.assertEqual(result["attempts"],2)
        doc = Document(BytesIO(b64decode(result["files"]["docx"])))
        self.assertEqual(doc.paragraphs[1].text,"Python programming")
        self.assertTrue(doc.paragraphs[1].runs[0].bold)
        self.assertEqual(doc.sections[0].left_margin.pt,45)

    def test_direct_replacement_invalidates_old_token(self):
        client = app.test_client()
        def upload(data):
            response = client.post("/workspace/correction", data={"resume":(BytesIO(data),"cv.pdf")})
            self.assertEqual(response.status_code, 200)
            return response.json["review_token"]
        token = upload(pdf_sample())
        result = client.post("/workspace/correction", data={
            "review":token, "edits":'{"1":"Python programming"}', "format":"pdf"})
        self.assertEqual(result.headers["X-Remaining-Errors"],"0")
        new = upload(result.data)
        self.assertNotEqual(token,new)
        self.assertEqual(client.get("/workspace/correction/current",query_string={"review":token}).status_code,404)
        self.assertFalse(issues(client.get("/workspace/correction/current").json["text"]))

    def test_unsafe_change_is_disclosed(self):
        data = pdf_sample()
        result = verify(data,"pdf",extract(data,"pdf")[0],{"1":"W"*500},[],[])
        self.assertTrue(result["warning"])
        self.assertEqual(result["reports"]["pdf"]["remaining"],1)
        self.assertIsNone(result["reports"]["pdf"]["resolved"])

    def test_retry_cannot_edit_an_unselected_duplicate(self):
        doc = Document()
        for _ in range(2):
            doc.add_paragraph("Python programing")
        stream = BytesIO()
        doc.save(stream)
        data = stream.getvalue()
        result = verify(data,"docx",extract(data,"docx")[0],{"0":"Python programming"},[],[],False)
        report = result["reports"]["docx"]
        self.assertEqual((report["original"],report["resolved"],report["remaining"]),(2,1,1))
        self.assertEqual(result["attempts"],1)
        word = Document(BytesIO(b64decode(result["files"]["docx"])))
        self.assertEqual(word.paragraphs[1].text,"Python programing")

    def test_scan_round_trip(self):
        data = samples()[0]
        from analyzer.scans import scan_words
        word = next(row for row in scan_words(data) if row["text"]=="programing")
        result = verify(data,"pdf",extract(data,"pdf")[0],{word["key"]:"programming"},[],[])
        for kind,encoded in result["files"].items():
            text, _ = extract(b64decode(encoded),kind)
            self.assertIn("Python programming",text)
            self.assertFalse(issues(text))
            self.assertEqual(result["reports"][kind]["resolved"],1)

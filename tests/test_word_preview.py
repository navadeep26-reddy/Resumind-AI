import base64
import unittest
from io import BytesIO
from unittest.mock import patch

from docx import Document
from app import app
from analyzer.resume_parser import pymupdf
from analyzer.word_preview import convert_word, find_libreoffice


def sample_word():
    document = Document()
    document.add_heading("Sample Resume", level=0)
    document.add_paragraph("Python Developer")
    output = BytesIO()
    document.save(output)
    return output.getvalue()


class OriginalPreview(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def upload(self, data, name):
        return self.client.post("/workspace/preview", data={"resume": (BytesIO(data), name)})

    def test_pdf_page_preview(self):
        with pymupdf.open() as pdf:
            pdf.new_page().insert_text((72, 72), "Sample Resume")
            data = pdf.tobytes()
        response = self.upload(data, "sample.pdf")
        self.assertEqual(response.status_code, 200)
        pages = response.get_json()["pages"]
        self.assertEqual(len(pages), 1)
        self.assertTrue(base64.b64decode(pages[0]).startswith(b"\x89PNG"))
        self.assertTrue(response.cache_control.no_store)

    def test_missing_libreoffice(self):
        with patch("analyzer.word_preview.find_libreoffice", return_value=None):
            response = self.upload(sample_word(), "sample.docx")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Install LibreOffice", response.get_json()["error"])

    def test_invalid_word(self):
        response = self.upload(b"broken", "sample.docx")
        self.assertEqual(response.status_code, 400)
        self.assertIn("valid DOCX", response.get_json()["error"])

    @unittest.skipUnless(find_libreoffice(), "LibreOffice not installed")
    def test_word_conversion_and_preview(self):
        data = sample_word()
        with pymupdf.open(stream=convert_word(data), filetype="pdf") as pdf:
            self.assertEqual(len(pdf), 1)
            self.assertIn("Python Developer", pdf[0].get_text())
        response = self.upload(data, "sample.docx")
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(len(response.get_json()["pages"]), 1)
        response = self.client.post("/analyze", data={"resume": (BytesIO(data), "sample.docx")})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"data:image/png;base64,", response.data)


if __name__ == "__main__":
    unittest.main()

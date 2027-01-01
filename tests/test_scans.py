from io import BytesIO
import unittest

from docx import Document
from docx.shared import Inches
from PIL import Image

from analyzer.scans import scan_words, page_docx, pdf, ResumeError
from analyzer.raster import gap_plan


def samples():
    with pdf.open() as source, pdf.open() as scanned:
        page = source.new_page(width=540, height=720)
        for i, text in enumerate(["Sample Resume", "Python programing", "Skills and Projects",
                                  "Database development", "Software Engineer"]):
            page.insert_text((45, 65+i*45), text, fontsize=20)
        image = page.get_pixmap(matrix=pdf.Matrix(3,3)).tobytes("png")
        target = scanned.new_page(width=540, height=720)
        target.insert_image(target.rect, stream=image)
        word = Document()
        word.add_picture(BytesIO(image), width=Inches(5))
        output = BytesIO()
        word.save(output)
        return scanned.tobytes(deflate=True), output.getvalue()


class Scans(unittest.TestCase):
    def test_overlapping_join_boundary_uses_safe_replacement(self):
        chars = [(i*10,0,i*10+9,12) for i in range(10)]
        chars[7] = (chars[6][2]-4,0,chars[6][2]+8,12)
        word = {"text":"MedchalMay", "chars":chars, "bounds":(0,0,100,14)}
        self.assertIsNone(gap_plan(Image.new("RGB",(140,40),"white"),word,[word],7))

    def test_local_change(self):
        data, _ = samples()
        words = scan_words(data)
        row = next(w for w in words if w["text"] == "programing")
        self.assertIn(row["confidence"], range(101))
        self.assertEqual(len(row["box"]), 4)
        result = scan_words(data, {row["key"]:"programming"})
        with pdf.open(stream=result, filetype="pdf") as doc:
            self.assertIn("programming", doc[0].get_text())
            self.assertEqual(doc[0].rect.width, 540)
            self.assertIsNone(doc[0].first_annot)
        self.assertEqual(len(Document(BytesIO(page_docx(result))).inline_shapes), 1)
        with self.assertRaises(ResumeError):
            scan_words(data, {"scan500":"invalid"})

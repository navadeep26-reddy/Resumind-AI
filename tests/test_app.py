import base64
import re
import unittest
from io import BytesIO

from docx import Document
from PIL import Image, ImageDraw, ImageFont

from app import app, LIMIT
from analyzer.resume_parser import extract, pymupdf
from analyzer.scoring import analyze_text
from analyzer.skill_extractor import skills
from analyzer.ats_checker import check_ats
from analyzer.recommendations import recommend


def image():
    bitmap = Image.new("RGB", (1300, 250), "white")
    ImageDraw.Draw(bitmap).text((50, 50), "Python Developer", fill="black",
                                font=ImageFont.truetype("arial.ttf", 90))
    f = BytesIO()
    bitmap.save(f, "PNG")
    return f.getvalue()


def sample(mode="native"):
    with pymupdf.open() as pdf:
        page = pdf.new_page()
        if mode in ("native", "mixed", "vector", "locked"):
            page.insert_text((40, 110), "Python Developer", fontsize=32)
        if mode == "vector":
            svg = page.get_svg_image(text_as_path=True)
            with pymupdf.open(stream=svg.encode(), filetype="svg") as outlines:
                return outlines.convert_to_pdf()
        if mode == "mixed":
            page = pdf.new_page()
        if mode in ("scan", "mixed"):
            page.insert_image(page.rect, stream=image())
        if mode == "locked":
            return pdf.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw="test")
        return pdf.tobytes()


def word(mode):
    d = Document()
    if mode == "table":
        d.add_table(1,1).cell(0,0).text = "Python Developer"
    elif mode == "image":
        d.add_picture(BytesIO(image()))
    else:
        d.add_paragraph(mode)
    out = BytesIO()
    d.save(out)
    return out.getvalue()


class Review(unittest.TestCase):
    def test_static_cache(self):
        page = self.client.get("/")
        self.assertIn("no-store", page.headers["Cache-Control"])
        path = re.search(rb'/static/css/workspace.css\?v=\d+', page.data)[0].decode()
        with self.client.get(path) as asset:
            self.assertEqual(asset.cache_control.max_age, 86400)

    def test_skill_aliases(self):
        hits = skills("Node JS C++ Go RESTful APIs C# React Native GitHub Actions")
        self.assertEqual(hits["Programming languages"],["C++","C#","Go"])
        self.assertIn("REST APIs",hits["Web development"])
        self.assertIn("React Native",hits["Mobile development"])
        self.assertIn("GitHub Actions",hits["DevOps"])
        self.assertFalse(skills("https://github.com/python/go java@example.org"))

    def setUp(self):
        self.client = app.test_client()

    def upload(self, data, name="test.pdf"):
        response = self.client.post("/analyze", data={"resume": (BytesIO(data), name)})
        response.request.environ["wsgi.input"].close()
        return response

    def test_home(self):
        for url in ("/", "/static/css/style.css", "/static/js/script.js"):
            with self.client.get(url) as r:
                self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get("/analyze").status_code, 405)
        self.assertEqual(self.client.post("/analyze").status_code, 400)

    def test_pdf(self):
        for mode in ["native", "mixed", "scan", "vector"]:
            with self.subTest(mode=mode):
                data = sample(mode)
                if mode in ("scan","vector"):
                    with pymupdf.open(stream=data, filetype="pdf") as doc:
                        self.assertFalse(doc[0].get_text().strip())
                text, meta = extract(data,"pdf")
                self.assertEqual(text.count("Python Developer"), 2 if mode=="mixed" else 1)
                self.assertEqual(meta["ocr"], int(mode!="native"))
                self.assertEqual(self.upload(data).status_code, 200)

    def test_word(self):
        for mode in ["image","table","Python Developer"]:
            with self.subTest(mode=mode):
                r = self.upload(word(mode),"sample.DOCX")
                self.assertIn(b"Python Developer", r.data)
                self.assertEqual(r.status_code, 200)

    def test_errors(self):
        for data, name in [(b"", "empty.pdf"),(sample("locked"),"locked.pdf"),
                           (sample("blank"),"blank.pdf"),(b"bad","bad.docx"),
                           (b"%PDF-bad","bad.pdf"),(b"bad","file.txt")]:
            self.assertEqual(self.upload(data,name).status_code, 400)

    def test_size(self):
        data = sample()
        self.assertEqual(self.upload(data.ljust(LIMIT,b" ")).status_code, 200)
        self.assertEqual(self.upload(bytes(LIMIT+1)).status_code, 413)

    def test_report(self):
        with self.assertLogs("resumind", level="INFO") as logs:
            r = self.upload(word("<script>privateName</script>"),"secret.docx")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"&lt;script&gt;", r.data)
        self.assertIn(b"Score breakdown", r.data)
        self.assertIn("no-store",r.headers["Cache-Control"])
        self.assertNotIn("privateName",str(logs.output))
        self.assertNotIn("secret.docx",str(logs.output))
        data = base64.b64decode(re.search(rb"base64,([^\" ]+)", r.data)[1])
        with pymupdf.open(stream=data, filetype="pdf") as report:
            pages = "".join(p.get_text() for p in report)
            for heading in ["secret.docx","ATS checklist","Strengths","Recommendations","Category breakdown"]:
                self.assertIn(heading,pages)

    def test_outlined_resume(self):
        with pymupdf.open() as pdf:
            page = pdf.new_page()
            lines = ["Python Software Developer"] + [
                "Built a web service using Python Flask and SQL for clients" + " in India now"
                for _ in range(30)
            ]
            lines += ["Implemented unit tests for data processing and improved application performance",
                      "Designed database tables and tested queries with the software team",
                      "Created reports and reviewed service performance metrics with project managers"]
            page.insert_text((36, 50), "\n".join(lines), fontsize=11)
            svg = page.get_svg_image(text_as_path=True)
            with pymupdf.open(stream=svg.encode(), filetype="svg") as outlines:
                data = outlines.convert_to_pdf()
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            self.assertFalse(pdf[0].get_text().strip())
        text, meta = extract(data, "pdf")
        print("Synthetic outlines: original",len(" ".join(lines).split()),"OCR",len(text.split()))
        self.assertEqual(meta["ocr"],1)
        self.assertEqual(len(text.split()),453)
        self.assertEqual(text.count("Built a web service"),30)

    def test_skills(self):
        self.assertEqual(skills("JavaScript C++ CSS"), {"Programming languages":["C++","JavaScript"], "Web development":["CSS"]})
        self.assertIn("Scikit-learn",skills("sklearn")["Machine learning"])

    def test_recommendations(self):
        text = "Projects\nI built a Flask application for 20 users"
        a = analyze_text(text)
        _, meta = extract(sample(),"pdf")
        rec = recommend(a, check_ats(text, a, meta))
        self.assertEqual(rec["examples"], ["Built a Flask application for 20 users."])
        self.assertEqual(rec["tips"][0][0], "High")
        self.assertIn("Education", a["missing"])

    def test_layout_warnings(self):
        text, meta = extract(word("table"),"docx")
        statuses = {c["name"]:c["status"] for c in check_ats(text,analyze_text(text),meta)["checks"]}
        self.assertEqual(statuses["Tables"], "Warning")
        self.assertEqual(statuses["PDF accessibility"], "Unable to verify")
        with pymupdf.open() as pdf:
            page = pdf.new_page()
            for n in range(4):
                page.draw_line((30,50+n*40),(330,50+n*40))
                page.draw_line((30+n*100,50),(30+n*100,170))
            for n in range(3):
                page.insert_text((40,75+n*40),"Python")
            _, meta = extract(pdf.tobytes(),"pdf")
            self.assertTrue(meta["tables"])

    def test_scores(self):
        empty = "Experience\nEducation\nProjects\nSkills\nCertifications"
        good = """person@example.org +91 98765 43210 linkedin.com/in/test github.com/test
Education
B.Tech University 2022
Experience
Developer Intern 2023
Led a team of 4 members using Python
Automated tests in Java and saved 20 hours
Projects
Built a web service using Flask SQL Docker Git
Certifications
AWS Certified Developer 2023
Skills
Python Flask Git"""
        self.assertEqual(analyze_text(empty)["score"], 0)
        a = analyze_text(good)
        self.assertEqual(a["score"],90)
        self.assertTrue(a["internship"] and a["leadership"])
        self.assertEqual(analyze_text(good + " details"*300)["score"],100)
        self.assertEqual(analyze_text(good.replace("person@example.org",""))["score"],87)
        self.assertEqual(analyze_text(good),a)
        _, meta = extract(sample(),"pdf")
        scores = [check_ats(s, analyze_text(s),meta)["score"] for s in (empty,good)]
        self.assertTrue(0 <= scores[0] < scores[1] <= 100)
        self.assertEqual(analyze_text(good+"\nLed a team of 4 members using Python")["duplicates"],1)


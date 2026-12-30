import tempfile
import unittest
from pathlib import Path
from io import BytesIO
from docx import Document

from app import app
from tests.test_app import word
from storage import db,SCHEMA
from analyzer.documents import STYLES
from analyzer.careers import rank
from analyzer.job_matcher import match
from analyzer.editor import review


class Workspace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old = app.config.copy()
        self.addCleanup(app.config.update,old)
        app.config.update(TESTING=True,DATABASE=str(Path(tmp.name)/'test.sqlite'))
        with app.app_context():
            db().executescript(SCHEMA)
        self.a,self.b = app.test_client(),app.test_client()

    def post(self,c,url,**data):
        c.get('/tools/settings')
        with c.session_transaction() as s:
            data['csrf'] = s['csrf']
        return c.post(url,data=data)

    def register(self,c,name='one'):
        r = self.post(c,'/account/register',name=name,email=name+'@example.org',password='local-test-123')
        self.assertEqual(r.status_code,302)
        self.assertEqual(c.get('/account/export').status_code,200)

    def test_accounts(self):
        self.register(self.a)
        self.assertEqual(self.a.post('/account/logout').status_code,403)
        self.post(self.a,'/account/profile',name='Updated')
        self.assertEqual(self.a.get('/account/export').json['profile']['name'],'Updated')
        self.post(self.a,'/account/password',password='local-test-123',new='different-test-456')
        self.assertEqual(self.a.get('/account/export').status_code,403)
        self.post(self.a,'/account/login',email='one@example.org',password='different-test-456')
        self.assertEqual(self.a.get('/account/export').status_code,200)
        self.post(self.a,'/account/logout')
        self.assertEqual(self.a.get('/account/export').status_code,403)

    def test_ownership(self):
        self.register(self.a)
        self.register(self.b,'two')
        for save in ['', 'on']:
            r=self.post(self.a,'/analyze',resume=(BytesIO(word('Private Python')),'private.docx'),save=save)
            self.assertEqual(r.status_code,200)
        data=self.a.get('/account/export').json
        self.assertEqual(len(data['records']),1)
        self.assertNotIn('password',data['profile'])
        self.assertEqual(self.b.get('/account/export').json['records'],[])
        self.assertEqual(self.a.get('/records/1').data[:4],b'%PDF')
        self.assertEqual(self.b.get('/records/1').status_code,404)
        self.assertEqual(self.post(self.b,'/records/1/delete').status_code,404)
        self.assertEqual(self.post(self.b,'/tools/careers',saved='1').status_code,404)
        self.assertIn(b'20. ',self.post(self.a,'/tools/careers',saved='1').data)
        self.post(self.a,'/records/1/delete')
        self.assertEqual(self.a.get('/records/1').status_code,404)

    def test_tracker(self):
        self.register(self.a)
        self.register(self.b,'two')
        fields=dict(company='Example',job_title='Engineer',status='Applied',interview='2099-01-02')
        path='/tools/tracker'
        self.post(self.a,path,action='add',**fields)
        self.assertIn(b'2099-01-02',self.a.get(path).data)
        self.assertNotIn(b'Example',self.b.get(path).data)
        self.assertEqual(self.post(self.b,path,action='delete',id='1').status_code,404)
        fields['status']='Interview'
        self.post(self.a,path,action='edit',id='1',**fields)
        self.assertIn(b'Interview',self.post(self.a,path,action='csv').data)
        self.post(self.a,path,action='delete',id='1')
        self.assertEqual(self.a.get('/account/export').json['applications'],[])
        self.post(self.a,path,action='add',**fields)
        self.post(self.a,'/account/delete',password='local-test-123')
        with app.app_context():
            self.assertEqual(db().execute('SELECT COUNT(*) FROM applications').fetchone()[0],0)


    def test_analytics(self):
        self.register(self.a)
        self.assertIn(b'No saved results',self.a.get('/tools/progress').data)
        for text in ('Python','Python SQL Docker'):
            self.post(self.a,'/analyze',resume=(BytesIO(word(text)),'sample.docx'),save='1')
        self.post(self.a,'/tools/matcher',company='Acme',role='Developer',jd='Python SQL',saved='1',save='1')
        self.post(self.a,'/interview/evaluate',answer='I built a service for 200 users',level='Intermediate',category='Technical',save='1')
        self.post(self.a,'/tools/tracker',action='add',status='Saved',company='Tech',job_title='QA')
        data=self.a.get('/tools/progress').data
        for expected in [b'comparison',b'3 skills',b'Acme',b'Technical',b'Saved']:
            self.assertIn(expected,data)
        self.assertEqual(len(self.a.get('/account/export').json['records']),4)
        self.assertIn(b'Latest resume',self.a.get('/tools/dashboard').data)

    def test_routes(self):
        from workspace import NAV
        self.register(self.a)
        with self.a.get('/favicon.ico') as favicon:
            self.assertEqual(favicon.status_code,200)
        self.assertIn(b'Clear',self.a.get('/tools/matcher').data)
        for page in [*NAV,'improve']:
            with self.subTest(page=page):
                self.assertEqual(self.a.get('/tools/'+page,follow_redirects=True).status_code,200)
        self.assertEqual(self.a.get('/tools/unknown').status_code,404)
        self.assertEqual(self.b.get('/tools/tracker').status_code,302)
        self.assertEqual(self.b.post('/tools/matcher',data={'resume':(BytesIO(b'bad'),'fake.docx')}).status_code,400)
        self.assertEqual(self.b.post('/export').status_code,400)
        self.assertEqual(self.b.post('/interview/evaluate').status_code,400)
        self.assertIn(b'No saved entries',self.a.get('/tools/resumes').data)

    def test_exports(self):
        for style in STYLES:
            for fmt in ('pdf','docx'):
                r=self.a.post('/export',data=dict(section=['Personal information','Projects'],
                                    content=['Example','Sample application'],style=style,format=fmt))
                self.assertEqual(r.status_code,200)
                if fmt=='docx':
                    self.assertEqual(Document(BytesIO(r.data)).paragraphs[-1].text,'Sample application')
                else:
                    self.assertTrue(r.data.startswith(b'%PDF'))

    def test_career_tools(self):
        from analyzer.job_matcher import years,requirements
        self.assertEqual(years("3–5 years"),3)
        self.assertEqual(requirements("Required: SQL, preferred: Java"),({"SQL"},{"Java"}))
        text='I built the the Python service for 20 users'
        target=dict(jd='Required Python SQL\nPreferred: Docker',company='Acme',role='Engineer',text=text)
        result=match(text,target['jd'])
        self.assertEqual(result['missing'],['SQL'])
        self.assertEqual(result['optional'],['Docker'])
        self.assertEqual(len(rank(text)),20)
        self.assertTrue(0<=result['score']<=100)
        self.assertEqual(review(text)[0]['after'],'Built the Python service for 20 users')
        for key,phrase in [('matcher','JVBER'),('gaps','Week 2'),('careers','20. '),
                           ('improve','Accept'),('letter','Warm regards'),('interview','Technical')]:
            r=self.a.post('/tools/'+key,data=dict(**target,sign='Alex',tone='Warm',level='Advanced'))
            self.assertEqual(r.status_code,200)
            self.assertIn(phrase.encode(),r.data)
            if key=='letter':
                self.assertNotIn(b'Docker',r.data)
        self.assertEqual(self.a.post('/interview/evaluate',data=dict(answer='I built a project for 20 users',level='Beginner')).json['score'],75)

    def test_document_review(self):
        from docx.shared import Pt
        from analyzer.resume_parser import pymupdf
        doc = Document()
        line = doc.add_paragraph()
        line.add_run("Python ").bold = True
        line.add_run("programing").font.size = Pt(9)
        doc.add_table(rows=1,cols=1).cell(0,0).text = "Skills"
        buf = BytesIO()
        doc.save(buf)
        endpoint = "/workspace/correction"
        response = self.post(self.a,endpoint,resume=(BytesIO(buf.getvalue()),"cv.docx"))
        self.assertIn(9,response.json["view"]["rows"][0]["sizes"])
        copy = self.post(self.a,endpoint,resume=(BytesIO(buf.getvalue()),"cv.docx"),
                         edits='{"0":"Python programming"}', resize='[0]')
        edited = Document(BytesIO(copy.data))
        self.assertEqual(edited.paragraphs[0].text,"Python programming")
        self.assertTrue(edited.paragraphs[0].runs[0].bold)
        self.assertEqual(edited.paragraphs[0].runs[1].font.size.pt,10)
        self.assertEqual(edited.tables[0].cell(0,0).text,"Skills")
        with pymupdf.open() as pdf:
            pdf.new_page().insert_text((72,72),"Python programing")
            data = pdf.tobytes()
        response = self.post(self.a,endpoint,resume=(BytesIO(data),"cv.pdf"),
                             edits='{"0":"Python programming"}')
        with pymupdf.open(stream=response.data,filetype="pdf") as corrected:
            page = corrected[0]
            self.assertEqual(page.get_text().strip(),"Python programming")
            self.assertIsNone(page.first_annot)

    def test_analysis_corrected_download(self):
        from analyzer.resume_parser import pymupdf
        import base64, re
        with pymupdf.open() as doc:
            page = doc.new_page(width=560,height=750)
            page.insert_text((42,65),"I has 3 year of experiance in Python programing.")
            page.insert_text((42,96),"Worked on a Flask project")
            doc.new_page().insert_text((45,75),"Unchanged content")
            data = doc.tobytes()
        result = self.post(self.a,'/analyze',resume=(BytesIO(data),'resume.pdf'))
        self.assertIn(b'id="apply-all-pdf"',result.data)
        self.assertIn(b'id="open-review"',result.data)
        self.assertIn(b'id="review-apply"',result.data)
        self.assertIn(b'data-target="edit-1"',result.data)
        self.assertEqual(result.data.count(b'alt="Original PDF page '),2)
        self.assertNotIn(b'id="pdf-review"',self.a.get('/?report=1').data)
        self.assertTrue(result.cache_control.no_store)
        blob = re.search(rb'id="corrected-pdf-data">([^<]+)',result.data)[1]
        with pymupdf.open(stream=base64.b64decode(blob),filetype='pdf') as corrected:
            self.assertEqual(len(corrected),2)
            self.assertEqual(corrected[0].rect.width,560)
            self.assertIn('I have 3 years of experience in Python programming.',corrected[0].get_text())
            self.assertIn('Contributed to a Flask project',corrected[0].get_text())
            self.assertIn('Unchanged content',corrected[1].get_text())
            self.assertIsNone(corrected[0].first_annot)
        self.assertNotIn(blob,self.b.get('/?report=1').data)
        self.assertNotIn(blob,self.a.get('/?report=1').data)

    def test_check_matches_report(self):
        text = "Helped with testing Python applications\n\nBuilt a web application\nBuilt a web application"
        report = self.post(self.a,'/workspace/analyze',text=text)
        response = self.post(self.a,'/workspace/check-text',text=text)
        self.assertTrue(response.cache_control.no_store)
        edits = {x["line"]:x for x in response.json["edits"]}
        self.assertEqual(edits[1]["after"],"Contributed to testing Python applications")
        self.assertIn("outcome",edits[3]["notes"][0])
        self.assertEqual(edits[4]["after"],"")
        for edit in edits.values():
            self.assertIn(edit["notes"][0].encode(),report.data)
        self.assertTrue(response.json["priorities"])
        self.assertEqual(self.post(self.a,'/workspace/check-text',text='  ').status_code,400)
        changed = self.post(self.a,'/workspace/check-text',text='We has knowlege')
        self.assertEqual(changed.json["edits"][0]["after"],"We have knowledge")

    def test_recommended_edits(self):
        result = self.post(self.a,'/workspace/analyze',text="I has 3 year of experiance in Python programing.")
        self.assertIn(b"Recommended edits",result.data)
        self.assertIn(b"I have 3 years of experience in Python programming.",result.data)

    def test_resume_only_roles(self):
        url = "/tools/matcher"
        for key in ('jd','company','role'):
            self.assertNotIn(f'name="{key}"'.encode(), self.a.get(url).data)
        result = self.post(self.a,url,source="paste",text="Python Flask SQL Git Pytest")
        self.assertIn(b"1. Python Developer", result.data)
        self.assertIn(b"100%", result.data)
        result = self.post(self.a,url,source="paste",text="XYZ")
        self.assertIn(b"No matching skills",result.data)

    def test_workspace_links(self):
        import re
        self.register(self.a)
        routes=['/tools/dashboard','/','/tools/builder','/tools/matcher']
        for client in (self.a,self.b):
            for path in routes:
                r=client.get(path)
                self.assertEqual(r.status_code,200)
                html=r.get_data(as_text=True)
                rail=html.split('<aside')[1].split('</aside>')[0]
                self.assertEqual(re.findall('href="([^"]+)"',rail),
                                 routes[:2]+['/tools/builder?tab=correction']+routes[2:])
                self.assertEqual(rail.count('<small>'),1)
                self.assertIn('href="'+path+'" aria-current="page"',rail)
                for href in re.findall('href="([^"]+)"',html.split('<main')[1]):
                    self.assertIn(href.split('?')[0],routes)

    def test_flow(self):
        from analyzer.resume_parser import pymupdf
        from review_state import current
        from tests.test_app import sample
        import re, base64
        self.assertNotIn(b'View report',self.a.get('/tools/dashboard').data)
        self.post(self.a,'/analyze',resume=(BytesIO(sample('vector')),'scan.pdf'))
        page=self.a.get('/tools/dashboard')
        self.assertIn(b'scan.pdf',page.data)
        key=re.search(rb'name="key" value="([a-f0-9]+)"',page.data)[1].decode()
        self.assertEqual(self.post(self.a,'/workspace/checklist',key=key,done='0').status_code,204)
        self.assertIn(b'value="0" checked',self.a.get('/tools/dashboard').data)
        self.assertNotIn(b'scan.pdf',self.b.get('/tools/dashboard').data)
        self.assertIn(b'Python Developer',self.a.get('/tools/builder?import=1').data)
        edits=dict(name='Revised',style='ATS Classic',text='Python Developer\nSkills\nPython SQL')
        draft=self.post(self.a,'/workspace/draft',action='save',**edits)
        self.assertEqual(draft.status_code,302)
        self.assertIn(b'Python SQL',self.a.get(draft.location).data)
        self.assertEqual(self.b.get(draft.location).status_code,404)
        self.assertEqual(self.post(self.a,'/workspace/draft',action='compare',**edits).status_code,302)
        result=self.post(self.a,'/tools/matcher',jd='Python SQL',source='working')
        self.assertIn(b'2/2 skill keywords',result.data)
        pdf=base64.b64decode(re.search(rb'base64,([^"]+)',result.data)[1])
        with pymupdf.open(stream=pdf,filetype="pdf") as doc:
            self.assertIn('Match score',doc[0].get_text())
        self.assertIn(b'Revised',self.post(self.a,'/workspace/analyze',**edits).data)
        self.assertIn(b'pts',self.a.get('/tools/dashboard').data)
        self.assertNotIn(b'value="0" checked',self.a.get('/tools/dashboard').data)
        self.assertEqual(self.a.post('/workspace/draft',data=edits).status_code,403)
        self.assertEqual(match('hello there','hello there')['score'],0)
        self.assertEqual(match('JavaScript C++ SQL','Java C# SQL')['matched'],['SQL'])

    def test_saved_draft_and_history(self):
        self.register(self.a)
        self.register(self.b,'two')
        result=self.post(self.a,'/workspace/draft',action='save',name='Private draft',style='Corporate',text='Example name')
        self.assertEqual(self.b.get(result.location).status_code,404)
        for i in range(7):
            self.post(self.a,'/workspace/analyze',name='Review '+str(i),text='Built a Python project for 300 students',save='1')
        self.assertEqual(self.a.get('/tools/dashboard').data.count(b'data-info='),6)
        self.post(self.a,'/account/logout')
        self.post(self.a,'/account/login',email='one@example.org',password='local-test-123')
        self.assertIn(b'Private draft',self.a.get(result.location).data)
        self.assertIn(b'Review 6',self.a.get('/tools/dashboard').data)
        self.assertNotIn(b'Review 6',self.b.get('/tools/dashboard').data)


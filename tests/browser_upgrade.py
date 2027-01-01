"""Optional end-to-end browser smoke test. Start the app locally first.
Install Playwright and its Chromium browser, or set RESUMIND_BROWSER_PATH.
Set RESUMIND_TEST_URL if the local app is on a non-default port.
"""
import os
import tempfile
from pathlib import Path
from tests.test_scans import samples
from tests.test_upgrade import pdf_sample,word_sample
from playwright.sync_api import sync_playwright
from analyzer.resume_parser import pymupdf

temp = tempfile.TemporaryDirectory()
root = Path(temp.name)
base = os.environ.get('RESUMIND_TEST_URL', 'http://127.0.0.1:5000').rstrip('/')
(root/'original.pdf').write_bytes(pdf_sample())
(root/'original.docx').write_bytes(word_sample())
for name, content in zip(['scan.pdf','scan.docx'],samples()):
    (root/name).write_bytes(content)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('RESUMIND_BROWSER_PATH'),headless=not os.getenv('SHOW_CHROME'))
    ctx=browser.new_context(viewport={'width':1440,'height':900},accept_downloads=True,reduced_motion='reduce')
    page=ctx.new_page(); errors=[]
    # Analysis may wait for another conversion and a fresh Writer process.
    page.set_default_timeout(120000)
    page.set_default_navigation_timeout(120000)
    page.on('pageerror',lambda e:errors.append(str(e)))
    for name in os.getenv('RESUMIND_CASES','scan.pdf scan.docx original.pdf original.docx').split():
        page.goto(base+'/')
        theme = page.locator('#theme')
        before = theme.get_attribute('aria-pressed')
        theme.click()
        assert theme.get_attribute('aria-pressed') != before
        page.locator('#resume').set_input_files(str(root/name))
        page.get_by_alt_text('Original resume page 1',exact=True).wait_for(timeout=120000)
        page.locator('#submit').click()
        page.locator('#open-review').wait_for(timeout=120000)
        page.locator('#open-review').click()
        page.wait_for_url('**/tools/builder?*')
        page.get_by_alt_text('Original page 1',exact=True).wait_for(timeout=120000)
        assert 'tab=correction' in page.url
        assert page.locator('#studio-input').is_hidden()
        def button(label):
            return page.get_by_role('button',name=label,exact=True)
        button('Fix My Resume').click()
        page.get_by_alt_text('Corrected page 1',exact=True).wait_for(timeout=90000)
        button('Original').click()
        page.get_by_alt_text('Original page 1',exact=True).wait_for()
        if os.getenv('RESUMIND_SCREENSHOTS'):
            page.locator('.fix-pages').screenshot(path=str(Path(os.environ['RESUMIND_SCREENSHOTS'])/('before-'+name+'.png')))
        button('Corrected').click()
        button('Undo').click()
        assert button('Download Corrected PDF').is_hidden()
        button('Fix My Resume').click()
        page.get_by_alt_text('Corrected page 1',exact=True).wait_for(timeout=90000)
        if name.startswith('scan') and '0 changes applied' in page.locator('#studio-layout').inner_text():
            page.locator('.studio-fix').filter(has_text='programing').first.get_by_role('button',name='Edit').click()
            page.get_by_label('Replacement text').fill('programming')
            button('Save edit').click()
            page.get_by_alt_text('Corrected page 1',exact=True).wait_for(timeout=90000)

        preview=page.get_by_alt_text('Corrected page 1',exact=True).get_attribute('src').split(',')[1]
        summary = page.locator('.verification').inner_text()
        assert summary.count('1 original · 1 resolved · 0 remaining') == 2, summary
        assert 'Could not confirm' not in summary, summary
        if os.getenv('RESUMIND_SCREENSHOTS'):
            page.locator('.fix-grid').screenshot(path=str(Path(os.environ['RESUMIND_SCREENSHOTS'])/(name+'.png')))
        for fmt in ['PDF','DOCX']:
            with page.expect_download(timeout=90000) as download:
                button('Download Corrected '+fmt).click()
            f=root/('corrected-'+name+'.'+fmt.lower())
            download.value.save_as(str(f))
            if fmt=='PDF':
                from analyzer.visual_review import pdf_view
                assert preview==pdf_view(f.read_bytes())['pages'][0]
                with pymupdf.open(str(f)) as doc:
                    assert 'programming' in doc[0].get_text(),doc[0].get_text()
                    assert doc[0].first_annot is None
                    scale=min(2.5,2400/max(doc[0].rect.width,doc[0].rect.height))
                    expected_png=doc[0].get_pixmap(matrix=pymupdf.Matrix(scale,scale)).tobytes('png')
            else:
                from docx import Document
                output=Document(f)
                if name=='original.docx':
                    assert output.paragraphs[1].text=='Python programming'
                    assert output.paragraphs[1].runs[0].bold
                else:
                    from zipfile import ZipFile
                    with ZipFile(f) as package:
                        assert expected_png == package.read('word/media/image1.png')
                    assert output.inline_shapes
        if name=='original.pdf':
            page.locator('.studio-fix').filter(has_text='Python programing').first.get_by_role('button',name='Edit').click()
            page.get_by_label('Replacement text').fill('Python skills')
            button('Save edit').click()
            page.get_by_alt_text('Corrected page 1',exact=True).wait_for()
            with page.expect_download() as edited:
                button('Download Corrected PDF').click()
            with pymupdf.open(stream=edited.value.path().read_bytes(),filetype='pdf') as doc:
                assert 'Python skills' in doc[0].get_text()
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1'),name
        page.set_viewport_size({'width':1440,'height':900})
        for ext in ['pdf','docx']:
            page.goto(base+'/')
            page.locator('#resume').set_input_files(root/('corrected-'+name+'.'+ext))
            page.locator('#submit').click()
            page.get_by_text('No line edits found by the current rules.',exact=True).wait_for()
            assert 'Python programing' not in page.locator('#recommended-edits').inner_text()
        print(name,'preview, undo, verified downloads and reanalysis PASS',flush=True)
    page.goto(base+'/tools/dashboard')
    page.get_by_text('ATS estimate',exact=True).first.wait_for()
    page.goto(base+'/tools/matcher?source=current')
    page.get_by_role('button',name='Find roles').click()
    page.get_by_text('Suggested roles',exact=False).first.wait_for()
    page.get_by_role('radio',name='Compare a job description').check()
    page.locator('textarea[name=jd]').fill('Required Python and SQL. Preferred Docker.')
    page.get_by_role('button',name='Compare job').click()
    page.get_by_text('Keyword alignment, not hiring probability.').wait_for()
    page.goto(base+'/tools/builder?import=1')
    page.locator('#design').select_option('Executive Slate')
    page.locator('#print-preview').click()
    page.get_by_alt_text('Exported resume page 1').wait_for()
    print('Matcher modes, dashboard and builder print preview PASS',flush=True)
    page.set_viewport_size({'width':390,'height':844})
    for path in ['/','/tools/dashboard','/tools/builder?tab=correction','/tools/matcher']:
        page.goto(base+path)
        if 'correction' in path:
            page.get_by_alt_text('Original page 1',exact=True).wait_for(timeout=120000)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1'),path
    assert not errors,errors
    print('390px mobile layout, all routes and browser JavaScript PASS',flush=True)
    browser.close()
temp.cleanup()

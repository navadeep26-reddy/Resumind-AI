"""Optional end-to-end browser smoke test. Start the app locally first.
Install Playwright and its Chromium browser, or set RESUMIND_BROWSER_PATH.
Set RESUMIND_TEST_URL if the local app is on a non-default port.
"""
import os
import tempfile
from pathlib import Path
from tests.test_upgrade import pdf_sample,word_sample
from playwright.sync_api import sync_playwright
from analyzer.resume_parser import pymupdf

temp = tempfile.TemporaryDirectory()
root = Path(temp.name)
base = os.environ.get('RESUMIND_TEST_URL', 'http://127.0.0.1:5000').rstrip('/')
(root/'original.pdf').write_bytes(pdf_sample())
(root/'original.docx').write_bytes(word_sample())
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('RESUMIND_BROWSER_PATH'),headless=True)
    ctx=browser.new_context(viewport={'width':1440,'height':900},accept_downloads=True,reduced_motion='reduce')
    page=ctx.new_page(); errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    for name in ['original.pdf','original.docx']:
        page.goto(base+'/')
        page.locator('#resume').set_input_files(str(root/name))
        page.get_by_alt_text('Original resume page 1',exact=True).wait_for(timeout=60000)
        page.locator('#submit').click()
        page.locator('#open-review').wait_for(timeout=60000)
        page.locator('#open-review').click()
        page.wait_for_url('**/tools/builder?*')
        page.get_by_alt_text('Original page 1',exact=True).wait_for(timeout=60000)
        assert 'tab=correction' in page.url
        assert page.locator('#studio-input').is_hidden()
        assert page.get_by_text('Python programming',exact=True).count() >= 1
        card=page.locator('.review-card').filter(has_text='Python programming').first
        card.get_by_role('button',name='Accept',exact=True).click()
        page.get_by_text('Corrected preview updated.',exact=False).wait_for(timeout=60000)
        card.get_by_role('button',name='Reject',exact=True).click()
        assert card.get_by_text('Rejected',exact=True).count() == 1
        assert page.get_by_role('button',name='Apply All',exact=True).is_disabled()
        page.get_by_text('No edits accepted — identical to the original.',exact=True).wait_for()
        card.get_by_role('button',name='Undo',exact=True).click()
        page.get_by_role('button',name='Apply All',exact=True).click()
        page.get_by_text('Corrected preview updated.',exact=False).wait_for(timeout=60000)
        page.get_by_alt_text('Corrected page 1',exact=True).wait_for(timeout=60000)
        with page.expect_download(timeout=60000) as download:
            page.get_by_role('button',name='Download PDF',exact=True).click()
        f=root/('corrected-'+name+'.pdf')
        download.value.save_as(str(f))
        with pymupdf.open(str(f)) as doc:
            assert 'Python programming' in ''.join(x.get_text() for x in doc)
        if name.endswith('.docx'):
            from docx import Document
            with page.expect_download(timeout=60000) as word:
                page.get_by_role('button',name='Download DOCX',exact=True).click()
            word.value.save_as(str(root/'corrected.docx'))
            page.get_by_text('Make your own wording correction',exact=True).click()
            page.locator('.review-manual select').select_option(label='Python programing')
            page.get_by_label('Your corrected wording').fill('Python programming skills')
            page.get_by_role('button',name='Accept custom correction').click()
            page.get_by_text('Corrected preview updated.',exact=False).wait_for(timeout=60000)
            with page.expect_download(timeout=60000) as custom:
                page.get_by_role('button',name='Download DOCX',exact=True).click()
            custom.value.save_as(str(root/'custom.docx'))
            assert Document(root/'custom.docx').paragraphs[1].text=='Python programming skills'
            output=Document(root/'corrected.docx')
            assert output.paragraphs[1].text=='Python programming'
            assert output.paragraphs[1].runs[0].bold
        print(name,'original page, accept/reject/undo, live preview and clean download PASS',flush=True)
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
            page.get_by_alt_text('Original page 1',exact=True).wait_for(timeout=60000)
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth+1'),path
    assert not errors,errors
    print('390px mobile layout, all routes and browser JavaScript PASS',flush=True)
    browser.close()
temp.cleanup()

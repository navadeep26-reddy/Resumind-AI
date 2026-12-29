"""Render private pages with a temporary account in an isolated test DB."""
import logging
import re
import subprocess
import tempfile
from pathlib import Path
from threading import Thread
from flask import Flask,request
from werkzeug.serving import make_server
from tests.test_workspace import Workspace
from tests.test_app import word,BytesIO
from workspace import NAV
import os

fixture = Flask(__name__,static_folder=str(Path(__file__).resolve().parents[1]/'static'))
pages = {}


@fixture.get('/view/<slug>')
def view(slug):
    return pages[slug]


@fixture.get('/')
def suite():
    frames = ''.join(f'<iframe width="{width}" height="840" src="/view/{slug}" name="{slug}-{width}"></iframe>'
                     for width in (320,375,1280) for slug in pages)
    return frames+"""
<script>
window.onload=()=>{
 const issues=[];
 const frames=document.querySelectorAll('iframe');
 for(const f of frames){
   const d=f.contentDocument, $=s=>d.querySelector(s), w=f.contentWindow;
   const check=(ok,msg)=>{if(!ok)issues.push(f.name+' '+msg)};
   try{
    $('#theme').click();
    $('#menu').click();check(d.body.classList.contains('fold'),'sidebar');$('#menu').click();
    check([...d.querySelectorAll('form[method=post]')].every(form=>form.elements.csrf?.value),'csrf');
    if($('#builder')){
      const input=$('#sections textarea');input.value='Test Person';input.dispatchEvent(new w.Event('input',{bubbles:true}));
      check($('#paper').textContent.includes('Test Person'),'preview');
      const n=$('#sections').children.length;$('#add').click();check($('#sections').children.length===n+1,'add');
      $('#sections').lastChild.querySelector('button').click();
      check($('#sections').lastChild.querySelector('input').value!=='','reorder');
      $('#sections').lastChild.querySelector('button:last-child').click();
      check($('#sections').children.length===n,'remove');
    }
    if($('#filter')){$('#search').value='unknown';$('#search').dispatchEvent(new w.Event('input'));check(!$('#empty').hidden,'search');}
    if($('#edits')){$('[data-choice=after]').click();check(!$('#copytext').value.includes('the the'),'accept');$('[data-choice=before]').click();check($('#copytext').value.includes('the the'),'reject');}
    if($('#comparison'))check($('#comparison').children.length===3,'comparison');
    if($('#practice'))check($('#ask').textContent.length>10,'question');
    if($('[data-step]'))$('[data-step]').click();
    if($('.plotarea button'))$('.plotarea button').click();
    check(d.documentElement.scrollWidth<=w.innerWidth,'overflow '+d.documentElement.scrollWidth);
   }catch(e){issues.push(f.name+' '+e.message);}
 }
 document.body.dataset.result=issues.length?issues.join('|'):'pass '+frames.length;
};
</script>"""


if __name__=='__main__':
    logging.disable(logging.WARNING)
    case=Workspace()
    case.setUp()
    try:
        case.test_analytics()
        for page in NAV:
            if page!='analyzer':
                pages[page]=case.a.get('/tools/'+page).get_data(as_text=True)
        for page in ['matcher','gaps','careers','improve','letter','interview']:
            pages[page+'Result']=case.post(case.a,'/tools/'+page,company='Example',role='Developer',
                jd='Python Docker',level='Intermediate',sign='Alex',text='I built the the Python service for 20 users').get_data(as_text=True)
        server=make_server('127.0.0.1',0,fixture,threaded=True)
        Thread(target=server.serve_forever,daemon=True).start()
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            exe=Path(os.environ['ProgramFiles(x86)'])/'Microsoft/Edge/Application/msedge.exe'
            r=subprocess.run([str(exe),'--headless','--disable-gpu','--no-first-run','--disable-background-networking',
                '--user-data-dir='+profile,'--dump-dom',f'http://127.0.0.1:{server.server_port}/'],
                timeout=90,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
            result=re.search(rb'data-result="([^"]+)"',r.stdout)
            print(result[1] if result else r.stderr[:300])
            assert result and result[1].startswith(b'pass ')
        server.shutdown()
    finally:
        case.doCleanups()

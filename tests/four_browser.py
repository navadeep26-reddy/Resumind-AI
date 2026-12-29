"""Edge integration checks using a temporary profile, fake resume and private test DB."""
import json
import logging
import os
import subprocess
import tempfile
import time
from pathlib import Path
from threading import Thread
from urllib.request import urlopen

import websocket
from werkzeug.serving import make_server
from app import app
from storage import db, SCHEMA
from tests.test_app import sample

EDGE=Path(os.environ['ProgramFiles(x86)'])/'Microsoft/Edge/Application/msedge.exe'


class Browser:
    def __init__(self,profile,base):
        self.base=base
        self.n=0
        self.errors=[]
        self.process=subprocess.Popen([str(EDGE),'--headless','--disable-gpu','--no-first-run',
                '--disable-background-networking','--remote-debugging-port=0',
                '--user-data-dir='+str(profile),'about:blank'],creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        file=profile/'DevToolsActivePort'
        for _ in range(150):
            if file.exists():
                break
            time.sleep(.1)
        port=file.read_text().splitlines()[0]
        targets=json.load(urlopen(f'http://127.0.0.1:{port}/json/list'))
        page=next(t for t in targets if t['type']=='page')
        self.ws=websocket.create_connection(page['webSocketDebuggerUrl'],timeout=25,suppress_origin=True)
        for area in ('Page','Runtime','DOM','Log'):
            self.call(area+'.enable')

    def call(self,method,**params):
        self.n+=1
        self.ws.send(json.dumps(dict(id=self.n,method=method,params=params)))
        while True:
            r=json.loads(self.ws.recv())
            if r.get('method')=='Runtime.exceptionThrown':
                self.errors.append(r['params']['exceptionDetails']['text'])
            if r.get('method')=='Log.entryAdded' and r['params']['entry']['level']=='error':
                self.errors.append(r['params']['entry']['text'][:120])
            if r.get('id')==self.n:
                assert 'error' not in r,r.get('error')
                return r['result']

    def js(self,expr):
        r=self.call('Runtime.evaluate',expression=expr,returnByValue=True,awaitPromise=True)
        if 'exceptionDetails' in r:
            raise AssertionError(r['result'].get('description'))
        return r['result'].get('value')

    def wait(self,expr):
        for _ in range(125):
            try:
                if self.js(expr):
                    return
            except AssertionError:
                pass
            time.sleep(.1)
        raise AssertionError((expr,self.js("location.pathname"),self.js("document.body.innerText.slice(0,140)")))

    def go(self,path):
        self.call('Page.navigate',url=self.base+path)
        self.wait("document.readyState==='complete' && location.pathname+location.search==="+json.dumps(path))

    def layouts(self,paths):
        for w,h in [(1440,900),(1366,768),(768,1024),(390,844)]:
            self.call('Emulation.setDeviceMetricsOverride',width=w,height=h,deviceScaleFactor=1,mobile=w<900)
            for path in paths:
                self.go(path)
                self.js("document.querySelectorAll('main details').forEach(d=>d.open=true)")
                assert self.js("document.documentElement.scrollWidth<=innerWidth"),(path,w,self.js("document.documentElement.scrollWidth"))
                assert self.js("[...document.querySelectorAll('aside a')].map(n=>n.textContent.trim())")==['Dashboard','Resume Analyzer','Resume Builder','Job Matcher']
                assert self.js("[...document.querySelectorAll('main a:not([download])')].every(a=>['/','/tools/dashboard','/tools/builder','/tools/matcher'].includes(a.pathname))")
                if w<900:
                    self.js("document.querySelector('#menu').click()")
                    assert self.js("!document.querySelector('#sidebar').inert")
                    self.call('Input.dispatchKeyEvent',type='keyDown',key='Escape',code='Escape',windowsVirtualKeyCode=27)
                    self.wait("document.querySelector('#sidebar').inert")
                print(w,h,path,'OK',flush=True)

    def flow(self,doc):
        self.go('/')
        self.js("document.querySelector('#theme').click()")
        dark=self.js("document.documentElement.classList.contains('dark')")
        node=self.call('DOM.querySelector',nodeId=self.call('DOM.getDocument')['root']['nodeId'],selector='#resume')
        self.call('DOM.setFileInputFiles',nodeId=node['nodeId'],files=[str(doc)])
        self.wait("document.querySelector('#selected').innerText.includes('fixture.pdf')")
        self.js("document.querySelector('#submit').click()")
        self.wait("document.querySelector('pre')?.textContent.includes('Python Developer')")
        assert self.js("document.documentElement.classList.contains('dark')")==dark
        self.js("document.querySelector('.handoff a').click()")
        self.wait("document.querySelector('#paper')?.textContent.includes('Python Developer')")
        self.js("$('#toggle').click();$('#raw').value+='\\nSkills\\nPython SQL';$('#raw').dispatchEvent(new Event('input',{bubbles:true}));$('#toggle').click()")
        assert self.js("$('#paper').textContent.includes('SQL')")
        self.js("document.querySelector('[value=save]').click()")
        self.wait("location.search.includes('version=') && document.querySelector('#paper')?.textContent.includes('SQL')")
        self.js("document.querySelector('[value=compare]').click()")
        self.wait("document.querySelector('#source')?.value==='working'")
        self.js("document.querySelector('[name=jd]').value='Required Python SQL';document.querySelector('#matchform [type=submit]').click()")
        self.wait("document.querySelector('#match-output')?.innerText.includes('2/2')")
        self.js("document.querySelector('[name=jd]').value='Required Java';document.querySelector('[name=jd]').dispatchEvent(new Event('input',{bubbles:true}))")
        assert self.js("document.querySelector('#match-output').hidden")
        self.wait("document.querySelector('#match-output')?.innerText.includes('0/1')")
        self.go('/tools/dashboard')
        self.js("document.querySelector('#steps input[type=checkbox]').click()")
        self.wait("!document.querySelector('#toast').hidden")
        self.go('/tools/dashboard')
        assert self.js("document.querySelector('#steps input[type=checkbox]').checked")
        self.js("document.querySelector('.role').click()")
        self.wait("document.querySelector('[name=role]')?.value.length>0")
        print('Workflow passed',flush=True)

    def close(self):
        self.ws.send(json.dumps(dict(id=99999,method="Browser.close")))
        self.ws.close()
        self.process.wait(timeout=12)


if __name__=='__main__':
    logging.disable(logging.WARNING)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        folder=Path(tmp)
        app.config.update(DATABASE=str(folder/'test.sqlite'))
        with app.app_context():
            db().executescript(SCHEMA)
        server=make_server('127.0.0.1',0,app,threaded=True)
        Thread(target=server.serve_forever,daemon=True).start()
        doc=folder/'fixture.pdf'
        doc.write_bytes(sample('vector'))
        b=Browser(folder/'edge',f'http://127.0.0.1:{server.server_port}')
        try:
            b.layouts(['/tools/dashboard','/','/tools/builder','/tools/matcher'])
            b.flow(doc)
            b.layouts(['/tools/dashboard','/?report=1','/tools/builder?import=1','/tools/matcher?source=working'])
            assert not b.errors,b.errors
            print('Browser checks passed')
        finally:
            b.close()
            server.shutdown()

import os
import secrets
import subprocess
import sys
import unittest


class RenderDemo(unittest.TestCase):
    def test_demo_only(self):
        code = """
from wsgi import app
c=app.test_client()
base='https://resumind-demo.onrender.com'
for url in ['/', '/tools/dashboard', '/tools/builder', '/tools/matcher']:
    r=c.get(url, base_url=base)
    assert r.status_code == 200
    assert b'Portfolio demo' in r.data
    assert b'id="open-account"' not in r.data
assert c.get('/healthz', base_url=base).json=={'status':'ok'}
assert c.post('/account/register',base_url=base).status_code==403
"""
        env = dict(os.environ)
        env.pop("RESUMIND_HOSTS", None)
        env.update(RESUMIND_DEMO="1", RESUMIND_SECRET_KEY=secrets.token_hex(32),
                   RENDER_EXTERNAL_HOSTNAME="resumind-demo.onrender.com")
        r = subprocess.run([sys.executable,"-c",code], env=env, capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)

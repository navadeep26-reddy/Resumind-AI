"""Check the production entry point without changing the local Flask app."""
import os
import secrets
import subprocess
import sys
import unittest
from pathlib import Path


class Hosted(unittest.TestCase):
    def run_python(self, code, **settings):
        env = {k:v for k,v in os.environ.items() if not k.startswith("RESUMIND_")}
        return subprocess.run([sys.executable, "-c", code], env={**env, **settings},
                              cwd=Path(__file__).resolve().parents[1],
                              text=True, capture_output=True)

    def test_configuration(self):
        for settings in ({}, {"RESUMIND_SECRET_KEY": secrets.token_hex(32),
                              "RESUMIND_HOSTS": "*"}):
            result = self.run_python("import wsgi", **settings)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("RuntimeError: Set RESUMIND_", result.stderr)

    def test_hosted_routes(self):
        result = self.run_python("""
import os
from wsgi import app
assert app.secret_key == os.environ["RESUMIND_SECRET_KEY"]
c = app.test_client()
assert c.get('/healthz').json == {'status': 'ok'}
assert c.get('/', base_url='https://unknown.invalid').status_code == 400
for path in ['/', '/tools/dashboard', '/tools/builder', '/tools/matcher']:
    response = c.get(path, base_url='https://resume.example.org')
    assert response.status_code == 200
    assert response.cache_control.no_store
    if path == '/':
        cookie = response.headers['Set-Cookie']
        assert all(x in cookie for x in ('__Host-resumind=', 'Secure', 'HttpOnly', 'SameSite=Lax'))
""", RESUMIND_SECRET_KEY=secrets.token_hex(32), RESUMIND_HOSTS="resume.example.org")
        self.assertEqual(result.returncode, 0, result.stderr)

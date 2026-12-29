"""Optional local Edge smoke test. Run as python -m tests.browser_check."""
import os
import subprocess
import tempfile
from pathlib import Path
from threading import Thread

from werkzeug.serving import make_server
from flask import request
from app import app
from tests.test_app import word

EDGE = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft/Edge/Application/msedge.exe"
CHECK = """
<script>
window.addEventListener('load', () => {
  const test = (ok,name) => {if(!ok) throw new Error(name)};
  const themeButton = document.querySelector('#theme');
  const prev = document.documentElement.classList.contains('dark');
  themeButton.click();
  test(document.documentElement.classList.contains('dark') !== prev,'theme');
  const picker = document.querySelector('#resume');
  if(picker) {
    const transfer = new DataTransfer();
    transfer.items.add(new File(['test'],'example.pdf'));
    document.querySelector('#drop').dispatchEvent(new DragEvent('drop',{dataTransfer:transfer}));
    test(document.querySelector('#selected').textContent.includes('example.pdf'),'drop');
    document.querySelector('#remove').click();
    test(!picker.files.length,'remove');
  } else {
    test(document.querySelector('a[download]').href.startsWith('data:application/pdf;base64,JVBER'),'report');
    document.querySelectorAll('details').forEach(node => node.open=true);
  }
  document.body.dataset.check = (document.documentElement.scrollWidth <= innerWidth ? 'pass-' : 'overflow-') + innerWidth;
});
</script>"""


@app.after_request
def add_checks(response):
    if request.path in ("/", "/analyze") and response.status_code == 200:
        response.set_data(response.get_data().replace(b"</body>", CHECK.encode()+b"</body>"))
    return response


@app.get("/preview")
def preview():
    from io import BytesIO
    return app.test_client().post("/analyze", data={"resume":(BytesIO(word("Built a Python app for 400 users")), "sample.docx")}).data


@app.get("/frame")
def frame():
    width = int(request.args["width"])
    path = "/preview" if request.args["page"] == "results" else "/"
    return f'''<iframe width="{width}" height="900" src="{path}"></iframe>
    <script>window.onload=()=>document.body.dataset.check =
    document.querySelector("iframe").contentDocument.body.dataset.check;</script>'''


if __name__ == "__main__":
    server = make_server("127.0.0.1", 0, app)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        for width in (320, 375, 1280):
            for path in ("home", "results"):
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
                    cmd = [str(EDGE), "--headless", "--disable-gpu", "--no-first-run",
                           "--disable-background-networking", f"--user-data-dir={profile}",
                           f"--window-size={width},900", "--dump-dom",
                           f"http://127.0.0.1:{server.server_port}/frame?width={width}&page={path}"]
                    r = subprocess.run(cmd, capture_output=True, timeout=40,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
                    import re
                    marker = re.search(rb'data-check="([^"]+)"',r.stdout)
                    print(width,path,marker[1] if marker else r.stderr[:200])
                    assert marker and marker[1] == f"pass-{width}".encode()
    finally:
        server.shutdown()

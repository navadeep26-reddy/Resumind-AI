"""Local one-click launcher; does not expose the app to the network."""
import argparse
import logging
import threading
import webbrowser
from hashlib import sha256

from werkzeug.serving import make_server
from analyzer.ocr import DATA, DIGEST


def main():
    parser = argparse.ArgumentParser(description="Start Resumind AI on localhost.")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser.")
    parser.add_argument("--port", type=int, default=5000, help="Local port (default 5000).")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    model = DATA / "eng.traineddata"
    if not model.is_file() or sha256(model.read_bytes()).hexdigest() != DIGEST:
        print("OCR data is missing or damaged. Re-extract the complete project ZIP.")
        return 1

    try:
        from tesserocr import PyTessBaseAPI
        with PyTessBaseAPI(path=str(DATA), lang="eng"):
            print("English OCR ready.")
    except (ImportError, RuntimeError, OSError):
        print("OCR engine unavailable. Run Setup.cmd to install tesserocr.")
        return 1
    from analyzer.word_preview import find_libreoffice, INSTALL_MESSAGE
    if find_libreoffice():
        print("LibreOffice detected: original DOCX previews enabled.", flush=True)
    else:
        print(INSTALL_MESSAGE, flush=True)
        print("PDF previews and resume analysis remain available.", flush=True)

    from app import app
    logging.basicConfig(level=logging.INFO)
    try:
        server = make_server("127.0.0.1", args.port, app, threaded=True)
    except (OSError, SystemExit):
        print(f"Cannot start on port {args.port}. Close the existing server or use a different port.")
        return 1

    url = f"http://127.0.0.1:{args.port}"
    print(f"Resumind AI 5.3 is running at {url}", flush=True)
    print("Keep this window open. Press Ctrl+C to stop the server.", flush=True)
    if not args.no_browser:
        def open_site():
            try:
                if not webbrowser.open(url):
                    print(f"Open {url} in your browser.", flush=True)
            except Exception:
                print(f"Open {url} in your browser.", flush=True)
        threading.Thread(target=open_site, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

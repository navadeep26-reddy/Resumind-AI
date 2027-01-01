FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000
WORKDIR /srv/resumind
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libstdc++6 libreoffice-writer fonts-liberation fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 resumind \
    && install -d -o resumind -g resumind /srv/resumind/instance
COPY requirements.txt requirements-prod.txt ./
RUN python -m pip install --no-cache-dir -r requirements-prod.txt
COPY app.py accounts.py storage.py review_state.py tracker.py workspace.py wsgi.py ./
COPY analyzer/ analyzer/
COPY static/ static/
COPY templates/ templates/
COPY tessdata/eng.traineddata tessdata/eng.traineddata
USER resumind
RUN soffice --version && python -c "from analyzer.ocr import DATA, DIGEST, sha256; assert sha256((DATA/'eng.traineddata').read_bytes()).hexdigest() == DIGEST; import analyzer.resume_parser, analyzer.report_generator"
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=5 CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/healthz',timeout=4).close()"
CMD ["sh", "-c", "exec gunicorn --no-control-socket --bind 0.0.0.0:${PORT} --workers 1 --threads 2 --timeout 180 --graceful-timeout 60 wsgi:app"]

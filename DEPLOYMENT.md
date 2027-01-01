# Resumind AI deployment

This repository supports one small Linux Docker service behind an HTTPS proxy. Local Windows development still uses python app.py. For hosting, the Dockerfile starts Gunicorn with wsgi:app. The hosted entry point requires configuration and uses HTTPS-only session cookies. The Dockerfile installs headless LibreOffice Writer and Liberation/DejaVu fonts; no desktop UI is required. DOCX rendering may vary with fonts.

## Build and smoke test

Run these commands in a Linux shell from the repository root with Docker installed. Use an isolated test volume. The local HTTP health probe checks startup and database connectivity. Use HTTPS staging for login and session tests.

```sh
docker build -t resumind:staging .
export RESUMIND_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
docker run -d --name resumind-check -p 127.0.0.1:8000:8000 \
  -e RESUMIND_SECRET_KEY -e RESUMIND_HOSTS=localhost \
  -v resumind-test:/srv/resumind/instance resumind:staging
curl --retry 10 --retry-connrefused --retry-delay 2 -fsS http://127.0.0.1:8000/healthz
docker logs resumind-check
docker stop resumind-check
docker rm resumind-check
```

## Configure a private staging service first

1. Select the Dockerfile at the repository root. Use one instance, one worker and two threads. Start with 2 GB RAM and measure OCR memory and latency under realistic load. The default port is 8000. A host-provided PORT takes precedence.
2. Generate a fresh random secret once using Python secrets.token_hex(32). Store the output as RESUMIND_SECRET_KEY in the host secret manager. Keep the same value across restarts. Never commit or log it. Rotation signs users out.
3. Set RESUMIND_HOSTS to the exact staging hostname, without scheme, port or path. Separate additional hostnames by commas. Keep localhost and 127.0.0.1 internal. Forward the original Host header. Probe GET /healthz with an allowed hostname and expect HTTP 200 and {"status":"ok"}.
4. Mount a persistent writable disk at /srv/resumind/instance for workspace.sqlite. The container runs as UID 10001. Ensure this user can create files on that disk. An empty disk creates a fresh database. Take access-controlled, consistent SQLite backups and verify restoration before accepting real users.
5. Require HTTPS at the public edge. Redirect HTTP to HTTPS and keep the container port private. Configure request timeouts for OCR and a body limit of 10 MiB plus 256 KiB multipart overhead. Apply request throttling to login, registration, analysis and document processing. Keep uploaded content, request bodies, cookies and secrets out of logs.
6. Retain the bundled English OCR data. The image build checks the model digest. Use synthetic documents in staging. Review retention, deletion and access policies before accepting personal resumes.

## Launch checks

- Run python -m unittest discover -s tests -v in a test checkout with requirements-prod.txt and an Arial-compatible arial.ttf available to Pillow.
- Test both fresh and returning sessions over HTTPS. Verify dashboard, analyzer, builder, correction studio and matcher on desktop/mobile. Test native PDF and scanned PDF; DOCX upload, review handoff, original preview, selection, clean PDF/DOCX export; job description and resume-only matching; print preview and sign-out.
- Save a synthetic review with consent, restart the service and confirm the same account can retrieve it and another account cannot. Guest work is in process memory and expires after inactivity, eviction or restart. Uploaded originals for correction are session-bound and retained in a 40 MiB shared in-memory cache for at most 15 minutes. The cache is not durable. Browser-local drafts can remain on the device.
- Monitor memory, request latency, error rates and disk use. Confirm backups before enabling public access. Keep a previous image and database snapshot for rollback. Drain traffic before reverting the image and verify database compatibility before restoring any snapshot.

Do not scale out with the current SQLite and in-memory guest state. Move durable records and transient workspaces to shared services before adding replicas.

## Free Render portfolio demo

Use the repository's render.yaml as a Render Blueprint. It creates one free Docker web service in Singapore, no paid disk or database, and generates the secret automatically. The runtime uses RENDER_EXTERNAL_HOSTNAME for host validation. Demo mode is guest-only, disables account endpoints and rotates session signing keys on restart. Show sample resumes only. No durable history is promised. Free services may sleep after 15 minutes of inactivity. The actual container build and free service memory limits must be verified after the first deploy, particularly OCR and LibreOffice conversion under concurrent requests. Only synthetic resumes should be used for the free portfolio demo.

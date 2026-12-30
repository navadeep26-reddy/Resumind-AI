"""Hosted entry point. Local development continues to use python app.py."""
import os
import re


from app import app
from storage import db

secret = os.getenv("RESUMIND_SECRET_KEY", "")
hosts = [h.strip().lower() for h in os.getenv("RESUMIND_HOSTS", "").split(",") if h.strip()]
if len(secret.strip()) < 32:
    raise RuntimeError("Set RESUMIND_SECRET_KEY to a persistent random secret of at least 32 characters.")
if not hosts or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
                    for host in hosts for label in host.split(".")):
    raise RuntimeError("Set RESUMIND_HOSTS to comma-separated hostnames without schemes or ports.")

app.config.update(
    SECRET_KEY=secret,
    TRUSTED_HOSTS=hosts + ["localhost", "127.0.0.1"],
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_NAME="__Host-resumind",
    SESSION_COOKIE_PATH="/",
    SESSION_COOKIE_DOMAIN=None,
    DEBUG=False,
)


@app.get("/healthz")
def health():
    db().execute("SELECT 1 FROM users LIMIT 1").fetchone()
    return {"status": "ok"}


@app.after_request
def production_headers(response):
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    return response

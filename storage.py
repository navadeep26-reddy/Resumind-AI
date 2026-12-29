"""SQLite persistence for local Resumind accounts."""
import sqlite3
from pathlib import Path
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
 email TEXT NOT NULL UNIQUE, password TEXT NOT NULL, version INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS applications(
 id INTEGER PRIMARY KEY, owner INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 company TEXT NOT NULL, job_title TEXT NOT NULL, applied TEXT, url TEXT, status TEXT,
 interview TEXT, notes TEXT, followup TEXT);
CREATE TABLE IF NOT EXISTS records(
 id INTEGER PRIMARY KEY, owner INTEGER REFERENCES users(id) ON DELETE CASCADE NOT NULL,
 kind TEXT NOT NULL, name TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP,
 score INTEGER, ats INTEGER, skills INTEGER, body TEXT, report BLOB);
CREATE INDEX IF NOT EXISTS owner_kind ON records(owner,kind);
CREATE INDEX IF NOT EXISTS owner_app ON applications(owner);
CREATE TABLE IF NOT EXISTS review_info(
 review INTEGER PRIMARY KEY REFERENCES records(id) ON DELETE CASCADE,
 meta TEXT NOT NULL, done TEXT NOT NULL DEFAULT '[]');
"""


def db():
    if 'db' not in g:
        g.db = sqlite3.connect(current_app.config['DATABASE'],timeout=8)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def initialize(app):
    path = Path(app.instance_path)
    path.mkdir(exist_ok=True)
    app.config.setdefault("DATABASE",str(path/"workspace.sqlite"))
    with app.app_context():
        db().executescript(SCHEMA)
        db().close()

    @app.teardown_appcontext
    def close(exc):
        if 'db' in g:
            g.db.close()

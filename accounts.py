"""Account and private record routes for the loopback workspace."""
import hmac
import secrets
import sqlite3
from base64 import b64encode
from io import BytesIO
from datetime import timedelta

from flask import (abort, flash, g, redirect, request, send_file, session,
                   render_template, jsonify)
from werkzeug.security import generate_password_hash, check_password_hash
from storage import db, initialize


def history(kind):
    if not g.user:
        return []
    return db().execute("""SELECT id,kind,name,created,score,ats,skills,report IS NOT NULL AS downloadable
        FROM records WHERE owner=? AND kind=? ORDER BY id DESC""",(g.user["id"],kind)).fetchall()


def store(kind,name,score,ats=None,skills=None,body=None,report=None):
    if not g.user:
        return
    cursor = db().execute("""INSERT INTO records(owner,kind,name,score,ats,skills,body,report)
                    VALUES(?,?,?,?,?,?,?,?)""",
                 (g.user["id"],kind,name,score,ats,skills,body,report))
    db().commit()
    return cursor.lastrowid


def record(key,columns):
    if not g.user:
        abort(403)
    row = db().execute("SELECT "+columns+" FROM records WHERE owner=? AND id=?",
                       (g.user["id"],key)).fetchone()
    if not row:
        abort(404)
    return row


def install_accounts(app):
    initialize(app)
    app.config.update(SECRET_KEY=secrets.token_bytes(32),SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax",PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
                      TRUSTED_HOSTS=["127.0.0.1","localhost","[::1]"])

    @app.before_request
    def identify():
        g.user = None
        if session.get("uid"):
            g.user = db().execute("SELECT id,name,email FROM users WHERE id=? AND version=?",
                                  (session["uid"],session["version"])).fetchone()
        if request.method=="POST" and (g.user or request.endpoint in ("account","save_draft","checklist","analyze_edits","select_review")
                                       or request.headers.get("Sec-Fetch-Site")=="cross-site"):
            token = request.headers.get("X-CSRF-Token") or request.form.get("csrf","")
            if not session.get("csrf") or not hmac.compare_digest(token.encode(),session["csrf"].encode()):
                return "Session expired. Refresh the page and try again.",403

    @app.context_processor
    def current():
        return dict(user=g.user,csrf=session.setdefault("csrf",secrets.token_urlsafe(32)))

    @app.after_request
    def protect(response):
        if request.endpoint!="static":
            response.headers["Cache-Control"]="no-store"
            response.headers["X-Content-Type-Options"]="nosniff"
            response.headers["Content-Security-Policy"]="frame-ancestors 'self'; base-uri 'self'; form-action 'self'"
        return response

    @app.post("/account/<action>")
    def account(action):
        from review_state import forget
        conn = db()
        form = request.form
        name,email = form.get("name","").strip()[:100],form.get("email","").strip().lower()
        password = form.get("password","")
        def failure(msg):
            flash(msg)
            return redirect("/tools/dashboard#account")
        if action in ("register","login"):
            if len(email)>254 or len(password)>256 or not email or not password:
                return failure("Check the email address and password.")
            if action=="register":
                if not name or len(password)<10 or "@" not in email:
                    return failure("Provide a name, email and at least 10 password characters.")
                try:
                    conn.execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                                 (name,email,generate_password_hash(password)))
                    conn.commit()
                except sqlite3.IntegrityError:
                    return failure("Email already in use.")
            user = conn.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
            if not user or not check_password_hash(user["password"],password):
                return failure("Incorrect email or password.")
            forget()
            session.clear()
            session.update(uid=user["id"],version=user["version"])
            session.permanent = True
            flash("Welcome, "+user["name"])
            return redirect("/tools/dashboard")
        if not g.user:
            abort(403)
        uid = g.user["id"]
        if action=="logout":
            forget()
            session.clear()
            return redirect("/")
        if action=="profile":
            if not name:
                return failure("Enter a display name.")
            conn.execute("UPDATE users SET name=? WHERE id=?",(name,uid))
            conn.commit()
            return failure("Profile updated")
        if action not in ("password","delete"):
            abort(404)
        row = conn.execute("SELECT password FROM users WHERE id=?",(uid,)).fetchone()
        if len(password)>256 or not check_password_hash(row["password"],password):
            return failure("Check the current password.")
        if action=="delete":
            conn.execute("DELETE FROM users WHERE id=?",(uid,))
        else:
            new = form.get("new","")
            if not 10<=len(new)<=256:
                return failure("Choose a password of 10–256 characters.")
            conn.execute("UPDATE users SET password=?,version=version+1 WHERE id=?",
                         (generate_password_hash(new),uid))
        conn.commit()
        forget()
        session.clear()
        if action=="delete":
            session["deleted_owner"]=uid
        flash("Account deleted" if action=="delete" else "Password updated. Sign in again.")
        return redirect("/tools/dashboard#account")

    @app.get("/account/export")
    def account_export():
        if not g.user:
            abort(403)
        data = dict(profile=dict(g.user))
        for table in ("applications","records"):
            items = []
            for row in db().execute("SELECT * FROM "+table+" WHERE owner=?",(g.user["id"],)):
                item = dict(row)
                if item.get("report"):
                    item["report"] = b64encode(item["report"]).decode()
                items.append(item)
            data[table] = items
        response = jsonify(data)
        response.headers["Content-Disposition"]="attachment; filename=resumind.json"
        return response

    @app.get("/records/<int:key>")
    def download(key):
        pdf = record(key,"report")["report"]
        if not pdf:
            abort(404)
        return send_file(BytesIO(pdf),download_name="report.pdf",as_attachment=True)

    @app.post("/records/<int:key>/delete")
    def delete_record(key):
        from review_state import forget
        record(key,"id")
        db().execute("DELETE FROM records WHERE id=? AND owner=?",(key,g.user["id"]))
        db().commit()
        flash("Saved entry removed")
        forget()
        return redirect("/tools/dashboard")

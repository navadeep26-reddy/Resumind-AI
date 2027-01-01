"""Short-lived workspaces keyed by a random signed-session identifier."""
import json
import secrets
from collections import OrderedDict
from datetime import date
from hashlib import sha256
from threading import RLock
from time import monotonic

from flask import abort, g, session, request, redirect, url_for, flash
from storage import db
from accounts import store, record
from analyzer.scoring import analyze_text
from analyzer.ats_checker import check_ats
from analyzer.recommendations import recommend
from analyzer.careers import rank
from analyzer.documents import STYLES

TEMP = OrderedDict()
LOCK = RLock()
# Keep only the latest uploaded original per workspace, in bounded memory.
# Never write original resumes to SQLite or include them in the session cookie.
ORIGINALS = OrderedDict()
ORIGINAL_TTL = 900
ORIGINAL_BUDGET = 40 * 1024**2


def _prune_originals(now):
    for owner, item in list(ORIGINALS.items()):
        if now - item["at"] >= ORIGINAL_TTL or owner not in TEMP:
            ORIGINALS.pop(owner, None)


def remember_original(item, data, kind):
    state()
    owner = session["workspace"]
    token = secrets.token_urlsafe(24)
    with LOCK:
        now = monotonic()
        _prune_originals(now)
        ORIGINALS.pop(owner, None)
        while ORIGINALS and sum(len(x["data"]) for x in ORIGINALS.values()) + len(data) > ORIGINAL_BUDGET:
            ORIGINALS.popitem(last=False)
        ORIGINALS[owner] = dict(token=token, data=data, kind=kind,
                                name=item["filename"], at=now, key=item["key"])
        item["original_token"] = token
    return token


def original(token=None):
    owner = session.get("workspace")
    with LOCK:
        _prune_originals(monotonic())
        item = ORIGINALS.get(owner)
        work = TEMP.get(owner)
        current_item = work.get("current") if work else None
        if (not item or not current_item or current_item.get("original_token") != item["token"]
                or (token is not None and (not token.isascii() or not secrets.compare_digest(token, item["token"])))):
            return None
        return item

TEXT_META = dict(kind="text",ocr=0,blank=0,pages=None,tables=None,columns=None)


def state():
    key = session.setdefault("workspace",secrets.token_hex(24))
    now = monotonic()
    with LOCK:
        while TEMP and next(iter(TEMP.values()))["at"] < now-3600:
            TEMP.popitem(last=False)
        item = TEMP.setdefault(key,dict(at=now,current=None,history=[],steps={},drafts=[],working=None))
        TEMP.move_to_end(key)
        item["at"] = now
        if len(TEMP)>24:
            TEMP.popitem(last=False)
        _prune_originals(now)
        return item


def forget():
    with LOCK:
        TEMP.pop(session.get("workspace"),None)
        ORIGINALS.pop(session.get("workspace"), None)


def make_review(text,name,meta=None,day=None):
    meta = meta or TEXT_META.copy()
    a = analyze_text(text)
    ats = check_ats(text,a,meta)
    rec = recommend(a,ats)
    return dict(text=text,filename=name,meta=meta,a=a,ats=ats,rec=rec,
                today=day or date.today().isoformat(),key=sha256(text.encode()).hexdigest())


def registered(key):
    if not g.user:
        return None
    return db().execute("""SELECT r.*,d.meta FROM records r LEFT JOIN review_info d ON d.review=r.id
            WHERE r.owner=? AND r.kind='resume' AND r.id=?""",(g.user["id"],key)).fetchone()


def load_saved(key):
    row = registered(key)
    if row is None:
        abort(404)
    item = make_review(row['body'],row['name'],json.loads(row['meta']) if row['meta'] else None,
                       row['created'][:10])
    item['saved_id'] = row['id']
    return item


def current():
    work = state()
    if not work["current"] and g.user:
        last = db().execute("SELECT id FROM records WHERE kind='resume' AND owner=? ORDER BY id DESC LIMIT 1",
                            (g.user["id"],)).fetchone()
        if last:
            work["current"] = load_saved(last["id"])
    return work['current']


def remember(item, pdf, save):
    work = state()
    with LOCK:
        ORIGINALS.pop(session.get("workspace"), None)
    if save and g.user:
        key = store("resume",item['filename'],item['a']['score'],item['ats']['score'],
                    item['a']['count'],item['text'],pdf)
        db().execute("INSERT INTO review_info(review,meta) VALUES(?,?)",(key,json.dumps(item["meta"])))
        db().commit()
        item["saved_id"] = key
    work["current"] = item
    work["history"] = (work["history"]+[
        dict(score=item["a"]["score"],name=item["filename"],saved_id=item.get("saved_id"))
    ])[-6:]


def dashboard(saved):
    work = state()
    item = current()
    if not item:
        return dict(review=None)
    recent = work["history"]
    ids = {r["saved_id"] for r in recent}
    earlier = [dict(score=r["score"],name=r["name"]) for r in reversed(saved) if r["id"] not in ids]
    past = (earlier+recent)[-6:]
    skills = item["a"]["categories"][2]["score"]
    roles = [role for role in rank(item["text"]) if role["score"]][:3]
    done = work["steps"].get(item["key"],[])
    if item.get("saved_id"):
        row = db().execute("SELECT done FROM review_info WHERE review=?",(item['saved_id'],)).fetchone()
        if row:
            done = json.loads(row["done"])
    return dict(review=item,series=past,done=done,roles=roles,
                bars=[("ATS readability",item["ats"]["score"]),
                      ("Content",round((item["a"]["score"]-skills)*100/80)),("Skills",skills*5)])


def drafts():
    if g.user:
        return [dict(r) for r in db().execute("SELECT id,name,created FROM records WHERE owner=? AND kind='draft' ORDER BY id DESC",(g.user['id'],))]
    return [dict(id=d['id'],name=d['name'],created=d['created']) for d in state()['drafts']]


def draft(key):
    if g.user:
        row = record(key,"kind,body")
        if row["kind"]=="draft":
            return json.loads(row["body"])
    else:
        for d in state()["drafts"]:
            if str(d["id"])==str(key):
                return d
    abort(404)


def install_reviews(app):
    @app.post('/workspace/checklist')
    def checklist():
        item = current()
        if not item or request.form.get("key") != item["key"]:
            abort(409)
        done = [i for i in range(min(len(item["rec"]["tips"]),4))
                if str(i) in request.form.getlist("done")]
        work = state()
        if len(work["steps"])>=24:
            work["steps"].pop(next(iter(work["steps"])))
        work['steps'][item['key']] = done
        if item.get('saved_id') and registered(item['saved_id']):
            db().execute("""INSERT INTO review_info(review,meta,done) VALUES(?,?,?)
                          ON CONFLICT(review) DO UPDATE SET done=excluded.done""",
                         (item['saved_id'],json.dumps(item['meta']),json.dumps(done)))
            db().commit()
        return '',204

    @app.post('/workspace/draft')
    def save_draft():
        form = request.form
        text = form.get('text','').strip()
        if not text or len(text)>60000 or form.get("style") not in STYLES:
            abort(400)
        data = dict(text=text,style=form['style'],name=form.get("name","").strip()[:100] or "Resume draft",
                    created=date.today().isoformat())
        rows = list(zip(form.getlist("section"),form.getlist("content")))
        if len(rows)>120 or sum(len(k)+len(v) for k,v in rows)>80000:
            abort(400)
        if rows:
            data['rows']=rows
        work = state()
        work['working']=data
        if form.get("action")=="compare":
            return redirect("/tools/matcher?source=working")
        if g.user:
            data["id"]=store("draft",data['name'],None,body=json.dumps(data))
        else:
            data['id']=secrets.token_hex(8)
            work['drafts'] = [data]+work["drafts"][:9]
        flash("Version saved")
        return redirect(url_for("tool",page="builder",version=data["id"]))


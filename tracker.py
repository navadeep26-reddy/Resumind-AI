import csv
from datetime import date
from io import StringIO
from urllib.parse import urlsplit
from flask import request, redirect, g, abort, flash, Response
from storage import db

STATUSES = ("Saved","Applied","Assessment","Interview","Selected","Rejected","Offer accepted")
FIELDS = ("company","job_title","applied","url","status","interview","notes","followup")


def statistics(owner):
    counts = dict(db().execute("SELECT status,count(*) FROM applications WHERE owner=? GROUP BY status",(owner,)))
    return [(s,counts.get(s,0)) for s in STATUSES]


def manage(ctx):
    owner = g.user["id"]
    conn = db()
    today = date.today().isoformat()
    rows = conn.execute("SELECT * FROM applications WHERE owner=? ORDER BY id DESC",(owner,)).fetchall()
    ctx.update(applications=rows,counts=statistics(owner),statuses=STATUSES,today=today,
               reminders=sorted([(r[k],r['company'],label,r['job_title']) for r in rows
                        if r['status'] not in ('Rejected','Offer accepted') for k,label in
                        [('interview','Interview'),('followup','Follow-up')] if r[k] and r[k]>=today]))
    if request.method=='GET':
        return
    form = request.form
    action = form.get("action")
    if action=="csv":
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(FIELDS)
        for row in rows:
            writer.writerow([("'"+row[k] if row[k].lstrip().startswith(("=","+","-","@")) else row[k])
                             for k in FIELDS])
        return Response(output.getvalue(),mimetype="text/csv",
                        headers={"Content-Disposition":"attachment; filename=applications.csv"})
    key = form.get("id")
    if action in ("edit","delete") and not any(str(r["id"])==key for r in rows):
        abort(404)
    if action=="delete":
        conn.execute("DELETE FROM applications WHERE id=? AND owner=?",(key,owner))
    elif action in ("add","edit"):
        data = {k:form.get(k,"").strip()[:5000] for k in FIELDS}
        try:
            for k in ("applied","interview","followup"):
                if data[k]:
                    data[k] = date.fromisoformat(data[k]).isoformat()
            url = urlsplit(data["url"])
            if data["url"] and (url.scheme not in ("http","https") or not url.hostname):
                raise ValueError()
            if data['status'] not in STATUSES or not data['company'] or not data['job_title']:
                raise ValueError()
        except ValueError:
            ctx["error"]="Check the company, position, dates, status and HTTP or HTTPS link."
            return
        if action=="add":
            conn.execute("INSERT INTO applications(owner,company,job_title,applied,url,status,interview,notes,followup) VALUES (?,?,?,?,?,?,?,?,?)",(owner,*data.values()))
        else:
            conn.execute("UPDATE applications SET company=?,job_title=?,applied=?,url=?,status=?,interview=?,notes=?,followup=? WHERE id=? AND owner=?",(*data.values(),key,owner))
    else:
        abort(400)
    conn.commit()
    flash("Application deleted" if action=="delete" else "Application saved")
    return redirect("/tools/tracker")

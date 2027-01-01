"""Resumind 4 workspace routes."""
from flask import render_template, request, abort, g, redirect, flash
from accounts import install_accounts, record, history, store
from tracker import manage, statistics
from review_state import dashboard,current,drafts,draft,state
from base64 import b64encode
from analyzer.job_matcher import match, summary
from analyzer.resume_parser import extract, ResumeError
from analyzer.ocr import OcrUnavailable
from analyzer.report_generator import simple_pdf


def field(key, size=30000):
    return request.form.get(key,'').strip()[:size]


def source(lock):
    upload = request.files.get("resume")
    if upload:
        kind = upload.filename.lower().split(".")[-1]
        if kind not in ("pdf","docx"):
            raise ResumeError("Choose a PDF or DOCX.")
        data = upload.read()
        if len(data)>10*1024**2:
            raise ResumeError("File exceeds 10 MB.")
        with lock:
            return extract(data,kind)[0]
    if field("source")=="current":
        if not current():
            raise ResumeError("Analyze a resume first.")
        return current()["text"]
    if field("source")=="working":
        if not state()["working"]:
            raise ResumeError("Reopen the draft in Resume Builder.")
        return state()["working"]["text"]
    if field("source").startswith("draft:"):
        return draft(field("source")[6:])["text"]
    if field("saved"):
        saved = record(field("saved"),"body,kind")
        if saved["kind"]!="resume":
            abort(404)
        return saved["body"]
    text = field("text",60000)
    if not text:
        raise ResumeError("Upload a document or paste resume text.")
    return text


def process(page,ctx,lock):
    mode = field("mode", 20)
    if page == 'matcher' and mode == "description" and not field("jd"):
        raise ResumeError("Paste the job description to compare your resume.")
    if page == 'matcher' and (mode == "roles" or not field('jd')):
        from analyzer.careers import rank
        if field('source') == 'upload' and not request.files.get('resume'):
            raise ResumeError("Choose a PDF or DOCX first.")
        text = source(lock)
        roles = [r for r in rank(text) if r['matched']][:8]
        upload = request.files.get('resume')
        ctx.update(role_matches=roles, source_name=upload.filename if upload else (current()['filename'] if field('source')=='current' and current() else ''),
                   resume_text=text if field('source') == 'paste' else '')
        return
    text = source(lock)
    if page=='interview':
        from analyzer.interview import questions
        level = field("level")
        if level not in ("Beginner","Intermediate","Advanced"):
            raise ResumeError("Choose a difficulty.")
        ctx.update(level=level,bank=questions(text,level))
    if page=='improve':
        from analyzer.editor import review
        ctx.update(edits=review(text),draft=text)
    if page=='careers':
        from analyzer.careers import rank
        ctx.update(roles=rank(text))
    if page in ('matcher','gaps','letter'):
        company,role,jd = field("company",150),field("role",150),field("jd")
        if page=="matcher":
            company, role = company or "Company unspecified",role or "Job match"
            ctx.update(resume_text=text,jd=jd)
        if not all((company,role,jd)):
            raise ResumeError("Enter a company, role and description.")
        m = match(text,jd)
        ctx.update(m=m,company=company,role=role)
        if page=='letter':
            from analyzer.letters import letter
            ctx.update(draft=letter(text,role,company,jd,field('tone'),field('sign',100)))
        if page=='matcher':
            pdf = simple_pdf(role+" / "+company,summary(m))
            ctx.update(download=b64encode(pdf).decode())
            if field("save"):
                store("match",role+" / "+company,m["score"],report=pdf)

NAV = {
    'dashboard': ('Dashboard','M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'),
    'analyzer': ('Resume Analyzer','M14 14l7 7M16 9a7 7 0 1 1-14 0 7 7 0 1 1 14 0'),
    'builder': ('Resume Builder','M4 20l1-5L17 3l4 4L9 19zM14 6l4 4'),
    'matcher': ('Job Matcher','M3 7h18v13H3zM8 7V4h8v3M3 11l9 3 9-3'),
    'gaps': ('Skill Gap Analyzer','M4 20v-6m8 6V9m8 11V3'),
    'careers': ('Career Explorer','M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M16 8l-3 6-5 2 3-6z'),
    'interview': ('Mock Interview','M8 5a4 4 0 0 1 8 0v6a4 4 0 0 1-8 0zM4 11a8 8 0 0 0 16 0M12 19v3'),
    'letter': ('Cover Letter','M2 5h20v14H2zM2 6l10 8L22 6'),
    'tracker': ('Application Tracker','M6 4H3v18h18V4h-3M8 2h8v5H8zM7 13l4 4 6-7'),
    'resumes': ('My Resumes','M2 6V4h8l3 3h9v13H2z'),
    'progress': ('Progress Analytics','M3 3v18h18M6 16l5-6 4 3 6-8'),
    'settings': ('Settings','M3 7h6m4 0h8M3 17h10m4 0h4M9 5h4v4H9zM13 15h4v4h-4z'),
}


def install(app, lock):
    install_accounts(app)
    @app.post("/interview/evaluate")
    def feedback():
        from analyzer.interview import evaluate
        level,answer = field('level'),field('answer',8000)
        if level not in ('Beginner','Intermediate','Advanced') or not answer:
            abort(400)
        result = evaluate(answer,level)
        if field("save"):
            store("practice",level+" / "+field("category",50),result["score"])
        return result

    from analyzer.documents import STYLES, blocks_from_form, render
    from flask import send_file
    from io import BytesIO
    app.jinja_env.globals.update(styles=STYLES)

    @app.post('/export')
    def export_document():
        blocks = blocks_from_form(request.form)
        style = field('style') or 'ATS Classic'
        kind = field('format')
        if not blocks or style not in STYLES or kind not in ('docx','pdf') or sum(len(s) for _,s in blocks)>100000:
            return "Provide document content up to 100,000 characters.",400
        match = kind == "docx" and field("word_layout") != "editable"
        return send_file(BytesIO(render(blocks,style,kind,match_pdf=match)),as_attachment=True,
                         download_name="Resumind."+kind)
    @app.post("/workspace/builder-preview")
    def builder_preview():
        from flask import jsonify
        from analyzer.visual_review import pdf_view
        blocks = blocks_from_form(request.form)
        style = field("style") or "ATS Classic"
        if not blocks or style not in STYLES or sum(len(s) for _,s in blocks)>100000:
            return {"error": "Enter resume content before generating a print preview."}, 400
        try:
            with lock:
                pages = pdf_view(render(blocks, style, "pdf"))["pages"]
            return jsonify(pages=pages)
        except Exception:
            return {"error": "Unable to render this preview. Shorten the document and retry."}, 400

    app.jinja_env.globals.update(nav=NAV)

    @app.route('/tools/<page>', methods=['GET','POST'])
    def tool(page):
        if page not in NAV and page != 'improve':
            abort(404)
        ctx = dict(page=page, title=NAV.get(page, ('Resume Editor',))[0])
        if page in ('tracker','resumes','progress') and not g.user:
            flash("Sign in to access your private workspace")
            return redirect("/tools/settings")
        if page not in ('settings','tracker','builder','analyzer'):
            ctx.update(saved=history("resume"))
        if page in ('dashboard','progress','resumes'):
            ctx.update(matches=history("match"))
        if page in ('progress','resumes','interview'):
            ctx.update(practice=history("practice"))
        if page=='dashboard':
            ctx.update(dashboard(ctx['saved']))
        if page in ('builder','matcher'):
            ctx.update(versions=drafts(),review=current(),working=state()['working'])
        if page=='builder' and request.args.get("version"):
            ctx.update(initial=draft(request.args["version"]))
        if g.user and page=='progress':
            ctx.update(counts=statistics(g.user["id"]))
        if page=="tracker":
            response = manage(ctx)
            if response is not None:
                return response
        if page in ('tracker','settings','resumes','dashboard','progress','builder','analyzer'):
            return redirect('/') if page=='analyzer' else render_template("tools.html",**ctx)
        if request.method=='POST':
            try:
                process(page,ctx,lock)
            except (ResumeError,OcrUnavailable) as exc:
                return render_template("tools.html", **ctx,error=str(exc) if isinstance(exc,ResumeError) else "OCR unavailable."),400
        return render_template('tools.html', **ctx)


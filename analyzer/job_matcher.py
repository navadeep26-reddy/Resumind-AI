"""Small two-document TF-IDF model and explicit evidence checks."""
import math
import re
from collections import Counter
from .skill_extractor import skills


def names(text):
    return {s for group in skills(text).values() for s in group}


def similarity(a, b):
    stop = set("and with for the you are our from this will that required preferred your have must".split())
    def terms(text):
        return Counter(t for t in re.findall(r"[\w+#.]+", text.lower()) if len(t)>2 and t not in stop)
    x,y = terms(a),terms(b)
    def vector(freq):
        return {k:(1+math.log(n))*(1+math.log(3/(1+int(k in x)+int(k in y))))
                for k,n in freq.items()}
    u,v = vector(x),vector(y)
    norm = math.sqrt(sum(n*n for n in u.values())*sum(n*n for n in v.values()))
    return min(100,round(100*sum(n*v.get(k,0) for k,n in u.items())/(norm or 1)))


def requirements(jd):
    required, preferred = set(),set()
    mode = required
    for s in re.split(r"[\n;]|(?<=\.)\s+|,\s*(?=(?:preferred|required|optional|bonus)\b)",jd,flags=re.I):
        if re.search(r"preferred|nice.to.have|bonus|optional|a plus|desirable|not required",s,re.I):
            mode = preferred
        elif re.search(r"must|required|requirements|essential|minimum|responsibilities|mandatory",s,re.I):
            mode = required
        mode.update(names(s))
    return required, preferred-required


def years(text):
    text = re.sub(r"\b(\d{1,2})\s*(?:-|–|to)\s*\d{1,2}(?=\s*(?:years?|yrs?)\b)",r"\1",text,flags=re.I)
    return max([int(x) for x in re.findall(r"\b(\d{1,2})\+?\s*(?:years?|yrs?)\b",text,re.I)], default=0)


def degree(text):
    for level,pattern in [(3,r"ph\.?d|doctorate"),(2,r"master|m\.?tech|m\.?sc|mba|mca"),(1,r"bachelor|b\.?tech|b\.?sc|bca|b\.?e\b|degree")]:
        if re.search(r"\b(?:"+pattern+")", text,re.I):
            return level
    return 0


def _alternatives(jd, group, have):
    """Collapse adjacent skill alternatives within the same requirement tier."""
    from .skill_extractor import CONTACT, START, INDEX
    result = set(group)
    for line in CONTACT.sub(' ', jd).splitlines():
        previous = None
        for token in START.finditer(line):
            for name, pattern in INDEX.get(token.group().lower(), ()):
                hit = pattern.match(line, token.start())
                if not hit:
                    continue
                if name not in group:
                    previous = None
                    break
                options = {name}
                if previous and re.fullmatch(r'\s*(?:or|/)\s*',line[previous[0]:hit.start()],re.I):
                    options.update(previous[1])
                    result.discard(previous[2])
                    result.discard(name)
                label = ' or '.join(sorted(options))
                result.add(label)
                if options & have:
                    have.add(label)
                previous = hit.end(), options, label
                break
    return result


def resume_evidence(text):
    """Repair common OCR boundaries without changing the uploaded document."""
    labels = r"Languages|Frameworks|Tools|Databases|Technologies|Libraries|Skills"
    text = re.sub(r"\b(" + labels + r")(?=[A-Z])", r"\1 ", text)
    text = re.sub(r"(?i:\b(?:data\s*&\s*M[U]?L))(?=scikit-learn)", "Data & ML ", text)
    text = re.sub(r"\b(scikit-learn|SQLite|TensorFlow|OpenCV)(?=AI\s*/)", r"\1 ", text)
    text = re.sub(r"\bGenerative Al\b", "Generative AI", text)
    have = names(text)
    evidence = {}
    for line in text.splitlines():
        line = line.strip().lstrip("¢•* ").strip()
        if not line:
            continue
        for skill in names(line):
            evidence.setdefault(skill, line[:240])
        if re.search(r"\b(image analysis|image segmentation|image classification|lesion detection)\b", line, re.I) and re.search(
                r"\b(built|implemented|developed|trained|applied|created|designed|deployed)\b", line, re.I):
            if "Computer Vision" not in have:
                have.add("Computer Vision")
                evidence["Computer Vision"] = "Inferred from project · " + line[:240]
    related = {}
    databases = have & {"SQLite","PostgreSQL","MySQL","SQL Server"}
    if databases and "SQL" not in have:
        related["SQL"] = ", ".join(sorted(databases)) + " found. SQL query skills are unverified."
    return have, evidence, related


def match(text,jd):
    have, evidence, related = resume_evidence(text)
    existing = sorted(have)
    req,pref = requirements(jd)
    req = _alternatives(jd, req, have)
    pref = _alternatives(jd, pref, have)
    partial = {label: related["SQL"] for label in (req | pref) - have
               if "SQL" in related and "SQL" in label.split(" or ")}
    rows = [("TF-IDF cosine similarity",similarity(text,jd),10)]
    for label,group,weight in [("Required skills",req,60),("Preferred skills",pref,10)]:
        if group:
            rows.append((label,round(100*(len(group & have)+.5*len(group & partial.keys()))/len(group)),weight))
    notes = [label + " (half credit) · " + detail for label, detail in partial.items()]
    notes.extend(s + " · " + evidence[s] for s in sorted((req | pref) & have) if s in evidence and evidence[s].startswith("Inferred"))
    for label,fn in [("Years of experience",years),("Degree level",degree)]:
        target, value = fn(jd),fn(text)
        levels = ["unverified","bachelor","master","doctorate"]
        show = lambda n: levels[n] if fn==degree else str(n) if n else "unverified"
        notes.append(f"{label} · job {show(target)} / resume {show(value)}")
        if target:
            rows.append((label,min(100,round(100*value/target)),10))
    recognized = len(rows)>1
    score = round(sum(v*w for _,v,w in rows)/sum(w for _,_,w in rows)) if recognized else 0
    tips = []
    if not recognized:
        tips.append("No recognized requirements. Add specific technologies, experience or education before comparing.")
        rows = []
    for label, pattern in [("Experience",r"\b(?:internship|intern|developer|engineer|analyst|years?|experience)\b"),
                           ("Education",r"\b(?:university|college|bachelor|master|b\.?tech|m\.?tech|diploma|degree)\b")]:
        evidence = next((s.strip() for s in text.splitlines() if len(s.split())>=2 and re.search(pattern,s,re.I)),None)
        notes.append(label+" evidence: "+(evidence[:200] if evidence else "No clear evidence detected"))
    if req & have:
        tips.append("Show how you applied "+", ".join(sorted(req & have)[:3])+" in the most relevant project or role.")
    for label,group in [("required",req-have),("preferred",pref-have)]:
        if group:
            tips.append(f"Add evidence for these {label} skills only if accurate: "+", ".join(sorted(group)))
    if years(jd)>years(text):
        tips.append("State your verified years of experience explicitly. Dates alone are not counted.")
    if degree(jd)>degree(text):
        tips.append("Check the education requirement and spell out your actual qualification.")
    if not tips:
        tips.append("Connect the shared keywords to specific projects and their verified outcomes.")
    return dict(score=score, rows=rows, notes=notes, tips=tips, existing=existing,
                matched_required=sorted(req&have), matched_preferred=sorted(pref&have),
                total=len(req|pref),coverage=round(100*len((req|pref)&have)/(len(req|pref) or 1)),
                matched=sorted((req|pref)&have), required=sorted(req),preferred=sorted(pref),
                partial_required=sorted(req & partial.keys()), partial_preferred=sorted(pref & partial.keys()),
                missing=sorted(req-have-partial.keys()),optional=sorted(pref-have-partial.keys()))


def summary(result):
    lines = ["Keyword alignment, not a hiring probability.",f"Match score: {result['score']}/100"]
    lines.extend(f"{k}: {v}% (weight {w})" for k,v,w in result["rows"])
    for name in ["required","preferred","matched","partial_required","partial_preferred","missing","optional"]:
        lines.append(name.title()+": "+(", ".join(result[name]) or "None identified"))
    return lines + result["notes"] + result["tips"]

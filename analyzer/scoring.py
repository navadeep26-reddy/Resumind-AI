import re
from itertools import islice
from .skill_extractor import skills, has_skill

HEADINGS = {
    "Education": r"education(?:al qualifications?)?|academics?|qualifications?",
    "Experience": r"(?:(?:professional|work|relevant|internship|employment) )?experience[s]?|employment history|internships?",
    "Projects": r"(?:(?:academic|personal|selected|technical|key|major) )?projects?",
    "Certifications": r"certifications?|certificates?|licenses and certifications",
    "Technical skills": r"(?:technical |core |programming )?skills|technologies|tech stack",
    "Other": r"summary|profile|objective|interests|languages|awards|achievements|leadership|references",
}
ACTION = r"\b(built|created|designed|developed|implemented|managed|increased|led|reduced|delivered|optimized|improved|automated|deployed|tested|trained|mentored|coordinated|launched|maintained|analyzed|integrated|achieved|saved|scaled|organized|resolved|supported|engineered|processed|served)\b"
METRIC = r"(?:\d+(?:[.,]\d+)*\+?\s*(?:%|x\b|percent\b|users?|students?|clients?|requests?|hours?|seconds?|ms\b|projects?|customers?|members?|records?|teams?|people|downloads?|tests?|tickets?|images?|samples?|models?|employees|days?|minutes?)(?!\w)|[$₹]\s*\d+)"
ROLE = r"\b(?:engineer|developer|designer|analyst|consultant|manager|researcher|intern(?:ship)?|assistant|scientist|trainee|administrator|freelancer)\b"
DEGREE = r"\b(?:b\.?\s?(?:tech|e|sc|ca|ba|com)|m\.?\s?(?:tech|sc|ca|ba|s)|ph\.?d|bachelor\w*|master\w*|diploma|higher secondary|class (?:12|xii))\b"
DATE = r"\b(?:19|20)\d{2}\b"


def analyze_text(text):
    lines = [s.strip(" \t•–-") for s in text.splitlines() if s.strip(" \t•–-")]
    sections, body, current = {}, [], None
    for line in lines:
        title, sep, tail = line.partition(":")
        heading = next((k for k, v in HEADINGS.items() if re.fullmatch(v, title.strip(), re.I)), None)
        if heading:
            current = sections.setdefault(heading, [])
            line = tail.strip()
        if line:
            body.append(line)
            if current is not None:
                current.append(line)

    def match(regex, content=text):
        return bool(re.search(regex, content, re.I))

    def section(name):
        return "\n".join(sections.get(name, []))

    contact = {
        "email": match(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}"),
        "phone": match(r"(?<!\d)(?:\+?91[\s.-]?)?[6-9](?:[ .-]?\d){9}(?!\d)|(?<!\d)(?:\+\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)"),
        "LinkedIn": match(r"linkedin\.com/in/[\w-]+"),
        "GitHub": match(r"github\.com/[\w-]+"),
    }
    groups = skills(text)
    count = sum(map(len, groups.values()))
    unique = list(dict.fromkeys(s.lower() for s in body))
    actions = [s for s in unique if match(ACTION, s)]
    metrics = [s for s in actions if match(METRIC, s)]
    duplicates = len([s for s in body if len(s.split()) >= 5]) - sum(len(s.split()) >= 5 for s in unique)
    education = section("Education") or "\n".join(s for s in body if match(DEGREE, s))
    work = section("Experience") or "\n".join(s for s in body if match(ROLE, s) and match(DATE, s))
    projects = section("Projects") or "\n".join(s for s in body if match(r"\bproject\b", s) and match(ACTION, s))
    cert = section("Certifications") or "\n".join(s for s in body if match(r"\bcertified\b", s))
    words = len(text.split())
    categories = []

    def add(label, *rules):
        maximum = sum(limit for limit, _, _ in rules)
        value = sum(points for _, points, _ in rules)
        reasons = [f"{limit-points} pts · {tip}" for limit, points, tip in rules if points < limit]
        categories.append(dict(name=label, score=value, maximum=maximum, reasons=reasons))

    add("Contact information", *((n, n * ok, f"Include a readable {field} {'link' if n==2 else 'contact'}.")
        for (field, ok), n in zip(contact.items(), (3, 3, 2, 2))))
    add("Education",
        (7, 7 * match(DEGREE, education), "Name your degree or qualification."),
        (5, 5 * match(r"\b(university|college|institute|school|iit|nit|academy)\b", education), "Identify the school or institution."),
        (3, 3 * match(DATE, education), "Include your graduation year."))
    applied = sum(1 for _ in islice(filter(has_skill, actions), 2))
    work_lower = work.lower()
    stuffing = count >= 12 and not applied
    add("Technical skills",
        (12, min(6 if stuffing else 12, count*2), "Replace unsupported keyword lists with evidence of use." if stuffing else "List up to six specific tools or languages you actually use."),
        (8, 4*applied, "Show tools in two distinct action bullets."))
    add("Experience and internships",
        (5, 5 * match(ROLE, work), "Identify a role or internship."),
        (4, 4 * match(DATE, work), "Date your role or internship."),
        (6, min(6, 3*sum(s in work_lower for s in actions)), "Describe two distinct contributions under Experience."))
    add("Projects",
        (5, 5 * (len(projects.split()) >= 5), "Describe what a project does and who uses it."),
        (5, 5 * has_skill(projects), "Name the project technology."),
        (5, 5 * match(ACTION, projects), "Describe your personal contribution with an action verb."))
    add("Certifications",
        (3, 3 * (len(cert.split()) >= 2), "List the credential name if earned."),
        (2, 2 * match(r"\b(aws|google|microsoft|coursera|oracle|ibm|cisco|nptel|udemy|issued by)\b|"+DATE, cert), "Add the issuer or completion year."))
    length = 10 if 300 <= words <= 800 else 6 if 200 <= words <= 1000 else 2 if 100 <= words <= 1200 else 0
    add("Resume length", (10, length, f"{words} words detected. Aim for 300–800 concise words."))
    add("Measurable achievements", (10, min(10, 5*len(metrics)), "Quantify two distinct contributions using verified results."))
    score = sum(c["score"] for c in categories)
    label = next(label for limit, label in [(90,"Outstanding"),(80,"Excellent"),(70,"Good"),(60,"Average"),(0,"Needs Improvement")] if score >= limit)
    return dict(score=score, label=label, categories=categories, words=words, groups=groups,
                count=count, contact=contact, headings=[k for k in sections if k != "Other"],
                missing=[k for k in HEADINGS if k != "Other" and not section(k)],
                actions=len(actions), metrics=len(metrics), duplicates=duplicates,
                leadership=match(r"\b(led|mentored|chaired|team lead|president|captain|coordinated)\b"),
                internship=match(r"\bintern(?:ship)?\b", work), body=body)

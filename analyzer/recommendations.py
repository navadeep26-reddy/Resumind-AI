import re
from .scoring import ACTION


def recommend(a, ats):
    strengths, weaknesses, tips = [], [], []
    for item in a["categories"]:
        if item["score"] == item["maximum"]:
            strengths.append(f"{item['name']} meets all rubric checks.")
        else:
            gap = item["maximum"] - item["score"]
            weaknesses.append(f"{item['name']} · {gap} points available")
            priority = "High" if gap >= 10 or item["name"].startswith("Contact") else "Medium" if gap >= 5 else "Low"
            tips.append((priority, item["name"], " ".join(r.split(" · ",1)[1] for r in item["reasons"])))
    if a["leadership"]:
        strengths.append("Leadership language detected.")
    if a["internship"]:
        strengths.append("Internship experience is identifiable.")
    if a["metrics"]:
        strengths.append(f"{a['metrics']} distinct action lines include measurable scope.")
    if a["missing"]:
        tips.append(("Medium", "Missing or unclear sections", "Use clear headings where applicable: " + ", ".join(a["missing"])))
    for check in ats["checks"]:
        if check["status"] in ("Warning", "Failed"):
            tips.append(("High" if check["status"]=="Failed" else "Low", "ATS · "+check["name"], check["detail"]))
    if a["actions"] < 3:
        tips.append(("Medium", "Action verbs", "Choose precise verbs where accurate, such as built, tested, managed or improved."))
    examples = []
    for line in a["body"]:
        if len(line.split()) > 35 or len(line.split()) < 3 or "@" in line:
            continue
        cleaned = re.sub(r"^(?:I was responsible for |Responsible for )", "", line, flags=re.I)
        cleaned = re.sub(r"^I (?="+ACTION+")", "", cleaned, flags=re.I)
        cleaned = re.sub(r"^In order to (.+?), I ("+ACTION+r".+)$", r"\2 to \1", cleaned, flags=re.I)
        if cleaned and (re.match(ACTION, cleaned, re.I) or cleaned != line):
            bullet = cleaned[0].upper()+cleaned[1:].rstrip(".")+"."
            if bullet not in examples:
                examples.append(bullet)
        if len(examples) == 2:
            break
    tips.sort(key=lambda t: ["High","Medium","Low"].index(t[0]))
    return dict(strengths=strengths, weaknesses=weaknesses, tips=tips, examples=examples[:2])

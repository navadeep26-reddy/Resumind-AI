import re
from .job_matcher import names
from .scoring import ACTION


def letter(text,role,company,jd,tone,sign):
    keywords = names(jd)
    shared = sorted(keywords & names(text))
    facts = []
    for raw in text.splitlines():
        line = raw.strip(" •-\t")
        if not 4<=len(line.split())<=45 or "@" in line or not re.match(r"(?:I )?"+ACTION,line,re.I):
            continue
        statement = re.sub(r"^I ","",line).rstrip(".")
        facts.append((len(names(line)&keywords), "I "+statement[:1].lower()+statement[1:]+"."))
    facts.sort(key=lambda row:-row[0])
    opening = {"Warm":f"I’m excited to apply for the {role} position at {company}.",
               "Concise":f"I’m applying for {role} at {company}."}.get(tone,
               f"Please consider my application for the {role} position at {company}.")
    body = ["Dear Hiring Team,",opening]
    if shared:
        body.append("My background includes "+", ".join(shared[:5])+", which I understand are relevant to this role.")
    if facts:
        body.append(" ".join(list(dict.fromkeys(row[1] for row in facts))[:1 if tone=="Concise" else 3]))
    if tone!="Concise":
        body.append(f"I would welcome a conversation about the priorities of the {role} team and how I could contribute.")
    body.extend(["Thank you for your consideration.",("Warm regards," if tone=="Warm" else "Sincerely,")+"\n"+sign])
    return "\n\n".join(body)

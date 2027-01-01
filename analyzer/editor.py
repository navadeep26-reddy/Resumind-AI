"""Conservative, deterministic resume copy editing. Never manufacture credentials."""
import re
from .scoring import ACTION, METRIC

SPELLINGS = dict(zip(
    "managment experiance responsibile developement recieved sucessfully implimented proffesional teh acheived enviroment programing occured seperate knowlege accomodate acheivement acheivements communcation comunication maintanance maintainance responsibilites responsiblities efficency effecient collabration colloboration collabrated intership interships technolgy technolgies algoritm alogrithm datbase databse framwork framworks sucessfull succesfully sucessful avaliable availabe consistant orgnization orgnisation presenation perfomance performace analysys analyis".split(),
    "management experience responsible development received successfully implemented professional the achieved environment programming occurred separate knowledge accommodate achievement achievements communication communication maintenance maintenance responsibilities responsibilities efficiency efficient collaboration collaboration collaborated internship internships technology technologies algorithm algorithm database database framework frameworks successful successfully successful available available consistent organization organisation presentation performance performance analysis analysis".split()))
TECH = {"javascript":"JavaScript", "typescript":"TypeScript", "github":"GitHub",
        "postgresql":"PostgreSQL", "mongodb":"MongoDB", "pytorch":"PyTorch",
        "tensorflow":"TensorFlow", "opencv":"OpenCV", "mysql":"MySQL",
        "html":"HTML", "css":"CSS", "sql":"SQL", "apis":"APIs"}
# Leave contact information, links and handles intact.
PROTECTED = re.compile(r"(?:https?://|www\.|[\w.-]+\.(?:com|org|io|net|dev)/)\S+|[\w.+-]+@[\w.-]+|(?<!\w)@[\w.-]+", re.I)
# Missing boundaries between formatted runs in exported resumes.
JOIN = re.compile(
    r"(?<=[a-z]{3})(?=(?:January|February|March|April|May|June|July|August|September|October|November|December|Ongoing|Completed)\b)"
    r"|(?<=[a-z]{5})(?=(?:19|20)\d{2}\b)"
    r"|(?<=\d)(?=Web\b)"
    r"|(?<=learn)(?=AI\b)|(?<=Lite)(?=AI\b)"
    r"|(?<=Frameworks)(?=[A-Z])|(?<=Databases)(?=[A-Z])|(?<=Skills)(?=[A-Z])"
    r"|(?<=ML)(?=scikit-learn\b)")
WEAK = re.compile(r"^(?:worked on|helped with|responsible for|involved in|did|assisted with)\b",re.I)
MANUAL_OUTCOME = "Consider adding an outcome or scale if you can verify it."


def _pass(text, *, seen=None):
    if seen is None:
        seen = set()
    items = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        key = " ".join(line.lower().split())
        notes, categories = [], []
        after = line
        duplicate = len(key.split()) >= 3 and key in seen
        seen.add(key)
        protected = []
        def mask(match):
            protected.append(match[0])
            return "\ue000"+str(len(protected)-1)+"\ue001"
        after = PROTECTED.sub(mask, line)
        def change(value, category, note):
            nonlocal after
            if value != after:
                after = value
                if category not in categories:
                    categories.append(category)
                notes.append(note)
        def spelling(m):
            original = m[0]
            word = SPELLINGS[original.lower()]
            return word.upper() if original.isupper() else word.capitalize() if original[0].isupper() else word
        change(JOIN.sub(" ", after),"Formatting","Separate joined words or dates.")
        change(re.sub(r"\b(?:"+"|".join(SPELLINGS)+r")\b",spelling,after,flags=re.I),
               "Spelling","Correct misspelled words.")
        change(re.sub(r"\b(?:"+"|".join(TECH)+r")\b",lambda m:TECH[m[0].lower()],after,flags=re.I),
               "Professional wording","Use conventional spelling and capitalization for technical terms.")
        fixed = re.sub(r"\b([A-Za-z]{2,})(?: +\1\b)+",r"\1",after,flags=re.I)
        change(fixed,"Grammar","Remove a repeated word.")
        fixed = after
        for pattern,replacement in [
            (r"\bI has\b","I have"),(r"\bI is\b","I am"),
            (r"\b(We|They|You|we|they|you) has\b",r"\1 have"),(r"\b(We|They|You|we|they|you) is\b",r"\1 are"),
            (r"\b(He|She|It|he|she|it) have\b",r"\1 has"),(r"\b(He|She|It|he|she|it) are\b",r"\1 is"),
            (r"\b([2-9]|\d{2,}) (year|month|week|project|client|user|team|report)\b",r"\1 \2s"),
            (r"\b(a|A) (?=(?:API|engineer|intern|analyst|application|opportunity|organization|interface)\b)",r"\1n "),
            (r"\ban (?=(?:developer|project|team|system|software|database|website|program|university)\b)","a "),
            (r"\b(?:a|an) bachelors degree\b","a bachelor's degree"),
            (r"\b(?:a|an) masters degree\b","a master's degree"),
        ]:
            fixed = re.sub(pattern,replacement,fixed)
        change(fixed,"Grammar","Fix agreement, plural forms or articles.")
        change(re.sub(r" +([,;])",r"\1",after),"Formatting","Remove extra spaces before punctuation.")
        change(re.sub(r"(?<=\w) {2,3}(?=[A-Za-z])", " ", after),
               "Formatting","Remove extra spaces between words.")
        change(re.sub(r" +\.(?=\s|$)", ".", after),
               "Formatting","Remove spaces before a period.")
        change(re.sub(r"\b([Ii]) am good at\b", r"\1 am skilled in", after),
               "Professional wording","Use professional language.")
        prefix = re.match(r"^[\s•*-]*",after).group()
        body = after[len(prefix):]
        rewritten = re.sub(r"^(?:I )?(?:worked on|helped with|assisted with|was involved in) ","Contributed to ",body,flags=re.I)
        rewritten = re.sub(r"^I (?="+ACTION+")","",rewritten,flags=re.I)
        for phrase, replacement in [("in order to","to"),("with the help of","using"),("a total of",""),("make use of","use")]:
            rewritten = re.sub(r"\b"+phrase+r"\b"+(" ?" if not replacement else ""),replacement,rewritten,flags=re.I)
        if rewritten != body:
            change(prefix+rewritten[:1].upper()+rewritten[1:],"Professional wording","Make the wording more concise without changing your contribution.")
        elif WEAK.search(body):
            notes.append("Describe your specific contribution using facts you can confirm.")
        if re.search(ACTION,body,re.I) and not re.search(METRIC,body,re.I):
            notes.append(MANUAL_OUTCOME)
        for i,value in enumerate(protected):
            after = after.replace("\ue000"+str(i)+"\ue001",value)
        if duplicate and after == line:
            notes.append("Duplicate line. Check whether it should be removed.")
            after = ""
        items.append(dict(before=line,after=after,notes=notes,categories=categories))
    return items


def review(text, *, seen=None):
    """Reach a stable suggestion before showing or applying it."""
    items = _pass(text, seen=seen)
    for item in items:
        visited = {item["before"]}
        for _ in range(3):
            value = item["after"]
            if not value or value == item["before"]:
                break
            step = _pass(value)[0]
            if step["after"] == value:
                break
            if step["after"] in visited or len(visited) >= 3:
                item.update(after=item["before"], categories=[], notes=["Check conflicting wording manually."])
                break
            visited.add(value)
            item["after"] = step["after"]
            for field in ("categories", "notes"):
                item[field] = list(dict.fromkeys(item[field] + step[field]))
        item["optional"] = not item["after"] or item["before"] == item["after"]
    return items


def recommendations(text):
    edits = [dict(change, line=n) for n,change in enumerate(review(text),1)
             if change["before"] != change["after"] or change["notes"]]
    edits.sort(key=lambda change: change["before"] == change["after"])
    return edits


def check_rows(rows):
    seen = set()
    for row in rows:
        items = review(row["text"], seen=seen)
        row["advice"] = list(dict.fromkeys(note for item in items for note in item["notes"] if note != MANUAL_OUTCOME))
        row["categories"] = list(dict.fromkeys(cat for item in items for cat in item["categories"]))
        row["suggested"] = "\n".join(item["after"] or item["before"] for item in items)

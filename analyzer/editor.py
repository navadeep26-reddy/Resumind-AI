import re
from .scoring import ACTION,METRIC

SPELLINGS = {"managment":"management","experiance":"experience","responsibile":"responsible",
             "developement":"development","recieved":"received","sucessfully":"successfully",
             "implimented":"implemented","proffesional":"professional","teh":"the",
             "acheived":"achieved","enviroment":"environment","programing":"programming"}
WEAK = re.compile(r"^(?:worked on|helped with|responsible for|involved in|did|assisted with)\b",re.I)


def review(text):
    seen = set()
    items = []
    for line in text.splitlines():
        key = " ".join(line.lower().split())
        notes = []
        after = line
        if len(key.split())>=3 and key in seen:
            notes.append("Duplicate line. Accept to remove it.")
            after = ""
        else:
            seen.add(key)
            for typo,word in SPELLINGS.items():
                after = re.sub(r"\b"+typo+r"\b",word,after,flags=re.I)
            if after != line:
                notes.append("Check spelling.")
            fixed = re.sub(r"\b(\w+)(?:\s+\1\b)+",r"\1",after,flags=re.I)
            if fixed != after:
                notes.append("Repeated word.")
            after = re.sub(r"\bI has\b","I have",fixed,flags=re.I)
            after = re.sub(r"\ban (?=[bcdfgjklmnpqrstvwxz]\w{2,}\b)","a ",after,flags=re.I)
            after = re.sub(r"\b([2-9]|\d{2,}) (year|month|week|project|client|user|team|report)\b",r"\1 \2s",after,flags=re.I)
            after = re.sub(r"\b(a|A) (?=(?:API|engineer|intern|analyst|application|opportunity|organization|interface)\b)",r"\1n ",after)
            if after!=fixed:
                notes.append("Check agreement or article.")
            prefix = re.match(r"^[\s•*-]*",after).group()
            body = after[len(prefix):]
            if WEAK.search(body):
                notes.append("Weak opening. Specify your contribution without overstating ownership.")
            rewritten = re.sub(r"^(?:I )?(?:worked on|helped with|assisted with|was involved in) ","Contributed to ",body,flags=re.I)
            rewritten = re.sub(r"^I (?="+ACTION+")","",rewritten,flags=re.I)
            rewritten = re.sub(r"\bin order to\b","to",rewritten,flags=re.I)
            if rewritten != body:
                after = prefix+rewritten[:1].upper()+rewritten[1:]
                notes.append("Tighter action wording.")
            if re.search(ACTION,body,re.I) and not re.search(METRIC,body,re.I):
                notes.append("Consider adding an outcome or scale if you can verify it.")
        items.append(dict(before=line,after=after,notes=notes))
    return items

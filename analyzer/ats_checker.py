import re


def check_ats(text, a, meta):
    checks = []

    def check(name, value, note, fix):
        state = {1: "Passed", 0.5: "Warning", 0: "Failed", None: "Unable to verify"}[value]
        checks.append(dict(name=name, status=state, value=value,
                           detail=note if value in (1, None) else fix))

    ocr = meta["ocr"]
    check("Machine-readable text", 0 if ocr and not meta["pages"] else
          (0 if ocr == meta["pages"] else .5) if ocr else 1,
          "Selectable text found.", f"OCR used on {ocr} page(s) or images. Export with selectable text.")
    n = len(a["headings"])
    check("Standard headings", 1 if n >= 4 else .5 if n else 0,
          f"{n} standard headings.", "Use standalone headings such as Education, Skills and Experience.")
    n = sum(a["contact"][key] for key in ("email", "phone"))
    check("Contact readability", n / 2, "Email and phone detected.", "Use a plain-text email address and phone number.")
    markers = set(re.findall(r"^\s*([-•*▪–])\s+", text, re.M))
    check("Bullet formatting", None if not markers else 1 if len(markers)==1 else .5,
          "Consistent bullet marker." if markers else "No reliable bullet markers.", "Use one bullet style throughout.")
    for name, value, target, tip in [
        ("Technical keywords", a["count"], 4, "Spell out role-relevant tools you have used."),
        ("Action verbs", a["actions"], 3, "Start contributions with precise verbs."),
        ("Measured impact", a["metrics"], 2, "Pair actions with verified outcomes or scope.")]:
        check(name, 1 if value >= target else .5 if value else 0, f"{value} detected.", f"{value} detected. {tip}")
    check("Word count", 1 if 300 <= a["words"] <= 800 else .5 if 150 <= a["words"] <= 1000 else 0,
          "Within 300–800 words.", "Keep the main content concise and relevant. Target 300–800 words.")
    formats = [r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\.? +(?:19|20)\d\d\b",
               r"\b\d{1,2}/(?:19|20)\d\d\b", r"\b(?:19|20)\d\d-\d\d\b"]
    dates = sum(bool(re.search(f, text, re.I)) for f in formats)
    check("Date formatting", .5 if dates > 1 else 1 if dates else None if re.search(r"\b20\d\d\b",text) else 0,
          "One month/year style." if dates else "Only year-level dates found.", "Use a consistent month and year for positions.")
    noise = len(re.findall(r"[^\w\s.,:;()@/+%#&'•–—-]", text)) / max(1, len(text))
    check("Special characters", 1 if noise < .03 else .5 if noise < .08 else 0,
          "Low symbol density.", "Replace decorative symbols with plain text.")
    check("Duplicate content", 1 if not a["duplicates"] else .5 if a["duplicates"]==1 else 0,
          "No repeated long lines.", f"Consolidate {a['duplicates']} repeated line(s).")
    check("PDF accessibility", None if meta["kind"] != "pdf" else int(not ocr),
          "Native PDF text available." if meta["kind"]=="pdf" else "No original PDF available for this check.",
          "Export directly from the editor with searchable text.")
    check("Parsing quality", .5 if meta["blank"] or "\ufffd" in text or a["words"] < 50 or ocr else 1,
          "No obvious extraction problems.", "Compare extracted text with the original, including page breaks and names.")
    for name, key in [("Tables", "tables"), ("Multiple columns", "columns")]:
        flag = meta[key]
        check(name, None if flag is None else .5 if flag else 1,
              "Layout could not be confirmed." if flag is None else "No such layout detected.",
              f"{name} may disrupt reading order. Use a single text column.")
    for c in checks:
        if meta["kind"]=="text" and c["name"] in ("Machine-readable text","Parsing quality"):
            c.update(value=None,status="Unable to verify",detail="Draft text only. Check the exported file separately.")
    values = [c["value"] for c in checks if c["value"] is not None]
    return dict(score=round(100*sum(values)/len(values)), checks=checks)

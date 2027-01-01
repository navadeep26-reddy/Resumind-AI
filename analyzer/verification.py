"""Validate serialized files through the same extraction path as a new upload."""
from base64 import b64encode
from collections import Counter
from difflib import SequenceMatcher
import re

from .editor import recommendations
from .ocr import OcrUnavailable
from .resume_parser import extract, ResumeError
from .scans import page_docx, scan_words
from .visual_review import export_review, inspect, pdf_view
from .word_preview import convert_word


def issues(text):
    """Count repeated occurrences independently, ignoring career and duplicate-line advice."""
    result = Counter()
    for edit in recommendations(text):
        if edit["optional"]:
            continue
        before, after = edit["before"], edit["after"]
        tokens = [re.findall(r"\w+|\s+|[^\w\s]", s) for s in (before, after)]
        if len(before) > 5000:
            result[before, after] += 1
            continue
        for tag, i, j, k, l in SequenceMatcher(None, *tokens).get_opcodes():
            if tag != "equal":
                result["".join(tokens[0][i:j]), "".join(tokens[1][k:l])] += 1
    return result


def compact(text):
    return " ".join(text.split())


def check_file(blob, kind, original, targets, spacing_targets=(), confirmed_targets=None):
    text, meta = extract(blob, kind)
    remaining = issues(text)
    normalized = compact(text)
    unspaced = "".join(text.split())
    missing = []
    for value, count in targets.items():
        haystack, needle = ((unspaced, "".join(value.split()))
                            if value in spacing_targets else (normalized, value))
        shortfall = count - haystack.count(needle)
        if shortfall > (confirmed_targets or {}).get(value, 0):
            missing.append(value)
    unresolved = original & remaining
    # Missing text is not proof that a correction succeeded.
    return dict(original=original.total(), resolved=None if missing else (original-unresolved).total(),
                remaining=remaining.total(), ocr=bool(meta["ocr"]),
                missing=missing, examples=[f"{a.strip() or 'Spacing'} → {b.strip() or 'remove'}"
                                            for a, b in list(remaining)[:5]])


def render_pair(data, kind, edits, resize, indent, want_pdf, retry_words=(), evidence=None):
    native = {k:v for k,v in edits.items() if not k.startswith("scan")}
    scans = {k:v for k,v in edits.items() if k.startswith("scan")}
    source = export_review(data, kind, native, resize, indent)
    if kind == "docx" and not want_pdf and not scans:
        return {"docx":source}
    pdf = convert_word(source) if kind == "docx" else source
    if scans:
        pdf = scan_words(pdf, scans, retry_words, evidence=evidence)
    word = source if kind == "docx" and not scans else page_docx(pdf)
    return {"pdf":pdf, "docx":word}


def retry_edits(blob, kind, accepted):
    # Never reuse old row numbers after PDF edits or Word reflow.
    rows = inspect(blob, kind)["rows"]
    counts = Counter(row["text"] for row in rows)
    return {str(i):accepted[row["text"]] for i,row in enumerate(rows)
            if row["text"] in accepted and counts[row["text"]] == 1
            and row.get("editable", True)}


def verify(data, kind, text, edits, resize, indent, want_pdf=True):
    if len(edits) > 1000 or not all(v.strip() for v in edits.values()):
        raise ResumeError("Choose up to 1,000 nonempty replacements.")
    original = issues(text)
    targets = Counter(compact(v) for v in edits.values())
    spacing_targets = set()
    accepted = {}
    scan_targets = {compact(v) for k,v in edits.items() if k.startswith("scan")}
    edited_text = []
    if edits:
        rows = inspect(data, kind)["rows"]
        counts = Counter(row["text"] for row in rows)
        for key, value in edits.items():
            if key.isdecimal() and int(key) < len(rows):
                before = rows[int(key)]["text"]
                edited_text.append(compact(before))
                if (compact(before) != compact(value) and
                        "".join(before.split()) == "".join(value.split())):
                    spacing_targets.add(compact(value))
                if counts[before] == 1 and issues(before) and not issues(value) and before != value:
                    accepted[before] = value
    # Another occurrence of the replacement elsewhere is not proof of an edit.
    original_text = compact(text)
    source_unspaced = "".join(text.split())
    for target in scan_targets:
        if target not in original_text and "".join(target.split()) in source_unspaced:
            spacing_targets.add(target)
    for target in targets:
        removed = sum(old.count(target) for old in edited_text)
        targets[target] += max(0, original_text.count(target) - removed)
    best = None
    seen = set()
    source, changes = data, edits
    retry_words = set()
    for attempt in range(1, 4):
        confirmed_targets = Counter()
        evidence = []
        try:
            files = render_pair(source, kind, changes, resize, indent, want_pdf,
                                retry_words, evidence)
        except (ResumeError, ValueError) as exc:
            if best:
                break
            # Retain the untouched layout when a requested change is unsafe.
            files = render_pair(data, kind, {}, [], [], want_pdf)
            warning = str(exc)
        else:
            warning = None
            for _, before, value, *_ in evidence:
                if (compact(before) != compact(value) and
                        "".join(before.split()) == "".join(value.split())):
                    # A verified spacing edit can be missing from OCR's new
                    # text layer even though scan_words applied it at its box.
                    confirmed_targets[compact(value)] += 1
        reports = {}
        for fmt, blob in files.items():
            try:
                reports[fmt] = check_file(blob, fmt, original, targets,
                                          spacing_targets, confirmed_targets)
            except (ResumeError, OcrUnavailable):
                reports[fmt] = dict(original=original.total(), resolved=None, remaining=None,
                                    missing=[], examples=[], error="Could not read this export. Check it manually.")
        cost = sum((r["remaining"] if r["remaining"] is not None else 60001)
                   + len(r["missing"]) for r in reports.values())
        if best and cost >= best[0]:
            break
        best = cost, files, reports, warning
        if not cost or warning or attempt == 3:
            break
        missing = {v for r in reports.values() for v in r["missing"]}
        if scan_targets:
            # Redraw only from the original scan, never stack replacement layers.
            if retry_words or not scan_targets.intersection(missing):
                break
            retry_words = scan_targets.intersection(missing)
            continue
        # Retry only confirmed residual errors in the editable source. Never
        # rewrite OCR guesses, adjacent content or a user's custom wording.
        accepted = {old:new for old,new in accepted.items() if compact(new) in missing}
        if not accepted or reports[kind]["remaining"] == 0:
            break
        source = files[kind]
        changes = retry_edits(source, kind, accepted)
        signature = tuple(sorted(changes.items()))
        if not changes or signature in seen:
            break
        seen.add(signature)
        resize, indent = [], []
    _, files, reports, warning = best
    return dict(files={k:b64encode(v).decode("ascii") for k,v in files.items()},
                pages=pdf_view(files["pdf"])["pages"] if "pdf" in files else [],
                reports=reports, attempts=attempt, warning=warning)

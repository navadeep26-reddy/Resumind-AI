# Changelog

## 5.3

- Reopen both exports and check their extracted text before offering downloads. Render the preview from the same PDF bytes.
- Use shared editing rules to catch errors exposed by earlier corrections, such as grammar mistakes hidden by extra spaces.
- Limit verification to three export passes and stop on no improvement. Disclose unresolved or unconfirmed changes separately from optional advice.
- Invalidate the previous upload when replacing a resume directly in Correction.
- Add round-trip, repeated-cycle and OCR regression tests. Chrome now reuploads both downloads for each of four input types.

## 5.2

- Resume Analysis hands the original file to a three-step correction screen with one-click fixes, manual editing and undo.
- Compare rendered pages and download corrected PDF or DOCX copies.
- English OCR reports word positions and confidence on image-only pages. Low-confidence words require review.
- Added Windows setup diagnostics, scan regression fixtures and Chrome workflow checks.

## 5.1

Introduced original-document review, safe PDF and Word edits, and session-based analysis handoff.

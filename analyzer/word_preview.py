"""Render DOCX files with the installed LibreOffice Writer, without changing the source."""
import os
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile


INSTALL_MESSAGE = (
    "Install LibreOffice to preview Word resumes in their original layout. "
    "On Windows, run: winget install --id TheDocumentFoundation.LibreOffice -e"
)


def find_libreoffice():
    candidates = []
    if os.name == "nt":
        for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
            root = os.environ.get(key)
            if root:
                folder = Path(root) / "LibreOffice" / "program"
                candidates.extend((folder / "soffice.com", folder / "soffice.exe"))
        candidates.extend(shutil.which(name) for name in ("soffice.com", "soffice.exe"))
    candidates.extend(shutil.which(name) for name in ("soffice", "libreoffice"))
    return next((str(path) for path in candidates if path and Path(path).is_file()), None)


def convert_word(data):
    try:
        with ZipFile(BytesIO(data)) as archive:
            if sum(info.file_size for info in archive.infolist()) > 80 * 1024 * 1024:
                raise ValueError("Document is too large to render.")
            if "word/document.xml" not in archive.namelist():
                raise ValueError("Choose a valid DOCX document.")
    except BadZipFile as exc:
        raise ValueError("Choose an unlocked, valid DOCX document.") from exc
    executable = find_libreoffice()
    if not executable:
        raise ValueError(INSTALL_MESSAGE)
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        source = folder / "resume.docx"
        source.write_bytes(data)
        try:
            subprocess.run(
                [executable, "-env:UserInstallation=" + (folder / "profile").as_uri(),
                 "--headless", "--convert-to", "pdf:writer_pdf_Export",
                 "--outdir", directory, str(source)],
                capture_output=True, timeout=45, check=True,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Word preview timed out. Try exporting the resume as PDF.") from exc
        except (OSError, subprocess.CalledProcessError) as exc:
            raise ValueError("LibreOffice could not convert this document. Try opening it in Writer and exporting as PDF.") from exc
        output = folder / "resume.pdf"
        if not output.is_file():
            raise ValueError("LibreOffice did not produce a PDF. Try exporting the resume as PDF.")
        result = output.read_bytes()
        if not result.startswith(b"%PDF-"):
            raise ValueError("LibreOffice returned an invalid PDF.")
        return result

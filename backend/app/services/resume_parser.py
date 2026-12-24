import re
from pathlib import Path

import docx
import pdfplumber

MIN_TEXT_CHARS = 100  # fewer characters than this means the file has no usable text
MAX_PDF_PAGES = 10  # a resume never needs more; this also bounds the work done per upload


class UnreadableResumeError(Exception):
    """The file could not be turned into usable text."""


def _normalize(raw: str) -> str:
    """Tidy spacing but keep line breaks, because section detection needs them."""
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in raw.replace("\r", "\n").split("\n")]
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _read_pdf(path: Path) -> str:
    with pdfplumber.open(path) as pdf:
        return "\n".join((page.extract_text() or "") for page in pdf.pages[:MAX_PDF_PAGES])


def _read_docx(path: Path) -> str:
    document = docx.Document(str(path))
    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:  # many resume templates are built from tables
        for row in table.rows:
            parts.append(" ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def extract_text(path) -> str:
    """Return the cleaned text of a .pdf or .docx file, or raise UnreadableResumeError."""
    path = Path(path)
    extension = path.suffix.lower()
    try:
        if extension == ".pdf":
            raw = _read_pdf(path)
        elif extension == ".docx":
            raw = _read_docx(path)
        else:
            raise UnreadableResumeError("Only PDF and DOCX files are supported")
    except UnreadableResumeError:
        raise
    except Exception as error:  # damaged, encrypted, or not really that file type
        raise UnreadableResumeError(
            "The file could not be read. It may be damaged or password-protected."
        ) from error

    text = _normalize(raw)
    if len(text) < MIN_TEXT_CHARS:
        raise UnreadableResumeError(
            "Not enough text could be extracted. If your resume is a scanned image, "
            "upload a version saved directly from a word processor."
        )
    return text
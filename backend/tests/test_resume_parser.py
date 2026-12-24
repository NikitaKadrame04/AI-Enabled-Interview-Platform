import pytest

from app.services.resume_parser import UnreadableResumeError, extract_text
from tests.helpers import SAMPLE_LINES, make_docx, make_pdf


def test_extract_text_from_pdf(tmp_path):
    path = tmp_path / "resume.pdf"
    path.write_bytes(make_pdf(SAMPLE_LINES))
    text = extract_text(path)
    assert "Python" in text
    assert "\nEducation\n" in text


def test_extract_text_from_docx_including_tables(tmp_path):
    path = tmp_path / "resume.docx"
    path.write_bytes(make_docx(SAMPLE_LINES, table_rows=[["Certification", "AWS Cloud Practitioner"]]))
    text = extract_text(path)
    assert "Interview analysis platform" in text
    assert "AWS Cloud Practitioner" in text


def test_pdf_without_text_is_unreadable(tmp_path):
    path = tmp_path / "scan.pdf"
    path.write_bytes(make_pdf([]))
    with pytest.raises(UnreadableResumeError):
        extract_text(path)


def test_damaged_file_is_unreadable(tmp_path):
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"this is not a real pdf file")
    with pytest.raises(UnreadableResumeError):
        extract_text(path)
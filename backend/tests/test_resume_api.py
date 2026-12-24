import re

from app.config import get_settings
from tests.helpers import SAMPLE_LINES, make_docx, make_pdf


def upload(client, headers, name="resume.pdf", data=None, content_type="application/pdf"):
    if data is None:
        data = make_pdf(SAMPLE_LINES)
    return client.post(
        "/resume/upload", files={"file": (name, data, content_type)}, headers=headers
    )


def stored_files():
    folder = get_settings().upload_dir / "resumes"
    return list(folder.glob("*")) if folder.exists() else []


def test_upload_requires_login(client):
    assert upload(client, headers={}).status_code == 401


def test_upload_pdf_returns_extracted_data(client, make_headers):
    response = upload(client, make_headers())
    assert response.status_code == 201
    body = response.json()
    assert body["original_name"] == "resume.pdf"
    for skill in ["python", "sql", "pandas", "power bi", "machine learning",
                  "javascript", "c++", "communication", "fastapi", "react"]:
        assert skill in body["skills"]
    assert "java" not in body["skills"]
    assert body["experience_years"] == 2
    assert body["sections"] == ["summary", "skills", "education", "projects"]
    assert body["text_length"] > 100
    assert "raw_text" not in body

    files = stored_files()
    assert len(files) == 1
    assert re.fullmatch(r"[0-9a-f]{32}\.pdf", files[0].name)  # random name, not "resume.pdf"


def test_upload_docx(client, make_headers):
    docx_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    response = upload(client, make_headers(), "cv.docx", make_docx(SAMPLE_LINES), docx_type)
    assert response.status_code == 201
    assert "python" in response.json()["skills"]


def test_wrong_extension_is_rejected(client, make_headers):
    response = upload(client, make_headers(), "resume.txt", b"x" * 500, "text/plain")
    assert response.status_code == 415
    assert stored_files() == []


def test_renamed_executable_is_rejected(client, make_headers):
    response = upload(client, make_headers(), "resume.pdf", b"MZ" + b"\x00" * 500)
    assert response.status_code == 415
    assert stored_files() == []


def test_file_over_5_mb_is_rejected(client, make_headers):
    big = b"%PDF-" + b"0" * (5 * 1024 * 1024)
    response = upload(client, make_headers(), "resume.pdf", big)
    assert response.status_code == 413
    assert stored_files() == []


def test_image_only_pdf_is_rejected_and_not_kept(client, make_headers):
    response = upload(client, make_headers(), "scan.pdf", make_pdf([]))
    assert response.status_code == 422
    assert "scanned image" in response.json()["detail"]
    assert stored_files() == []


def test_empty_file_is_rejected(client, make_headers):
    assert upload(client, make_headers(), "resume.pdf", b"").status_code == 400


def test_list_and_get_own_resumes(client, make_headers):
    headers = make_headers()
    first = upload(client, headers, "first.pdf").json()
    second = upload(client, headers, "second.pdf").json()

    listing = client.get("/resume", headers=headers).json()
    assert [item["id"] for item in listing] == [second["id"], first["id"]]  # newest first
    assert listing[0]["skill_count"] == len(second["skills"])

    detail = client.get(f"/resume/{first['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["original_name"] == "first.pdf"


def test_other_users_cannot_see_or_delete_a_resume(client, make_headers):
    owner = make_headers("a@example.com", "Asha Rao")
    other = make_headers("b@example.com", "Bela Shah")
    resume_id = upload(client, owner).json()["id"]

    assert client.get(f"/resume/{resume_id}", headers=other).status_code == 404
    assert client.delete(f"/resume/{resume_id}", headers=other).status_code == 404
    assert client.get("/resume", headers=other).json() == []
    assert client.get(f"/resume/{resume_id}", headers=owner).status_code == 200


def test_delete_removes_the_row_and_the_file(client, make_headers):
    headers = make_headers()
    resume_id = upload(client, headers).json()["id"]
    assert len(stored_files()) == 1

    assert client.delete(f"/resume/{resume_id}", headers=headers).status_code == 204
    assert client.get(f"/resume/{resume_id}", headers=headers).status_code == 404
    assert stored_files() == []


def test_a_user_can_keep_five_resumes(client, make_headers):
    headers = make_headers()
    for number in range(5):
        assert upload(client, headers, f"r{number}.pdf").status_code == 201
    assert upload(client, headers, "r6.pdf").status_code == 409
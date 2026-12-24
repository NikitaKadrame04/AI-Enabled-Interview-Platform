def body(**overrides):
    data = {
        "full_name": "Asha Rao",
        "target_role": "Data Analyst",
        "experience_level": "fresher",
        "preferred_interview_type": "technical",
    }
    data.update(overrides)
    return data


def test_profile_requires_login(client):
    assert client.get("/profile/me").status_code == 401
    assert client.put("/profile/me", json=body()).status_code == 401


def test_new_profile_is_empty(client, make_headers):
    response = client.get("/profile/me", headers=make_headers())
    assert response.status_code == 200
    assert response.json() == {
        "full_name": "Asha Rao",
        "email": "asha@example.com",
        "target_role": None,
        "experience_level": None,
        "preferred_interview_type": None,
    }


def test_update_and_read_back(client, make_headers):
    headers = make_headers()
    assert client.put("/profile/me", json=body(), headers=headers).status_code == 200
    saved = client.get("/profile/me", headers=headers).json()
    assert saved["target_role"] == "Data Analyst"
    assert saved["experience_level"] == "fresher"
    assert saved["preferred_interview_type"] == "technical"


def test_update_changes_the_account_name(client, make_headers):
    headers = make_headers()
    client.put("/profile/me", json=body(full_name="  Asha   R.  Rao "), headers=headers)
    assert client.get("/auth/me", headers=headers).json()["full_name"] == "Asha R. Rao"


def test_invalid_experience_level_is_rejected(client, make_headers):
    response = client.put(
        "/profile/me", json=body(experience_level="expert"), headers=make_headers()
    )
    assert response.status_code == 422


def test_invalid_interview_type_is_rejected(client, make_headers):
    response = client.put(
        "/profile/me", json=body(preferred_interview_type="coding"), headers=make_headers()
    )
    assert response.status_code == 422


def test_role_is_trimmed_and_length_limited(client, make_headers):
    headers = make_headers()
    blank = client.put("/profile/me", json=body(target_role="   "), headers=headers)
    assert blank.status_code == 200
    assert blank.json()["target_role"] is None
    too_long = client.put("/profile/me", json=body(target_role="a" * 101), headers=headers)
    assert too_long.status_code == 422


def test_users_only_see_their_own_profile(client, make_headers):
    headers_a = make_headers("a@example.com", "Asha Rao")
    headers_b = make_headers("b@example.com", "Bela Shah")
    client.put("/profile/me", json=body(), headers=headers_a)

    profile_b = client.get("/profile/me", headers=headers_b).json()
    assert profile_b["email"] == "b@example.com"
    assert profile_b["target_role"] is None
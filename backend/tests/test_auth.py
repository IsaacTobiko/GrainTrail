from app.config import settings

PHONE = "+254712345601"


def start_and_verify(client, phone, code="123456"):
    client.post("/auth/start", json={"phone": phone})
    return client.post("/auth/verify-otp", json={"phone": phone, "code": code})


def finish_signup(client, token):
    return client.post(
        "/auth/complete-signup",
        json={"signup_token": token, "first_name": "A", "last_name": "B", "role": "broker"},
    )


def login_cookie_header(client):
    token = start_and_verify(client, PHONE).json()["signup_token"]
    finish_signup(client, token)
    return start_and_verify(client, PHONE).headers["set-cookie"].lower()


def test_new_number_gets_a_signup_token(client):
    res = start_and_verify(client, PHONE)
    assert res.status_code == 200
    assert res.json()["status"] == "new_user"
    assert res.json()["signup_token"]
    assert "set-cookie" not in res.headers


def test_start_gives_the_same_answer_for_any_number(register, client):
    register(PHONE, "broker")
    known = client.post("/auth/start", json={"phone": PHONE})
    unknown = client.post("/auth/start", json={"phone": "+254712345699"})
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()


def test_bad_phone_is_rejected(client):
    for phone in ["0712345678", "+254955367456", "+25471234567"]:
        assert client.post("/auth/start", json={"phone": phone}).status_code == 422


def test_wrong_code_is_rejected(client):
    assert start_and_verify(client, PHONE, "000000").status_code == 400


def test_five_wrong_codes_kill_the_code(client):
    client.post("/auth/start", json={"phone": PHONE})
    for _ in range(5):
        client.post("/auth/verify-otp", json={"phone": PHONE, "code": "000000"})
    res = client.post("/auth/verify-otp", json={"phone": PHONE, "code": "123456"})
    assert res.status_code == 400


def test_code_requests_are_limited_per_number(client):
    for _ in range(3):
        assert client.post("/auth/start", json={"phone": PHONE}).status_code == 200
    assert client.post("/auth/start", json={"phone": PHONE}).status_code == 429


def test_complete_signup_needs_a_valid_token(client):
    assert finish_signup(client, "bad").status_code == 401


def test_signup_token_cannot_be_used_to_log_in(client):
    token = start_and_verify(client, PHONE).json()["signup_token"]
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_registering_does_not_log_the_user_in(client):
    token = start_and_verify(client, PHONE).json()["signup_token"]
    assert finish_signup(client, token).status_code == 201
    assert client.get("/auth/me").status_code == 401


def test_existing_number_gets_logged_in(register, client):
    register(PHONE, "broker")
    res = start_and_verify(client, PHONE)
    assert res.json() == {"status": "logged_in", "signup_token": None}
    assert "access_token=" in res.headers["set-cookie"]


def test_me_rejects_a_bad_token(client):
    res = client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert res.status_code == 401


def test_me_rejects_a_missing_cookie(client):
    assert client.get("/auth/me").status_code == 401


def test_me_returns_the_user(register):
    broker = register(PHONE, "broker")
    res = broker.get("/auth/me")
    assert res.status_code == 200
    assert res.json()["role"] == "broker"


def test_logout_clears_the_cookie(register):
    broker = register(PHONE, "broker")
    assert broker.get("/auth/me").status_code == 200
    broker.post("/auth/logout")
    assert broker.get("/auth/me").status_code == 401


def test_cookie_is_not_secure_by_default(client):
    assert "secure" not in login_cookie_header(client)


def test_cookie_is_secure_when_the_setting_is_on(client, monkeypatch):
    monkeypatch.setattr(settings, "cookie_secure", True)
    assert "secure" in login_cookie_header(client)
from app.config import settings
BROKER = "+254712345601"


def test_signup_and_verify_returns_token(client):
    res = client.post("/auth/signup", json={"first_name": "A", "last_name": "B", "phone": BROKER, "role": "broker"})
    assert res.status_code == 201
    res = client.post("/auth/verify-otp", json={"phone": BROKER, "code": "123456"})
    assert res.status_code == 200
    assert "access_token" in res.json()


def test_bad_phone_is_rejected(client):
    for phone in ["0712345678", "+254955367456", "+25471234567"]:
        res = client.post("/auth/signup", json={"first_name": "A", "last_name": "B", "phone": phone, "role": "broker"})
        assert res.status_code == 422


def test_wrong_code_is_rejected(client):
    client.post("/auth/signup", json={"first_name": "A", "last_name": "B", "phone": BROKER, "role": "broker"})
    res = client.post("/auth/verify-otp", json={"phone": BROKER, "code": "000000"})
    assert res.status_code == 400


def test_five_wrong_codes_kill_the_code(client):
    client.post("/auth/signup", json={"first_name": "A", "last_name": "B", "phone": BROKER, "role": "broker"})
    for _ in range(5):
        client.post("/auth/verify-otp", json={"phone": BROKER, "code": "000000"})
    res = client.post("/auth/verify-otp", json={"phone": BROKER, "code": "123456"})
    assert res.status_code == 400


def test_login_for_unknown_number_returns_404(client):
    res = client.post("/auth/login", json={"phone": BROKER})
    assert res.status_code == 404


def test_code_requests_are_rate_limited(client):
    client.post("/auth/signup", json={"first_name": "A", "last_name": "B", "phone": BROKER, "role": "broker"})
    assert client.post("/auth/login", json={"phone": BROKER}).status_code == 200
    assert client.post("/auth/login", json={"phone": BROKER}).status_code == 200
    assert client.post("/auth/login", json={"phone": BROKER}).status_code == 429


def test_me_rejects_a_bad_token(client):
    res = client.get("/auth/me", headers={"Authorization": "Bearer not-a-token"})
    assert res.status_code == 401


def test_me_rejects_a_missing_cookie(client):
    assert client.get("/auth/me").status_code == 401


def test_me_returns_the_user(register):
    broker = register(BROKER, "broker")
    res = broker.get("/auth/me")
    assert res.status_code == 200
    assert res.json()["role"] == "broker"


def test_logout_clears_the_cookie(register):
    broker = register(BROKER, "broker")
    assert broker.get("/auth/me").status_code == 200
    broker.post("/auth/logout")
    assert broker.get("/auth/me").status_code == 401

def test_cookie_is_not_secure_by_default(client):
    client.post("/auth/signup", json={"first_name": "A", "last_name": "B", "phone": BROKER, "role": "broker"})
    res = client.post("/auth/verify-otp", json={"phone": BROKER, "code": "123456"})
    assert "secure" not in res.headers["set-cookie"].lower()


def test_cookie_is_secure_when_the_setting_is_on(client, monkeypatch):
    monkeypatch.setattr(settings, "cookie_secure", True)
    client.post("/auth/signup", json={"first_name": "A", "last_name": "B", "phone": BROKER, "role": "broker"})
    res = client.post("/auth/verify-otp", json={"phone": BROKER, "code": "123456"})
    assert "secure" in res.headers["set-cookie"].lower()
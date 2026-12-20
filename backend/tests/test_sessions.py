
PHONE = "+254712345601"


def test_old_codes_die_when_a_new_one_is_made(client, monkeypatch):
    codes = iter(["111111", "222222"])
    monkeypatch.setattr("app.routers.auth.generate_code", lambda: next(codes))

    client.post("/auth/start", json={"phone": PHONE})
    client.post("/auth/start", json={"phone": PHONE})

    new = client.post(
        "/auth/verify-otp",
        json={"phone": PHONE, "code": "222222"},
    )
    assert new.status_code == 200

    old = client.post(
        "/auth/verify-otp",
        json={"phone": PHONE, "code": "111111"},
    )
    assert old.status_code == 400


def test_logout_cancels_the_token(register, client):
    broker = register(PHONE, "broker")
    token = broker.cookies.get("access_token")
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/auth/me", headers=headers).status_code == 200

    broker.post("/auth/logout")

    assert client.get("/auth/me", headers=headers).status_code == 401


def test_login_works_again_after_logout(register):
    broker = register(PHONE, "broker")

    broker.post("/auth/logout")
    broker.post("/auth/start", json={"phone": PHONE})
    broker.post(
        "/auth/verify-otp",
        json={"phone": PHONE, "code": "123456"},
    )

    assert broker.get("/auth/me").status_code == 200

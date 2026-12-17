
from app.config import settings
from fastapi import FastAPI
from fastapi.testclient import TestClient

BROKER = "+254712345601"
SQLI = "x'); DROP TABLE loads;--"
XSS = "<script>alert(1)</script>"


def make_agreed_deal(user):
    deal = user.post("/deals", json={"maize_type": "white", "quantity_bags": 100, "price_per_bag": 4200}).json()
    user.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"})
    return deal


def test_maize_type_only_allows_known_values(register):
    broker = register(BROKER, "broker")
    for bad in [SQLI, XSS, "red"]:
        res = broker.post("/deals", json={"maize_type": bad, "quantity_bags": 10, "price_per_bag": 100})
        assert res.status_code == 422


def test_plate_number_rejects_odd_characters(register):
    broker = register(BROKER, "broker")
    deal = make_agreed_deal(broker)
    for bad in [SQLI, XSS]:
        res = broker.post(f"/deals/{deal['id']}/loads", json={"plate_number": bad, "bags": 10})
        assert res.status_code == 422


def test_sql_text_is_stored_as_plain_text(register):
    broker = register(BROKER, "broker")
    deal = make_agreed_deal(broker)
    load = broker.post(f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 10}).json()
    res = broker.patch(f"/loads/{load['id']}/status", json={"status": "stopped", "reason": SQLI})
    assert res.status_code == 200
    assert res.json()["stop_reason"] == SQLI
    assert broker.get(f"/deals/{deal['id']}/loads").status_code == 200


def test_stop_reason_rejects_angle_brackets(register):
    broker = register(BROKER, "broker")
    deal = make_agreed_deal(broker)
    load = broker.post(f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 10}).json()
    res = broker.patch(f"/loads/{load['id']}/status", json={"status": "stopped", "reason": XSS})
    assert res.status_code == 422


def test_names_reject_angle_brackets(client):
    client.post("/auth/start", json={"phone": BROKER})
    token = client.post("/auth/verify-otp", json={"phone": BROKER, "code": "123456"}).json()["signup_token"]
    res = client.post("/auth/complete-signup", json={"signup_token": token, "first_name": XSS, "last_name": "B", "role": "broker"})
    assert res.status_code == 422


def test_responses_have_security_headers(client):
    res = client.get("/health")
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["cache-control"] == "no-store"


def test_html_entities_are_stored_as_plain_text(client):
    client.post("/auth/start", json={"phone": BROKER})
    token = client.post(
        "/auth/verify-otp", json={"phone": BROKER, "code": "123456"}
    ).json()["signup_token"]
    client.post(
        "/auth/complete-signup",
        json={
            "signup_token": token,
            "first_name": "&lt;b&gt;Bob",
            "last_name": "B",
            "role": "broker",
        },
    )
    client.post("/auth/start", json={"phone": BROKER})
    client.post("/auth/verify-otp", json={"phone": BROKER, "code": "123456"})
    assert client.get("/auth/me").json()["first_name"] == "&lt;b&gt;Bob"


def test_errors_are_json_not_html(client):
    res = client.get("/does-not-exist")
    assert res.status_code == 404
    assert res.headers["content-type"].startswith("application/json")


def test_code_is_not_logged_when_the_setting_is_off(client, monkeypatch, capsys):
    monkeypatch.setattr(settings, "show_otp_in_logs", False)
    client.post("/auth/start", json={"phone": BROKER})
    assert "123456" not in capsys.readouterr().out


def test_code_is_logged_when_the_setting_is_on(client, monkeypatch, capsys):
    monkeypatch.setattr(settings, "show_otp_in_logs", True)
    client.post("/auth/start", json={"phone": BROKER})
    assert "123456" in capsys.readouterr().out
    
def test_big_request_is_rejected(client):
    res = client.post("/auth/start", json={"phone": "+254712345601", "junk": "x" * 20_000})
    assert res.status_code == 413

def test_docs_can_be_turned_off():
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    assert TestClient(app).get("/docs").status_code == 404
    assert TestClient(app).get("/openapi.json").status_code == 404
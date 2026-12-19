import logging

BROKER = "+254712345601"


def test_wrong_code_is_logged_without_the_number_or_code(client, caplog):
    with caplog.at_level(logging.WARNING, logger="graintrail.security"):
        client.post("/auth/start", json={"phone": BROKER})
        client.post("/auth/verify-otp", json={"phone": BROKER, "code": "000000"})
    text = caplog.text
    assert "otp_wrong_code" in text
    assert "+25471****01" in text
    assert BROKER not in text
    assert "000000" not in text


def test_failed_auth_is_logged(client, caplog):
    with caplog.at_level(logging.WARNING, logger="graintrail.security"):
        client.get("/deals")
    assert "auth_failed" in caplog.text


def test_lockout_is_logged(client, caplog):
    client.post("/auth/start", json={"phone": BROKER})
    with caplog.at_level(logging.WARNING, logger="graintrail.security"):
        for _ in range(5):
            client.post("/auth/verify-otp", json={"phone": BROKER, "code": "000000"})
    assert "otp_locked" in caplog.text
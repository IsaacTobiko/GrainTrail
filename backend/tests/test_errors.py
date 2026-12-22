import logging

from app.main import app


def test_unhandled_errors_are_hidden(client, caplog):
    def boom():
        raise RuntimeError("secret detail 123456")

    app.add_api_route("/boom-test", boom)
    with caplog.at_level(logging.ERROR, logger="graintrail.security"):
        res = client.get("/boom-test")
    assert res.status_code == 500
    assert res.json()["detail"] == "Something went wrong"
    assert "secret detail" not in res.text
    assert "secret detail" not in caplog.text
    assert res.json()["error_id"] in caplog.text
    assert res.headers["x-content-type-options"] == "nosniff"


def test_validation_errors_do_not_echo_input(client):
    res = client.post(
        "/auth/verify-otp", json={"phone": "+254712345601", "code": "SECRETVALUE"}
    )
    assert res.status_code == 422
    assert "SECRETVALUE" not in res.text


def test_unknown_route_is_plain_json(client):
    res = client.get("/no-such-route")
    assert res.status_code == 404
    assert res.json() == {"detail": "Not Found"}
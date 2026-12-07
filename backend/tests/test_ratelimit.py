def test_login_is_limited_per_ip(client):
    for i in range(10):
        res = client.post("/auth/login", json={"phone": f"+2547{i:08d}"})
        assert res.status_code == 404
    res = client.post("/auth/login", json={"phone": "+254700000099"})
    assert res.status_code == 429
def test_start_is_limited_per_ip(client):
    for i in range(10):
        res = client.post("/auth/start", json={"phone": f"+2547{i:08d}"})
        assert res.status_code == 200
    res = client.post("/auth/start", json={"phone": "+254700000099"})
    assert res.status_code == 429
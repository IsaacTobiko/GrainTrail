def test_start_is_limited_per_ip(client):
    for i in range(10):
        res = client.post("/auth/start", json={"phone": f"+2547{i:08d}"})
        assert res.status_code == 200
    res = client.post("/auth/start", json={"phone": "+254700000099"})
    assert res.status_code == 429
    
def test_party_lookup_is_limited(register):
    broker = register("+254712345601", "broker")
    deal = broker.post(
        "/deals", json={"maize_type": "white", "quantity_bags": 10, "price_per_bag": 100}
    ).json()
    url = f"/deals/{deal['id']}/parties"
    body = {"party": "seller", "phone": "+254712345699"}
    for _ in range(20):
        assert broker.post(url, json=body).status_code == 404
    assert broker.post(url, json=body).status_code == 429
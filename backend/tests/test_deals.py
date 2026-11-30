BROKER = "+254712345601"
BUYER = "+254712345602"
DRIVER = "+254744444401"
DEAL = {"maize_type": "white", "quantity_bags": 100, "price_per_bag": 4200}


def make_deal(client, headers):
    return client.post("/deals", json=DEAL, headers=headers).json()


def agree(client, headers, deal_id):
    client.patch(f"/deals/{deal_id}/status", json={"status": "agreed"}, headers=headers)


def test_broker_can_create_a_deal(client, register):
    headers = register(BROKER, "broker")
    res = client.post("/deals", json=DEAL, headers=headers)
    assert res.status_code == 201
    assert res.json()["status"] == "negotiating"


def test_non_broker_cannot_create_a_deal(client, register):
    headers = register(BUYER, "buyer")
    res = client.post("/deals", json=DEAL, headers=headers)
    assert res.status_code == 403


def test_users_only_see_their_own_deals(client, register):
    broker = register(BROKER, "broker")
    buyer = register(BUYER, "buyer")
    make_deal(client, broker)
    assert len(client.get("/deals", headers=broker).json()) == 1
    assert client.get("/deals", headers=buyer).json() == []


def test_deal_stages_cannot_be_skipped(client, register):
    headers = register(BROKER, "broker")
    deal = make_deal(client, headers)
    res = client.patch(f"/deals/{deal['id']}/status", json={"status": "paid"}, headers=headers)
    assert res.status_code == 400
    res = client.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"}, headers=headers)
    assert res.status_code == 200


def test_loads_need_an_agreed_deal(client, register):
    headers = register(BROKER, "broker")
    deal = make_deal(client, headers)
    res = client.post(f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40}, headers=headers)
    assert res.status_code == 400


def test_loads_cannot_exceed_the_deal_bags(client, register):
    headers = register(BROKER, "broker")
    deal = make_deal(client, headers)
    agree(client, headers, deal["id"])
    url = f"/deals/{deal['id']}/loads"
    assert client.post(url, json={"plate_number": "KDA 123A", "bags": 70}, headers=headers).status_code == 201
    assert client.post(url, json={"plate_number": "KDB 456B", "bags": 40}, headers=headers).status_code == 400


def test_stopping_a_load_needs_a_reason(client, register):
    headers = register(BROKER, "broker")
    deal = make_deal(client, headers)
    agree(client, headers, deal["id"])
    load = client.post(f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40}, headers=headers).json()
    url = f"/loads/{load['id']}/status"
    assert client.patch(url, json={"status": "stopped"}, headers=headers).status_code == 400
    res = client.patch(url, json={"status": "stopped", "reason": "Moisture too high", "cost": 4000}, headers=headers)
    assert res.status_code == 200
    assert res.json()["stop_reason"] == "Moisture too high"


def test_transporter_can_only_make_their_own_moves(client, register):
    broker = register(BROKER, "broker")
    driver = register(DRIVER, "transporter")
    deal = make_deal(client, broker)
    agree(client, broker, deal["id"])
    load = client.post(f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40, "transporter_phone": DRIVER}, headers=broker).json()
    url = f"/loads/{load['id']}/status"
    assert client.patch(url, json={"status": "loading"}, headers=driver).status_code == 403
    for step in ["loading", "weighed", "cleared"]:
        assert client.patch(url, json={"status": step}, headers=broker).status_code == 200
    assert client.patch(url, json={"status": "in_transit"}, headers=driver).status_code == 200
    assert len(client.get("/loads/mine", headers=driver).json()) == 1
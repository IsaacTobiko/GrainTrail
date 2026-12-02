BROKER = "+254712345601"
BUYER = "+254712345602"
DRIVER = "+254744444401"
DEAL = {"maize_type": "white", "quantity_bags": 100, "price_per_bag": 4200}


def make_deal(user):
    return user.post("/deals", json=DEAL).json()


def agree(user, deal_id):
    user.patch(f"/deals/{deal_id}/status", json={"status": "agreed"})


def test_broker_can_create_a_deal(register):
    broker = register(BROKER, "broker")
    res = broker.post("/deals", json=DEAL)
    assert res.status_code == 201
    assert res.json()["status"] == "negotiating"


def test_non_broker_cannot_create_a_deal(register):
    buyer = register(BUYER, "buyer")
    assert buyer.post("/deals", json=DEAL).status_code == 403


def test_users_only_see_their_own_deals(register):
    broker = register(BROKER, "broker")
    buyer = register(BUYER, "buyer")
    make_deal(broker)
    assert len(broker.get("/deals").json()) == 1
    assert buyer.get("/deals").json() == []


def test_deal_stages_cannot_be_skipped(register):
    broker = register(BROKER, "broker")
    deal = make_deal(broker)
    assert broker.patch(f"/deals/{deal['id']}/status", json={"status": "paid"}).status_code == 400
    assert broker.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"}).status_code == 200


def test_loads_need_an_agreed_deal(register):
    broker = register(BROKER, "broker")
    deal = make_deal(broker)
    res = broker.post(f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40})
    assert res.status_code == 400


def test_loads_cannot_exceed_the_deal_bags(register):
    broker = register(BROKER, "broker")
    deal = make_deal(broker)
    agree(broker, deal["id"])
    url = f"/deals/{deal['id']}/loads"
    assert broker.post(url, json={"plate_number": "KDA 123A", "bags": 70}).status_code == 201
    assert broker.post(url, json={"plate_number": "KDB 456B", "bags": 40}).status_code == 400


def test_stopping_a_load_needs_a_reason(register):
    broker = register(BROKER, "broker")
    deal = make_deal(broker)
    agree(broker, deal["id"])
    load = broker.post(f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40}).json()
    url = f"/loads/{load['id']}/status"
    assert broker.patch(url, json={"status": "stopped"}).status_code == 400
    res = broker.patch(url, json={"status": "stopped", "reason": "Moisture too high", "cost": 4000})
    assert res.status_code == 200
    assert res.json()["stop_reason"] == "Moisture too high"


def test_transporter_can_only_make_their_own_moves(register):
    broker = register(BROKER, "broker")
    driver = register(DRIVER, "transporter")
    deal = make_deal(broker)
    agree(broker, deal["id"])
    load = broker.post(
        f"/deals/{deal['id']}/loads",
        json={"plate_number": "KDA 123A", "bags": 40, "transporter_phone": DRIVER},
    ).json()
    url = f"/loads/{load['id']}/status"
    assert driver.patch(url, json={"status": "loading"}).status_code == 403
    for step in ["loading", "weighed", "cleared"]:
        assert broker.patch(url, json={"status": step}).status_code == 200
    assert driver.patch(url, json={"status": "in_transit"}).status_code == 200
    assert len(driver.get("/loads/mine").json()) == 1
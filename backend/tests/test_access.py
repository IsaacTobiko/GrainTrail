BROKER_A = "+254712345601"
BROKER_B = "+254712345602"
BUYER = "+254712345603"
DRIVER = "+254744444401"
OTHER_DRIVER = "+254744444402"
DEAL = {"maize_type": "white", "quantity_bags": 100, "price_per_bag": 4200}
FAKE = "00000000-0000-0000-0000-000000000000"


def setup(register):
    broker = register(BROKER_A, "broker")
    driver = register(DRIVER, "transporter")
    deal = broker.post("/deals", json=DEAL).json()
    broker.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"})
    load = broker.post(
        f"/deals/{deal['id']}/loads",
        json={"plate_number": "KDA 123A", "bags": 10, "transporter_phone": DRIVER},
    ).json()
    return broker, driver, deal, load


def test_stranger_broker_cannot_touch_a_deal(register):
    broker, driver, deal, load = setup(register)
    stranger = register(BROKER_B, "broker")
    base = f"/deals/{deal['id']}"
    assert stranger.get(base).status_code == 404
    assert stranger.patch(f"{base}/status", json={"status": "cancelled"}).status_code == 404
    assert stranger.post(f"{base}/parties", json={"party": "buyer", "phone": BUYER}).status_code == 404
    assert stranger.post(f"{base}/loads", json={"plate_number": "KDB 456B", "bags": 5}).status_code == 404
    assert stranger.get(f"{base}/loads").status_code == 404
    assert stranger.get(f"{base}/history").status_code == 404
    assert stranger.get("/deals").json() == []


def test_stranger_cannot_touch_a_load(register):
    broker, driver, deal, load = setup(register)
    stranger = register(BROKER_B, "broker")
    other = register(OTHER_DRIVER, "transporter")
    url = f"/loads/{load['id']}/status"
    assert stranger.patch(url, json={"status": "loading"}).status_code == 404
    assert other.patch(url, json={"status": "in_transit"}).status_code == 404
    assert other.get("/loads/mine").json() == []


def test_attached_buyer_is_read_only(register):
    broker, driver, deal, load = setup(register)
    buyer = register(BUYER, "buyer")
    broker.post(f"/deals/{deal['id']}/parties", json={"party": "buyer", "phone": BUYER})
    base = f"/deals/{deal['id']}"
    assert buyer.get(base).status_code == 200
    assert buyer.get(f"{base}/loads").status_code == 200
    assert buyer.patch(f"{base}/status", json={"status": "in_transit"}).status_code == 403
    assert buyer.post(f"{base}/parties", json={"party": "seller", "phone": BUYER}).status_code == 403
    assert buyer.post(f"{base}/loads", json={"plate_number": "KDB 456B", "bags": 5}).status_code == 403
    assert buyer.get(f"{base}/history").status_code == 403
    assert buyer.patch(f"/loads/{load['id']}/status", json={"status": "loading"}).status_code == 404


def test_driver_cannot_read_the_deal(register):
    broker, driver, deal, load = setup(register)
    assert driver.get(f"/deals/{deal['id']}").status_code == 404
    assert driver.get("/deals").json() == []
    assert driver.post("/deals", json=DEAL).status_code == 403


def test_only_transporters_have_assigned_loads(register):
    broker, driver, deal, load = setup(register)
    assert broker.get("/loads/mine").status_code == 403


def test_every_route_needs_a_login(client):
    calls = [
        ("GET", "/auth/me"),
        ("GET", "/deals"),
        ("POST", "/deals"),
        ("GET", f"/deals/{FAKE}"),
        ("PATCH", f"/deals/{FAKE}/status"),
        ("POST", f"/deals/{FAKE}/parties"),
        ("GET", f"/deals/{FAKE}/history"),
        ("POST", f"/deals/{FAKE}/loads"),
        ("GET", f"/deals/{FAKE}/loads"),
        ("GET", "/loads/mine"),
        ("PATCH", f"/loads/{FAKE}/status"),
    ]
    for method, path in calls:
        res = client.request(method, path, json={})
        assert res.status_code == 401, f"{method} {path} gave {res.status_code}"
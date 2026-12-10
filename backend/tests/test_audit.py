BROKER = "+254712345601"
BUYER = "+254712345602"
DEAL = {"maize_type": "white", "quantity_bags": 100, "price_per_bag": 4200}


def test_deal_events_are_recorded(register):
    broker = register(BROKER, "broker")
    deal = broker.post("/deals", json=DEAL).json()
    broker.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"})
    res = broker.get(f"/deals/{deal['id']}/history")
    assert res.status_code == 200
    assert [row["action"] for row in res.json()] == ["deal.created", "deal.status"]
    assert res.json()[1]["detail"] == "negotiating to agreed"


def test_load_events_are_in_the_deal_history(register):
    broker = register(BROKER, "broker")
    deal = broker.post("/deals", json=DEAL).json()
    broker.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"})
    load = broker.post(
        f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40}
    ).json()
    broker.patch(f"/loads/{load['id']}/status", json={"status": "loading"})
    actions = [row["action"] for row in broker.get(f"/deals/{deal['id']}/history").json()]
    assert "load.created" in actions
    assert "load.status" in actions


def test_stop_reason_is_in_the_history(register):
    broker = register(BROKER, "broker")
    deal = broker.post("/deals", json=DEAL).json()
    broker.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"})
    load = broker.post(
        f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40}
    ).json()
    broker.patch(
        f"/loads/{load['id']}/status",
        json={"status": "stopped", "reason": "Moisture too high"},
    )
    details = [row["detail"] for row in broker.get(f"/deals/{deal['id']}/history").json()]
    assert "ordered to stopped: Moisture too high" in details


def test_only_the_broker_can_read_the_history(register):
    broker = register(BROKER, "broker")
    buyer = register(BUYER, "buyer")
    deal = broker.post("/deals", json=DEAL).json()
    assert buyer.get(f"/deals/{deal['id']}/history").status_code == 404
    
    
def test_stopped_status_is_saved(register):
    broker = register(BROKER, "broker")
    deal = broker.post("/deals", json=DEAL).json()
    broker.patch(f"/deals/{deal['id']}/status", json={"status": "agreed"})
    load = broker.post(
        f"/deals/{deal['id']}/loads", json={"plate_number": "KDA 123A", "bags": 40}
    ).json()
    res = broker.patch(
        f"/loads/{load['id']}/status",
        json={"status": "stopped", "reason": "Moisture too high"},
    )
    assert res.json()["status"] == "stopped"
    loads = broker.get(f"/deals/{deal['id']}/loads").json()
    assert loads[0]["status"] == "stopped"


def test_seller_added_is_recorded(register):
    broker = register(BROKER, "broker")
    seller = register("+254712345603", "seller")
    deal = broker.post("/deals", json=DEAL).json()
    me = seller.get("/auth/me").json()
    broker.post(
        f"/deals/{deal['id']}/parties",
        json={"party": "seller", "phone": me["phone"]},
    )
    actions = [row["action"] for row in broker.get(f"/deals/{deal['id']}/history").json()]
    assert "deal.seller_added" in actions
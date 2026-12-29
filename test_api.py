import db


def test_book(client):
    prefix = "/api/studio/demo"
    sid = client.post(prefix).json()["id"]

    def ask(text):
        return client.post(prefix + "/" + sid, json={"text": text}).json()["reply"]

    assert "Available" in ask("book")
    assert "Confirm" in ask("book first")
    assert "Booked" in ask("yes")
    assert (
        db.one(db.select(db.events).where(db.events.c.tenant == "studio"))["payload"][
            "call"
        ]
        == sid
    )
    assert client.delete(prefix + "/" + sid).is_success
    assert client.post(prefix + "/" + sid, json={"text": "yes"}).status_code == 409


def test_boundary(client):
    sid = client.post("/api/garage/demo").json()["id"]
    assert client.get("/api/studio/calls/" + sid).status_code == 404
    assert (
        client.post("/api/studio/demo/" + sid, json={"text": "hello"}).status_code
        == 404
    )
    assert client.get("/api/garage/calls/" + sid).is_success


from concurrent.futures import ThreadPoolExecutor


def test_collision(client):
    ids = [db.start("garage") for _ in range(6)]
    with ThreadPoolExecutor(6) as pool:
        assert (
            sum(pool.map(lambda sid: db.book("garage", sid, "2030-01-01 12:00"), ids))
            == 1
        )


import config


def test_auth(client, monkeypatch):
    assert (
        client.get("/api/businesses", headers={"Host": "evil.example"}).status_code
        == 401
    )
    monkeypatch.setattr(config, "TOKEN", "sample")
    assert client.get("/api/businesses").status_code == 401
    assert client.get(
        "/api/businesses", headers={"Authorization": "Bearer sample"}
    ).is_success


def test_profiles(client):
    data = {"slug": "new", "name": "New", "facts": "Coffee", "phone": "bad"}
    assert client.put("/api/businesses", json=data).status_code == 422
    data["phone"] = "+15555550100"
    assert client.put("/api/businesses", json=data).is_success
    data["slug"] = "duplicate"
    assert client.put("/api/businesses", json=data).status_code == 409


def test_decline(client):
    path = "/api/studio/demo"
    sid = client.post(path).json()["id"]
    for text in ["appointment", "book second", "no"]:
        r = client.post(path + "/" + sid, json={"text": text})
    assert "No reservation" in r.json()["reply"]
    assert not any(s["call"] == sid for s in db.reserved("studio"))

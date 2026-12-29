import db
def test_book(client):
    prefix="/api/studio/demo"
    sid=client.post(prefix).json()["id"]
    def ask(text):
        return client.post(prefix+"/"+sid,json={"text":text}).json()["reply"]
    assert "Available" in ask("book")
    assert "Confirm" in ask("book first")
    assert "Booked" in ask("yes")
    assert db.one(db.select(db.events).where(db.events.c.tenant=="studio"))["payload"]["call"]==sid
    assert client.delete(prefix+"/"+sid).is_success
    assert client.post(prefix+"/"+sid,json={"text":"yes"}).status_code==409
def test_boundary(client):
    sid=client.post("/api/garage/demo").json()["id"]
    assert client.get("/api/studio/calls/"+sid).status_code==404
    assert client.post("/api/studio/demo/"+sid,json={"text":"hello"}).status_code==404
    assert client.get("/api/garage/calls/"+sid).is_success

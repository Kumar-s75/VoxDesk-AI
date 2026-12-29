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

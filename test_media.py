import media, asyncio


def test_resample():
    data = bytes(range(256)) * 30
    encoder = media.Encoder()
    result = encoder.encode(data[:101]) + encoder.encode(data[101:])
    assert result == media.Encoder().encode(data)
    assert len(result) == 1280


def test_endpoint():
    u = media.Utterance()

    def send(text, final, end):
        return u.feed(
            dict(
                channel={"alternatives": [{"transcript": text}]},
                is_final=final,
                speech_final=end,
            )
        )

    assert not send("discard", False, False)
    assert not send("Hello", True, False)
    assert send("world", True, True) == "Hello world"
    assert send("Next", True, True) == "Next"


from unittest.mock import AsyncMock


def test_interrupt():
    async def run():
        ws = AsyncMock()
        task = asyncio.create_task(asyncio.sleep(10))
        await media.interrupt(ws, "stream", task)
        assert task.cancelled()
        ws.send_json.assert_awaited_once_with({"event": "clear", "streamSid": "stream"})

    asyncio.run(run())


import phone


def test_webhook(client, monkeypatch):
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "fake")
    monkeypatch.setattr(phone, "PUBLIC", "https://example.org")
    path = "/voice/inbound"
    data = {"To": "+15555550199"}
    client.put(
        "/api/businesses",
        json=dict(slug="voice", phone=data["To"], name="Voice", facts="Test"),
    )
    assert client.post(path, data=data).status_code == 403
    sig = phone.RequestValidator("fake").compute_signature(phone.PUBLIC + path, data)
    result = client.post(path, data=data, headers={"X-Twilio-Signature": sig})
    assert "wss://example.org/media" in result.text
    assert 'value="voice"' in result.text


def test_live_reply(client, monkeypatch):
    import db
    import providers

    async def tokens(messages):
        assert "weekdays" in str(messages).lower()
        yield "Weekdays."

    async def speech(text):
        assert text == "Weekdays."
        yield bytes(4800)

    monkeypatch.setattr(providers, "tokens", tokens)
    monkeypatch.setattr(providers, "speech", speech)
    ws = AsyncMock()
    sid = db.start("garage", "inbound")
    asyncio.run(media.answer(ws, "stream", db.profile("garage"), sid, "hours"))
    sent = ws.send_json.await_args.args[0]
    assert sent["event"] == "media"
    assert len(media.base64.b64decode(sent["media"]["payload"])) == 800

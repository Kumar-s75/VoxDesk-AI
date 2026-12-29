import audioop


class Encoder:
    def __init__(self):
        self.state = None
        self.tail = b""

    def encode(self, chunk):
        chunk = self.tail + chunk
        n = len(chunk) // 2 * 2
        self.tail = chunk[n:]
        pcm, self.state = audioop.ratecv(chunk[:n], 2, 1, 24000, 8000, self.state)
        return audioop.lin2ulaw(pcm, 2)


import base64


def frame(stream, data):
    return {
        "event": "media",
        "streamSid": stream,
        "media": {"payload": base64.b64encode(data).decode()},
    }


import websockets
from config import env


def recognize():
    return websockets.connect(
        "wss://api.deepgram.com/v1/listen?model=nova-3&encoding=mulaw&sample_rate=8000&channels=1&interim_results=true&endpointing=350&vad_events=true&smart_format=true",
        extra_headers={"Authorization": "Token " + env("DEEPGRAM_API_KEY", "")},
        open_timeout=8,
    )


async def receive(ws, dg):
    async for msg in ws.iter_json():
        if msg["event"] == "stop":
            break
        if msg["event"] == "media":
            await dg.send(base64.b64decode(msg["media"]["payload"]))


import asyncio


async def keepalive(dg):
    while True:
        await asyncio.sleep(5)
        await dg.send('{"type":"KeepAlive"}')


class Utterance:
    def __init__(self):
        self.parts = []

    def feed(self, msg):
        if msg.get("is_final"):
            self.parts.append(msg["channel"]["alternatives"][0]["transcript"])
        if msg.get("speech_final"):
            text = " ".join(self.parts).strip()
            self.parts = []
            return text


import providers, agent


async def synthesize(ws, stream, biz, sid, text):
    reply = await agent.turn(biz, sid, text, True)
    encoder = Encoder()
    async for chunk in providers.speech(reply["reply"]):
        await ws.send_json(frame(stream, encoder.encode(chunk)))


async def interrupt(ws, stream, task):
    if task:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await ws.send_json({"event": "clear", "streamSid": stream})


import json


async def listen(ws, dg, stream, biz, sid):
    task = None
    u = Utterance()
    try:
        async for raw in dg:
            msg = json.loads(raw)
            if msg.get("type") == "SpeechStarted":
                await interrupt(ws, stream, task)
                task = None
            text = u.feed(msg)
            if text:
                await interrupt(ws, stream, task)
                task = asyncio.create_task(answer(ws, stream, biz, sid, text))
    finally:
        if task:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


async def bridge(ws, stream, biz, sid):
    async with recognize() as dg:
        tasks = [
            asyncio.create_task(c)
            for c in (receive(ws, dg), listen(ws, dg, stream, biz, sid), keepalive(dg))
        ]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        finally:
            for t in tasks:
                t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)


import db, integrations as hooks


async def handle(ws):
    async for msg in ws.iter_json():
        if msg.get("event") != "start":
            continue
        start = msg["start"]
        params = start["customParameters"]
        biz = db.profile(params["tenant"])
        sid = db.start(biz["slug"], params["direction"], start["callSid"])
        try:
            await hooks.optional(hooks.presence, sid, True)
            await bridge(ws, start["streamSid"], biz, sid)
        finally:
            db.close(sid)
            await hooks.optional(hooks.presence, sid, False)
            await hooks.optional(hooks.archive, biz["slug"], sid)
        break


async def answer(ws, stream, biz, sid, text):
    try:
        await synthesize(ws, stream, biz, sid, text)
    except Exception:
        import logging

        logging.exception("Reply failed for call %s", sid)
        await ws.close(code=1011)

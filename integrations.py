import httpx, hmac, json, db
from config import env


async def deliver(event, url, secret):
    payload = json.dumps(
        dict(event["payload"], tenant=event["tenant"]), sort_keys=True
    ).encode()
    signature = hmac.digest(secret.encode(), payload, "sha256").hex()
    async with httpx.AsyncClient(timeout=5) as client:
        r = await client.post(
            url,
            content=payload,
            headers={
                "Content-Type": "application/json",
                "Idempotency-Key": event["id"],
                "X-Vox-Signature": signature,
            },
        )
        r.raise_for_status()


async def flush():
    url, key = env("CRM_URL"), env("CRM_SECRET")
    if not url or not url.startswith("https://") or not key:
        return
    e = db.events
    for event in db.rows(
        db.select(e)
        .join(db.calls, db.calls.c.id == e.c.payload["call"].as_string())
        .where(db.calls.c.direction != "demo", e.c.sent == False, e.c.attempts < 5)
        .limit(20)
    ):
        try:
            await deliver(event, url, key)
            sent = True
        except httpx.HTTPError:
            sent = False
        db.write(
            e.update()
            .where(e.c.id == event["id"])
            .values(attempts=e.c.attempts + 1, sent=sent)
        )


def archive(tenant, sid):
    if env("MONGO_URL"):
        from pymongo import MongoClient

        with MongoClient(env("MONGO_URL"), serverSelectionTimeoutMS=2000) as client:
            client.voxdesk.calls.replace_one(
                {"_id": sid},
                {"tenant": tenant, "turns": db.history(sid, 10000)},
                upsert=True,
            )


def presence(sid, active):
    if env("REDIS_URL"):
        import redis

        with redis.Redis.from_url(
            env("REDIS_URL"), socket_connect_timeout=2, socket_timeout=2
        ) as r:
            if active:
                r.setex("active:" + sid, 3600, "1")
            else:
                r.delete("active:" + sid)


import asyncio, logging


async def optional(fn, *args):
    try:
        await asyncio.to_thread(fn, *args)
    except Exception:
        logging.exception("Optional integration unavailable: %s", fn.__name__)


async def worker():
    while True:
        try:
            await flush()
        except Exception:
            logging.exception("Outbox cycle failed")
        await asyncio.sleep(30)

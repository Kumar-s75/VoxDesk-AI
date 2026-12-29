from sqlalchemy import *
from config import DB

engine = create_engine(DB, pool_pre_ping=True)
meta = MetaData()
business = Table(
    "business",
    meta,
    Column("slug", String, primary_key=True),
    Column("name", String),
    Column("phone", String, unique=True),
    Column("facts", Text),
)
calls = Table(
    "calls",
    meta,
    Column("id", String, primary_key=True),
    Column("tenant", ForeignKey("business.slug"), index=True),
    Column("direction", String),
    Column("started", Float),
    Column("ended", Float),
)
turns = Table(
    "turns",
    meta,
    Column("id", Integer, primary_key=True),
    Column("call", ForeignKey("calls.id"), index=True),
    Column("role", String),
    Column("body", Text),
    Column("ms", Float),
)
slots = Table(
    "slots",
    meta,
    Column("tenant", ForeignKey("business.slug"), primary_key=True),
    Column("slot", String, primary_key=True),
    Column("call", ForeignKey("calls.id")),
)
events = Table(
    "events",
    meta,
    Column("id", String, primary_key=True),
    Column("tenant", String),
    Column("payload", JSON),
    Column("attempts", Integer, default=0),
    Column("sent", Boolean, default=False),
)


def rows(stmt):
    with engine.connect() as c:
        return [dict(r) for r in c.execute(stmt).mappings()]


def one(stmt):
    return next(iter(rows(stmt.limit(1))), None)


def write(stmt):
    with engine.begin() as c:
        return c.execute(stmt).rowcount


def setup():
    meta.create_all(engine)
    if not one(select(business)) and DB.startswith("sqlite"):
        write(
            business.insert().values(
                slug="studio",
                name="Juniper Studio",
                facts="Hours: Monday to Friday 09:00 to 17:00 UTC.\nAddress: 12 Lake Road.\nServices: Portrait sessions and prints.",
            )
        )
        write(
            business.insert().values(
                slug="garage",
                name="Atlas Auto",
                facts="Hours: Weekdays 09:00 to 17:00 UTC.\nServices: Oil changes and tyre checks.",
            )
        )


def by_phone(phone):
    return one(select(business).where(business.c.phone == phone)) if phone else None


def profile(tenant):
    return one(select(business).where(business.c.slug == tenant))


import time, uuid


def start(tenant, direction="demo", sid=None):
    sid = sid or uuid.uuid4().hex
    write(
        calls.insert().values(
            id=sid, tenant=tenant, direction=direction, started=time.time()
        )
    )
    return sid


def session(tenant, sid):
    return one(select(calls).where(calls.c.id == sid, calls.c.tenant == tenant))


def close(sid):
    return write(
        calls.update()
        .where(calls.c.id == sid, calls.c.ended == None)
        .values(ended=time.time())
    )


def log(sid, role, text, ms=None):
    write(turns.insert().values(call=sid, role=role, body=text, ms=ms))


def history(sid, n=100):
    return rows(
        select(turns).where(turns.c.call == sid).order_by(turns.c.id.desc()).limit(n)
    )[::-1]


def recent(tenant):
    return rows(
        select(calls)
        .where(calls.c.tenant == tenant)
        .order_by(calls.c.started.desc())
        .limit(50)
    )


def reserved(tenant):
    return rows(select(slots).where(slots.c.tenant == tenant).order_by(slots.c.slot))


def book(tenant, sid, slot):
    try:
        with engine.begin() as c:
            c.execute(slots.insert().values(tenant=tenant, call=sid, slot=slot))
            c.execute(
                events.insert().values(
                    id=uuid.uuid4().hex,
                    tenant=tenant,
                    payload={"call": sid, "slot": slot, "type": "booked"},
                )
            )
        return True
    except exc.IntegrityError:
        return False

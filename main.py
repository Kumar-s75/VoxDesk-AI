from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    WebSocket,
    Depends,
    APIRouter,
    Response,
)
from contextlib import asynccontextmanager
import asyncio, db, agent, analytics, integrations, phone, media, config


@asynccontextmanager
async def lifespan(app):
    db.setup()
    task = asyncio.create_task(integrations.worker())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


app = FastAPI(title="VoxDesk", lifespan=lifespan)
import secrets


def authorize(request: Request):
    if config.TOKEN:
        if secrets.compare_digest(
            request.headers.get("authorization", ""), "Bearer " + config.TOKEN
        ):
            return
    elif (
        request.client.host in ("127.0.0.1", "::1", "testclient")
        and request.url.hostname in ("127.0.0.1", "localhost", "testserver")
        and not request.headers.get("x-forwarded-for")
    ):
        return
    raise HTTPException(401, "Admin access required")


api = APIRouter(prefix="/api", dependencies=[Depends(authorize)])


@app.get("/health")
def health():
    db.rows(db.select(1))
    return {"status": "ok"}


from pydantic import BaseModel, Field
from typing import Optional


class Business(BaseModel):
    slug: str = Field(pattern="^[a-z0-9-]{1,40}$")
    name: str = Field(min_length=1, max_length=100)
    facts: str = Field(min_length=1, max_length=5000)
    phone: Optional[str] = Field(None, pattern=r"^\+[1-9]\d{7,14}$")


@api.put("/businesses")
def save(data: Business):
    b = db.business
    stmt = (
        b.update().where(b.c.slug == data.slug) if db.profile(data.slug) else b.insert()
    )
    try:
        db.write(stmt.values(**data.model_dump()))
    except db.exc.IntegrityError:
        raise HTTPException(409, "Routing number already registered")
    return data


@api.get("/businesses")
def businesses():
    return db.rows(db.select(db.business).order_by(db.business.c.name))


def tenant(slug: str):
    biz = db.profile(slug)
    if not biz:
        raise HTTPException(404, "Unknown business")
    return biz


@api.post("/{slug}/demo")
def demo(biz=Depends(tenant)):
    return {"id": db.start(biz["slug"])}


def sandbox(slug, sid):
    row = db.session(slug, sid)
    if not row or row["direction"] != "demo":
        raise HTTPException(404)
    if row["ended"]:
        raise HTTPException(409, "Call ended")


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=1500, pattern=r"\S")


@api.post("/{slug}/demo/{sid}")
async def say(sid: str, data: Message, biz=Depends(tenant)):
    sandbox(biz["slug"], sid)
    return await agent.turn(biz, sid, data.text)


@api.delete("/{slug}/demo/{sid}")
async def finish(slug: str, sid: str):
    sandbox(slug, sid)
    db.close(sid)
    await integrations.optional(integrations.archive, slug, sid)
    return {"ended": True}


@api.get("/{slug}/overview")
def overview(biz=Depends(tenant)):
    slug = biz["slug"]
    return dict(
        calls=db.recent(slug), slots=db.reserved(slug), **analytics.metrics(slug)
    )


@api.get("/{slug}/calls/{sid}")
def read(slug: str, sid: str):
    if not db.session(slug, sid):
        raise HTTPException(404)
    h = db.history(sid, 10000)
    return {"history": h, "recap": analytics.recap(h)}


class Outbound(BaseModel):
    number: str
    consent: bool


@api.post("/{slug}/dial")
def outbound(data: Outbound, biz=Depends(tenant)):
    if not config.TOKEN or not data.consent or not phone.allowed(data.number):
        raise HTTPException(403)
    return {"sid": phone.dial(biz, data.number)}


@app.post("/voice/{direction}")
async def voice(direction: str, request: Request):
    params = await request.form()
    if direction not in ("inbound", "outbound") or not phone.valid(
        request.url.path, params, request.headers.get("x-twilio-signature")
    ):
        raise HTTPException(403)
    biz = db.by_phone(params.get("To" if direction == "inbound" else "From"))
    if not biz:
        raise HTTPException(404)
    return Response(phone.twiml(biz["slug"], direction), media_type="application/xml")


@app.websocket("/media")
async def socket(ws: WebSocket):
    if not phone.valid("/media", {}, ws.headers.get("x-twilio-signature")):
        await ws.close(code=1008)
        return
    await ws.accept()
    await media.handle(ws)


app.include_router(api)
from fastapi.responses import FileResponse
from pathlib import Path


def asset(name):
    return FileResponse(Path(__file__).with_name(name))


@app.get("/")
def desk():
    return asset("index.html")


@app.get("/style.css")
def css():
    return asset("style.css")


@app.get("/desk.js")
def script():
    return asset("desk.js")

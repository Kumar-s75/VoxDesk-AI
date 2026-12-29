from fastapi import FastAPI,HTTPException,Request,WebSocket,Depends,APIRouter,Response
from contextlib import asynccontextmanager
import asyncio,db,agent,analytics,integrations,phone,media,config
@asynccontextmanager
async def lifespan(app):
    db.setup()
    task=asyncio.create_task(integrations.worker())
    try:yield
    finally:
        task.cancel()
        await asyncio.gather(task,return_exceptions=True)
app=FastAPI(title="VoxDesk",lifespan=lifespan)
import secrets
def authorize(request:Request):
    if config.TOKEN:
        if secrets.compare_digest(request.headers.get("authorization",""),"Bearer "+config.TOKEN):return
    elif request.client.host in ("127.0.0.1","::1","testclient") and request.url.hostname in ("127.0.0.1","localhost","testserver") and not request.headers.get("x-forwarded-for"):
        return
    raise HTTPException(401,"Admin access required")
api=APIRouter(prefix="/api",dependencies=[Depends(authorize)])
@app.get("/health")
def health():
    db.rows(db.select(1))
    return {"status":"ok"}

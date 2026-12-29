import httpx,hmac,json,db
from config import env
async def deliver(event,url,secret):
    payload=json.dumps(dict(event["payload"],tenant=event["tenant"]),sort_keys=True).encode()
    signature=hmac.digest(secret.encode(),payload,"sha256").hex()
    async with httpx.AsyncClient(timeout=5) as client:
        r=await client.post(url,content=payload,headers={"Content-Type":"application/json","Idempotency-Key":event["id"],"X-Vox-Signature":signature})
        r.raise_for_status()

import math
def percentile(values,p):
    return sorted(values)[max(0,math.ceil(p*len(values))-1)] if values else None
import db
def metrics(tenant):
    samples=[r["ms"] for r in db.rows(db.select(db.turns.c.ms).join(db.calls).where(db.calls.c.tenant==tenant,db.turns.c.ms!=None))]
    return {"responses":len(samples),"p50_ms":percentile(samples,.5),"p95_ms":percentile(samples,.95),"bookings":len(db.reserved(tenant))}

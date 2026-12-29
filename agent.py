from datetime import datetime,timedelta,timezone
import db,re,time
def schedule():
    now=datetime.now(timezone.utc)
    for day in range(10):
        d=now+timedelta(days=day)
        if d.weekday()<5:
            for hour in range(9,17):
                t=d.replace(hour=hour,minute=0,second=0,microsecond=0)
                if t>now:
                    yield t.strftime("%Y-%m-%d %H:%M")
def free(tenant):
    taken={s["slot"] for s in db.reserved(tenant)}
    return [t for t in schedule() if t not in taken]
def words(text):
    synonyms={"open":"hours","close":"hours","located":"address","location":"address","where":"address","offer":"services"}
    return {synonyms.get(w,w) for w in re.findall(r"\w+",text.lower()) if len(w)>2} - {"what","your","the","are","you","and","can"}
def retrieve(facts,text):
    score=lambda line:len(words(line)&words(text))
    return [l for l in sorted(facts.splitlines(),key=score,reverse=True) if score(l)][:3]
def offer(tenant):
    options=free(tenant)[:3]
    if not options:return "No times available in the next ten days."
    return "Available UTC times: "+", ".join(options)+". Say book first, second or third."

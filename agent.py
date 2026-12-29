from datetime import datetime, timedelta, timezone
import db, re, time


def schedule():
    now = datetime.now(timezone.utc)
    for day in range(10):
        d = now + timedelta(days=day)
        if d.weekday() < 5:
            for hour in range(9, 17):
                t = d.replace(hour=hour, minute=0, second=0, microsecond=0)
                if t > now:
                    yield t.strftime("%Y-%m-%d %H:%M")


def free(tenant):
    taken = {s["slot"] for s in db.reserved(tenant)}
    return [t for t in schedule() if t not in taken]


def words(text):
    synonyms = {
        "open": "hours",
        "close": "hours",
        "located": "address",
        "location": "address",
        "where": "address",
        "offer": "services",
    }
    return {
        synonyms.get(w, w) for w in re.findall(r"\w+", text.lower()) if len(w) > 2
    } - {"what", "your", "the", "are", "you", "and", "can"}


def retrieve(facts, text):
    score = lambda line: len(words(line) & words(text))
    return [l for l in sorted(facts.splitlines(), key=score, reverse=True) if score(l)][
        :3
    ]


def offer(tenant):
    options = free(tenant)[:3]
    if not options:
        return "No times available in the next ten days."
    return (
        "Available UTC times: "
        + ", ".join(options)
        + ". Say book first, second or third."
    )


def choice(text, history):
    match = re.search(
        r"\bbook (?:the )?(first|second|third|one|two|three|1|2|3)\b", text.lower()
    )
    if not match or not history:
        return None
    line = history[-1]["body"]
    if not line.startswith("Available UTC times:"):
        return None
    opts = re.findall(r"\d{4}-\d\d-\d\d \d\d:\d\d", line)
    i = "first second third one two three 1 2 3".split().index(match[1]) % 3
    return opts[i] if i < len(opts) else None


def pending(history):
    if history and history[-1]["role"] == "assistant":
        m = re.fullmatch(r"Confirm (.+) UTC\? Say yes or no.", history[-1]["body"])
        if m:
            return m[1]


def confirm(tenant, sid, slot):
    if slot in schedule() and db.book(tenant, sid, slot):
        return f"Booked for {slot} UTC."
    return "That time is no longer available. " + offer(tenant)


def booking(tenant, sid, text, h):
    key = text.lower().strip(" .!?")
    slot = pending(h)
    if slot:
        if key in ("yes", "confirm", "yes please"):
            return confirm(tenant, sid, slot)
        return "No reservation made."
    selected = choice(text, h)
    if selected:
        return f"Confirm {selected} UTC? Say yes or no."
    if re.search(r"\b(book|appointment|availability|available|schedule)\b", key):
        return offer(tenant)


def offline(biz, text):
    lines = retrieve(biz["facts"], text)
    return (
        " ".join(lines)
        or f"Welcome to {biz['name']}. Ask about hours, services or booking."
    )


def messages(biz, h, text):
    facts = retrieve(biz["facts"], text) or biz["facts"].splitlines()[:5]
    return (
        [
            {
                "role": "system",
                "content": f"You are the AI receptionist for {biz['name']}. Answer in two short spoken sentences using only these facts. Never claim to take actions or confirm appointments. Say you do not know if unsure. Facts: {facts}",
            }
        ]
        + [{"role": x["role"], "content": x["body"]} for x in h[-6:]]
        + [{"role": "user", "content": text}]
    )


import providers, httpx


async def respond(biz, sid, text, live=False):
    h = db.history(sid, 8)
    answer = booking(biz["slug"], sid, text, h)
    if answer:
        return answer
    if live:
        try:
            result = "".join(
                [s async for s in providers.tokens(messages(biz, h, text))]
            )
            if result.strip():
                return result
        except (httpx.HTTPError, ValueError, KeyError, IndexError):
            pass
    return offline(biz, text)


async def turn(biz, sid, text, live=False):
    t = time.monotonic()
    answer = await respond(biz, sid, text, live)
    ms = round(1000 * (time.monotonic() - t), 2)
    db.log(sid, "user", text)
    db.log(sid, "assistant", answer, ms)
    return {"reply": answer, "generation_ms": ms}

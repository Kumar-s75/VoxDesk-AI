import os, tempfile, time
from concurrent.futures import ThreadPoolExecutor

with tempfile.TemporaryDirectory() as folder:
    os.environ["DATABASE_URL"] = "sqlite:///" + folder + "/bench.db"
    for k in "MODE PUBLIC_URL ADMIN_TOKEN CRM_URL REDIS_URL MONGO_URL".split():
        os.environ.pop(k, None)
    from fastapi.testclient import TestClient
    from main import app
    from analytics import percentile

    with TestClient(app) as c:

        def flow(i):
            slug = f"bench-{i}"
            path = f"/api/{slug}/demo"
            assert c.put(
                "/api/businesses",
                json=dict(slug=slug, name=slug, facts="Hours: weekdays"),
            ).is_success
            sid = c.post(path).json()["id"]
            times = []
            for prompt in ["book", "book first", "yes"]:
                start = time.perf_counter()
                result = c.post(path + "/" + sid, json={"text": prompt}).json()
                times.append((time.perf_counter() - start) * 1000)
            return result["reply"].startswith("Booked"), times

        with ThreadPoolExecutor(10) as pool:
            runs = list(pool.map(flow, range(50)))
        ms = [t for _, times in runs for t in times]
        print(
            "Offline bookings:",
            sum(ok for ok, _ in runs),
            "/ 50. API turn p50/p95 ms:",
            *[round(percentile(ms, p), 2) for p in (0.5, 0.95)],
        )

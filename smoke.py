"""Read-only smoke test for the local server."""
import httpx

with httpx.Client(base_url="http://127.0.0.1:8765", trust_env=False) as client:
    for path in ("/", "/style.css", "/desk.js", "/health", "/openapi.json"):
        response = client.get(path)
        response.raise_for_status()
        assert response.content
        print(path, response.status_code)

# VoxDesk AI

An experimental multi-business phone receptionist with a local text simulator. Use fictional data. This is a portfolio prototype, not a hosted service.

## Run locally

Use Python 3.12 (3.9–3.12 supported, audioop is removed in 3.13). With make installed:

    make setup
    make run

Visit http://127.0.0.1:8765 and choose a business. Type **book an appointment**, **book first**, **yes**. Try the transcript viewer. Times are UTC and every business uses the same weekday schedule. Demo reservations occupy real slots in the selected database. Use a separate demo database. End the session before leaving the page.

The simulator uses SQLite, lexical retrieval and deterministic replies. Optional browser dictation and read-aloud depend on browser support and may send speech to browser vendors. Avoid real customer data. The native server reads exported environment variables, not .env. Never tunnel a tokenless session.

## Verification

    make test
    make bench
    .venv/bin/python smoke.py

Smoke checks require a running local server. The benchmark uses FastAPI TestClient, disposable SQLite, 10 workers and 50 independent tenants. One development run completed 50/50 scripted bookings at 65.25 ms median and 160.43 ms p95 per API turn. These figures exclude networks, speech, live calls and model inference. Dashboard generation timings also exclude synthesis. No measured phone latency or cost yet.

## Container stack

Stop the native server first. Copy .env.example to .env and set independent high-entropy ADMIN_TOKEN and DB_PASSWORD values (hex, at least 32 characters each). Run `docker compose up --build`. PostgreSQL starts empty. Enter the admin key in the console and create a business under settings. MongoDB receives optional end-of-call transcript copies. Redis stores expiring presence keys. SQL remains authoritative. Archives are best effort. Data persists until manually removed.

## Live test checklist

1. Configure OPENAI_API_KEY, DEEPGRAM_API_KEY, TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN privately. Use a modern OpenSSL Python runtime. Set PUBLIC_URL to an HTTPS origin without a path and ADMIN_TOKEN before exposing any endpoint. Forward only /voice/inbound, /voice/outbound and /media via a TLS proxy with WebSocket support. Keep management on loopback.
2. Associate a Twilio E.164 number with the business. Configure the number to POST to PUBLIC_URL/voice/inbound. The TwiML discloses AI transcription and connects to /media. Confirm consent and retention requirements before testing with people.
3. Twilio mu-law audio streams to Deepgram. Final utterances trigger deterministic bookings or OpenAI chat with matching knowledge lines. Chat chunks are assembled before synthesis. OpenAI PCM is downsampled and streamed back. Speech-start events cancel playback. Provider errors may terminate calls.
4. For outbound tests set TEST_NUMBERS to comma-separated consenting E.164 test destinations. Use POST /api/{slug}/dial with a Bearer token and JSON containing number and consent=true. Calls incur provider charges. No automatic dialing campaign is enabled.
5. Optional CRM_URL (HTTPS) and CRM_SECRET enable a shared booking webhook. Verify X-Vox-Signature as hex HMAC-SHA256 over the raw body and deduplicate Idempotency-Key. Five attempts maximum, 30-second polling. Simulator events are excluded.

## Scope

One trusted administrator manages all businesses. This is not tenant-specific authentication. Keep a single worker. Calls and transcripts are stored without automated deletion. No independent SIP server, human transfer, AWS rollout, full provider recovery or production load validation. Live integrations require separate verification before use.

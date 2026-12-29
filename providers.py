import httpx, json
from config import env


async def tokens(messages):
    async with httpx.AsyncClient(timeout=15) as client:
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": "Bearer " + env("OPENAI_API_KEY", "")},
            json={
                "model": env("CHAT_MODEL", "gpt-4o-mini"),
                "messages": messages,
                "stream": True,
                "max_tokens": 120,
            },
        ) as r:
            r.raise_for_status()
            async for line in r.aiter_lines():
                if line.startswith("data: ") and line != "data: [DONE]":
                    yield json.loads(line[6:])["choices"][0]["delta"].get(
                        "content"
                    ) or ""


async def speech(text):
    async with httpx.AsyncClient(timeout=20) as client:
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/audio/speech",
            headers={"Authorization": "Bearer " + env("OPENAI_API_KEY", "")},
            json={
                "model": env("TTS_MODEL", "gpt-4o-mini-tts"),
                "voice": "alloy",
                "input": text,
                "response_format": "pcm",
            },
        ) as r:
            r.raise_for_status()
            async for chunk in r.aiter_bytes(4800):
                yield chunk

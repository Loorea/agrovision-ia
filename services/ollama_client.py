import json
from typing import List, Dict, AsyncGenerator

import httpx

from services.config import OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT, OLLAMA_KEEP_ALIVE


async def chat_stream(messages: List[Dict]) -> AsyncGenerator[str, None]:
    """Send messages to Ollama and yield response text chunks as they arrive."""
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": True,
        "keep_alive": OLLAMA_KEEP_ALIVE,
    }
    try:
        async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT) as client:
            async with client.stream("POST", OLLAMA_URL, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        content = data.get("message", {}).get("content", "")
                        if content:
                            yield content
                        if data.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue
    except httpx.ConnectError:
        yield (
            "⚠️ Ollama não está respondendo em "
            f"{OLLAMA_URL.replace('/api/chat', '')}. "
            "Execute `ollama serve` e tente novamente."
        )
    except httpx.HTTPStatusError as exc:
        yield f"⚠️ Erro HTTP {exc.response.status_code} ao chamar o Ollama."
    except Exception as exc:
        yield f"⚠️ Erro inesperado: {exc}"


async def warmup() -> None:
    """Pre-load the model so the first real request is fast."""
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": "ping"}],
        "stream": False,
        "keep_alive": OLLAMA_KEEP_ALIVE,
    }
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            await client.post(OLLAMA_URL, json=payload)
    except Exception:
        pass  # Non-fatal — Ollama may not be running yet

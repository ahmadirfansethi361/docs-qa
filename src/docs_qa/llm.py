"""OpenAI-compatible chat and embeddings client (OpenAI, Azure, Ollama, vLLM)."""

from __future__ import annotations

import os
import time

import httpx


class OpenAICompatible:
    def __init__(
        self,
        chat_model: str | None = None,
        embed_model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.chat_model = chat_model or os.getenv("LLM_MODEL", "gpt-4o-mini")
        self.embed_model = embed_model or os.getenv("EMBED_MODEL", "text-embedding-3-small")
        self.base_url = (base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        key = api_key or os.getenv("LLM_API_KEY", "")
        self._http = httpx.Client(timeout=timeout, headers={"Authorization": f"Bearer {key}"} if key else {})

    def _post(self, path: str, body: dict, retries: int = 3) -> dict:
        last: Exception | None = None
        for attempt in range(retries):
            try:
                r = self._http.post(f"{self.base_url}{path}", json=body)
                if r.status_code in (429, 500, 502, 503, 504):
                    raise httpx.HTTPStatusError("retryable", request=r.request, response=r)
                r.raise_for_status()
                return r.json()
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                last = exc
                time.sleep(min(2**attempt, 8))
        raise RuntimeError(f"request to {path} failed: {last}")

    def embed(self, texts: list[str], batch: int = 96) -> list[list[float]]:
        out: list[list[float]] = []
        for i in range(0, len(texts), batch):
            data = self._post("/embeddings", {"model": self.embed_model, "input": texts[i : i + batch]})["data"]
            out.extend(d["embedding"] for d in sorted(data, key=lambda d: d["index"]))
        return out

    def chat(self, system: str, user: str) -> str:
        body = {
            "model": self.chat_model,
            "temperature": 0,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        return self._post("/chat/completions", body)["choices"][0]["message"]["content"]

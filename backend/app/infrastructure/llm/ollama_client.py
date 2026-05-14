from __future__ import annotations

import json

import httpx


class OllamaClient:
    def __init__(self, *, base_url: str, timeout_seconds: float = 60.0) -> None:
        self.base_url = base_url.rstrip('/')
        self.timeout_seconds = timeout_seconds

    async def generate(self, *, model: str, prompt: str) -> str:
        url = f'{self.base_url}/api/generate'
        payload = {
            'model': model,
            'prompt': prompt,
            'stream': False,
        }

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(url, json=payload)

        if response.status_code >= 400:
            raise RuntimeError(f'Ollama request failed ({response.status_code}): {response.text}')

        data = response.json()
        generated = data.get('response')
        if not isinstance(generated, str):
            raise RuntimeError('Ollama response did not include a string `response` field')

        return generated

    async def generate_json(self, *, model: str, prompt: str) -> dict[str, object]:
        raw = await self.generate(model=model, prompt=prompt)
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

        raise RuntimeError('Ollama did not return valid JSON output')

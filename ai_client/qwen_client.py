from pathlib import Path

import httpx

from .base import BaseAIClient

_MODEL_ALIASES: dict[str, str] = {
    "qwen3-8b": "qwen3:8b",
    "qwen3:8b": "qwen3:8b",
}


def _load_env(env_path: str = ".env") -> dict[str, str]:
    path = Path(env_path)
    if not path.is_file():
        return {}
    env: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            key, val = line.split("=", 1)
            env[key.strip()] = val.strip()
    return env


class QwenAIClient(BaseAIClient):
    """AI client gọi Qwen3-8B qua OpenAI-compatible API endpoint."""

    DEFAULT_MODEL = "qwen3:8b"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        default_model: str = DEFAULT_MODEL,
        timeout: float = 120.0,
        env_path: str = ".env",
    ) -> None:
        env = _load_env(env_path)
        self.api_key = api_key or env["QWEN_API_KEY"]
        self.base_url = (base_url or env["QWEN_BASE_URL"]).rstrip("/")
        self.default_model = self._resolve_model(default_model)
        self.client = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "ngrok-skip-browser-warning": "true",
            },
            timeout=timeout,
        )

    @staticmethod
    def _resolve_model(model: str) -> str:
        return _MODEL_ALIASES.get(model.strip().lower(), model)

    def list_models(self) -> list[str]:
        """Truy vấn danh sách model sẵn có trên endpoint OpenAI-compatible hiện tại."""
        response = self.client.get("/models")
        response.raise_for_status()
        data = response.json()
        return [
            str(item.get("id") or "")
            for item in (data.get("data") or [])
            if isinstance(item, dict) and item.get("id")
        ]

    def embed(
        self,
        texts: str | list[str],
        model: str = DEFAULT_MODEL,
    ) -> list[list[float]]:
        inputs = [texts] if isinstance(texts, str) else list(texts)
        response = self.client.post(
            "/embeddings",
            json={
                "model": self._resolve_model(model),
                "input": inputs,
            },
        )
        if response.status_code == 404:
            raise NotImplementedError(
                f"Endpoint '{self.base_url}' không hỗ trợ API /embeddings."
            )
        response.raise_for_status()
        data = response.json()
        return [item["embedding"] for item in data["data"]]

    def generate(
        self,
        prompt: str,
        model: str = DEFAULT_MODEL,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        payload: dict[str, object] = {
            "model": self._resolve_model(model),
            "messages": [{"role": "user", "content": prompt}],
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_output_tokens is not None:
            payload["max_tokens"] = max_output_tokens

        response = self.client.post("/chat/completions", json=payload)
        response.raise_for_status()
        data = response.json()
        choices = data.get("choices") or []
        if not choices:
            return ""
        message = choices[0].get("message") or {}
        return message.get("content") or ""

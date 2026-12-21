import os
from pathlib import Path

import httpx

from .base import BaseAIClient

_MODEL_ALIASES: dict[str, str] = {
    "qwen3-8b": "qwen3:8b",
    "qwen3:8b": "qwen3:8b",
    "qwen3-14b": "qwen3-14b",
    "qwen3:14b": "qwen3-14b",
    "qwen 3:14b": "qwen3-14b",
    "qwen 3 : 14b": "qwen3-14b",
    "qwen 3-14b": "qwen3-14b",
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


def _resolve_qwen_model(model: str) -> str:
    return _MODEL_ALIASES.get(model.strip().lower(), model.strip())


def _get_configured_qwen_model(
    env_path: str = ".env", fallback: str = "qwen3-14b"
) -> str:
    raw = os.environ.get("QWEN_MODEL") or _load_env(env_path).get("QWEN_MODEL", "") or fallback
    return _resolve_qwen_model(raw)


def _get_configured_qwen_temperature(
    env_path: str = ".env", fallback: float = 0.0
) -> float:
    raw = (
        os.environ.get("QWEN_TEMPERATURE")
        or _load_env(env_path).get("QWEN_TEMPERATURE", "")
    ).strip()
    return float(raw) if raw else fallback


class QwenAIClient(BaseAIClient):
    """AI client gọi Qwen (mặc định qwen3-14b) qua OpenAI-compatible API endpoint."""

    DEFAULT_MODEL: str = _get_configured_qwen_model(".env", "qwen3-14b")
    DEFAULT_TEMPERATURE: float = _get_configured_qwen_temperature(".env", 0.0)

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        default_model: str | None = None,
        default_temperature: float | None = None,
        timeout: float = 120.0,
        env_path: str = ".env",
    ) -> None:
        env = _load_env(env_path)
        self.api_key = (
            api_key or os.environ.get("QWEN_API_KEY") or env["QWEN_API_KEY"]
        ).strip()
        self.base_url = (
            (base_url or os.environ.get("QWEN_BASE_URL") or env["QWEN_BASE_URL"])
            .strip()
            .rstrip("/")
        )
        resolved_model = (
            default_model
            or os.environ.get("QWEN_MODEL")
            or env.get("QWEN_MODEL")
            or self.DEFAULT_MODEL
        )
        self.default_model = self._resolve_model(resolved_model)
        raw_temp = (
            os.environ.get("QWEN_TEMPERATURE") or env.get("QWEN_TEMPERATURE", "")
        ).strip()
        self.default_temperature = (
            float(default_temperature)
            if default_temperature is not None
            else (float(raw_temp) if raw_temp else self.DEFAULT_TEMPERATURE)
        )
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
        return _resolve_qwen_model(model)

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
        model: str | None = None,
    ) -> list[list[float]]:
        inputs = [texts] if isinstance(texts, str) else list(texts)
        response = self.client.post(
            "/embeddings",
            json={
                "model": self._resolve_model(model or self.default_model),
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
        model: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        payload: dict[str, object] = {
            "model": self._resolve_model(model or self.default_model),
            "messages": [{"role": "user", "content": prompt}],
        }
        effective_temp = (
            self.default_temperature if temperature is None else temperature
        )
        if effective_temp is not None:
            payload["temperature"] = effective_temp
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

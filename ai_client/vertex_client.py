from __future__ import annotations

import os
from contextlib import nullcontext
from pathlib import Path

from google import genai
from google.genai import types

from .base import BaseAIClient
from .rate_limiter import VertexRateLimiter, get_global_vertex_limiter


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


class VertexAIClient(BaseAIClient):
    """AI client gọi Vertex AI (Google Cloud Platform) qua google-genai SDK.

    Hỗ trợ:
    - Tự động áp dụng ``VertexRateLimiter`` (truyền trực tiếp hoặc limiter toàn cục) để
      giới hạn RPM, concurrency, giãn cách jitter và circuit breaker chống spam GCP.
    - Hỗ trợ cả xác thực chuẩn Vertex AI ADC (``VERTEX_USE_ADC=true`` + ``project``/``location``)
      lẫn Vertex AI Express API Key (``GEMINI_PLATFORM_API_KEY``).
    - Timeout HTTP tường minh tránh treo luồng vô hạn.
    """

    def __init__(
        self,
        env_path: str = ".env",
        rate_limiter: VertexRateLimiter | None = None,
        timeout_seconds: float = 120.0,
    ) -> None:
        env = _load_env(env_path)
        self._rate_limiter = rate_limiter
        self.timeout_seconds = timeout_seconds

        use_adc = (
            os.environ.get("VERTEX_USE_ADC") or env.get("VERTEX_USE_ADC", "")
        ).strip().lower() in ("1", "true", "yes")
        self.project = os.environ.get("PLATFORM_PROJECT") or env.get("PLATFORM_PROJECT", "")
        self.location = (
            os.environ.get("VERTEX_LOCATION") or env.get("VERTEX_LOCATION") or "global"
        )
        self.api_key = os.environ.get("GEMINI_PLATFORM_API_KEY") or env.get(
            "GEMINI_PLATFORM_API_KEY", ""
        )

        http_options = types.HttpOptions(timeout=max(1000, int(timeout_seconds * 1000)))
        if use_adc and self.project:
            self.auth_mode = "adc"
            self.client = genai.Client(
                vertexai=True,
                project=self.project,
                location=self.location,
                http_options=http_options,
            )
        else:
            if not self.api_key:
                raise KeyError(
                    "Thiếu GEMINI_PLATFORM_API_KEY trong .env (hoặc bật VERTEX_USE_ADC=true kèm PLATFORM_PROJECT)."
                )
            self.auth_mode = "api_key"
            self.client = genai.Client(
                vertexai=True,
                api_key=self.api_key,
                http_options=http_options,
            )

    def _active_limiter(self) -> VertexRateLimiter | None:
        return self._rate_limiter if self._rate_limiter is not None else get_global_vertex_limiter()

    def embed(
        self,
        texts: str | list[str],
        model: str = "gemini-embedding-001",
    ) -> list[list[float]]:
        limiter = self._active_limiter()
        ctx = limiter.acquire(kind="embed") if limiter is not None else nullcontext()
        with ctx:
            response = self.client.models.embed_content(model=model, contents=texts)
        return [emb.values for emb in response.embeddings]

    def generate(
        self,
        prompt: str,
        model: str = "gemini-3.1-flash-lite",
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        config_kwargs: dict[str, float | int] = {}
        if temperature is not None:
            config_kwargs["temperature"] = temperature
        if max_output_tokens is not None:
            config_kwargs["max_output_tokens"] = max_output_tokens
        config = types.GenerateContentConfig(**config_kwargs) if config_kwargs else None

        limiter = self._active_limiter()
        ctx = limiter.acquire(kind="generate") if limiter is not None else nullcontext()
        with ctx:
            response = self.client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )
        return response.text or ""

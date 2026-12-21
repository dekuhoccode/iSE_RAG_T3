from __future__ import annotations

import os
from contextlib import nullcontext
from pathlib import Path

from google import genai
from google.genai import types

from .base import BaseAIClient
from .rate_limiter import VertexRateLimiter, get_global_vertex_limiter


DEFAULT_GEN_MODEL = "gemini-2.5-flash-lite"
DEFAULT_JUDGE_MODEL = "gemini-3.8-flash"
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
VALID_ROLES: frozenset[str] = frozenset({"gen", "judge", "embed"})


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


def _get_env_value(key: str, env: dict[str, str]) -> str:
    return (os.environ.get(key) or env.get(key, "")).strip()


def get_configured_model(env_key: str, fallback: str, env_path: str = ".env") -> str:
    """Đọc tên model mặc định từ biến môi trường hoặc .env, nếu trống trả về fallback."""
    return _get_env_value(env_key, _load_env(env_path)) or fallback


def _resolve_ai_studio_api_key(
    role: str,
    env: dict[str, str],
    explicit_api_key: str | None = None,
) -> str:
    """Trả về Google AI Studio API key tương ứng với vai trò ('gen', 'judge', 'embed')."""
    normalized_role = role.strip().lower()
    if normalized_role not in VALID_ROLES:
        raise ValueError(
            f"role không hợp lệ: '{role}'. Chỉ chấp nhận: {sorted(VALID_ROLES)}."
        )
    if explicit_api_key and explicit_api_key.strip():
        return explicit_api_key.strip()

    if normalized_role == "gen":
        candidates = ("GEMINI_GEN_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")
    elif normalized_role == "judge":
        # Không fallback sang GEMINI_GEN_API_KEY để tránh âm thầm dùng nhầm quota Gen
        candidates = ("GEMINI_JUDGE_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")
    else:
        candidates = (
            "GEMINI_EMBEDDING_API_KEY",
            "GEMINI_GEN_API_KEY",
            "GEMINI_JUDGE_API_KEY",
            "GEMINI_API_KEY",
            "GOOGLE_API_KEY",
        )

    for key_name in candidates:
        value = _get_env_value(key_name, env)
        if value:
            return value
    return ""


def _missing_key_message(role: str) -> str:
    if role == "gen":
        return "Thiếu GEMINI_GEN_API_KEY (Google AI Studio API Key cho model gen) trong .env."
    if role == "judge":
        return "Thiếu GEMINI_JUDGE_API_KEY (Google AI Studio API Key cho model judge) trong .env."
    return (
        "Thiếu GEMINI_EMBEDDING_API_KEY hoặc GEMINI_GEN_API_KEY "
        "(Google AI Studio API Key cho embedding) trong .env."
    )


class VertexAIClient(BaseAIClient):
    """AI client gọi Gemini qua Google AI Studio (mặc định, tách key gen/judge) hoặc Vertex AI.

    Hỗ trợ:
    - Tách API key theo vai trò ``role`` (``"gen"``, ``"judge"``, ``"embed"``) khi dùng Google AI Studio
      (``GEMINI_GEN_API_KEY``, ``GEMINI_JUDGE_API_KEY``, tùy chọn ``GEMINI_EMBEDDING_API_KEY``).
    - Tự động áp dụng ``VertexRateLimiter`` (truyền trực tiếp hoặc limiter toàn cục).
    - Vẫn tương thích ngược với Vertex AI ADC (``VERTEX_USE_ADC=true`` + ``PLATFORM_PROJECT``)
      và Vertex AI Express API Key (``GEMINI_PLATFORM_API_KEY``).
    - Timeout HTTP tường minh tránh treo luồng vô hạn.
    """

    def __init__(
        self,
        env_path: str = ".env",
        rate_limiter: VertexRateLimiter | None = None,
        timeout_seconds: float = 120.0,
        role: str = "gen",
        api_key: str | None = None,
        use_vertexai: bool | None = None,
    ) -> None:
        normalized_role = role.strip().lower()
        if normalized_role not in VALID_ROLES:
            raise ValueError(
                f"role không hợp lệ: '{role}'. Chỉ chấp nhận: {sorted(VALID_ROLES)}."
            )
        self.role = normalized_role

        env = _load_env(env_path)
        self._rate_limiter = rate_limiter
        self.timeout_seconds = timeout_seconds

        use_adc = _get_env_value("VERTEX_USE_ADC", env).lower() in ("1", "true", "yes")
        self.project = _get_env_value("PLATFORM_PROJECT", env)
        self.location = _get_env_value("VERTEX_LOCATION", env) or "global"

        http_options = types.HttpOptions(timeout=max(1000, int(timeout_seconds * 1000)))

        ai_studio_key = _resolve_ai_studio_api_key(
            self.role, env, explicit_api_key=api_key
        )
        vertex_api_key = (
            (api_key or "").strip() if use_vertexai is True else ""
        ) or _get_env_value("GEMINI_PLATFORM_API_KEY", env)

        if use_vertexai is not False and use_adc and self.project:
            self.api_key = ""
            self.auth_mode = "vertex_adc"
            self.client = genai.Client(
                vertexai=True,
                project=self.project,
                location=self.location,
                http_options=http_options,
            )
        elif use_vertexai is not True and ai_studio_key:
            self.api_key = ai_studio_key
            self.auth_mode = "ai_studio"
            self.client = genai.Client(
                vertexai=False,
                api_key=self.api_key,
                http_options=http_options,
            )
        elif use_vertexai is not False and vertex_api_key:
            self.api_key = vertex_api_key
            self.auth_mode = "vertex_api_key"
            self.client = genai.Client(
                vertexai=True,
                api_key=self.api_key,
                http_options=http_options,
            )
        else:
            raise KeyError(_missing_key_message(self.role))

    def _active_limiter(self) -> VertexRateLimiter | None:
        return self._rate_limiter if self._rate_limiter is not None else get_global_vertex_limiter()

    def embed(
        self,
        texts: str | list[str],
        model: str = DEFAULT_EMBEDDING_MODEL,
    ) -> list[list[float]]:
        limiter = self._active_limiter()
        ctx = limiter.acquire(kind="embed") if limiter is not None else nullcontext()
        with ctx:
            response = self.client.models.embed_content(model=model, contents=texts)
        return [emb.values for emb in response.embeddings]

    def generate(
        self,
        prompt: str,
        model: str = DEFAULT_GEN_MODEL,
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
        call_kind = "judge" if self.role == "judge" else "generate"
        ctx = limiter.acquire(kind=call_kind) if limiter is not None else nullcontext()
        with ctx:
            response = self.client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )
        return response.text or ""


GeminiAIClient = VertexAIClient

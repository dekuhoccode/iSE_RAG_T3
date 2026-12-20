from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

import httpx

from .base import BaseAIClient

_MODEL_ALIASES: dict[str, str] = {
    "qwen3-8b": "qwen3:8b",
    "qwen3:8b": "qwen3:8b",
}


def _normalize_model_key(name: str) -> str:
    """Chuẩn hóa tên model về dạng chữ thường chỉ gồm chữ và số để so khớp linh hoạt giữa Ollama/vLLM."""
    return re.sub(r"[^a-z0-9]+", "", name.strip().lower())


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
    """AI client gọi Qwen qua OpenAI-compatible API endpoint (Ollama / vLLM / SGLang / LM Studio)."""

    DEFAULT_MODEL = "qwen3:8b"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        default_model: str = DEFAULT_MODEL,
        timeout: float = 180.0,
        env_path: str = ".env",
        max_connections: int = 32,
        extra_body: dict[str, Any] | None = None,
    ) -> None:
        env = _load_env(env_path)
        self.api_key = api_key if api_key is not None else env.get("QWEN_API_KEY", "")
        raw_base = base_url if base_url is not None else env.get("QWEN_BASE_URL", "")
        if not raw_base:
            raise KeyError("Thiếu QWEN_BASE_URL trong .env hoặc tham số base_url.")
        self.base_url = raw_base.rstrip("/")
        self.default_model = self._resolve_model(default_model)
        self.extra_body = dict(extra_body) if extra_body else None

        headers = {
            "Content-Type": "application/json",
            "ngrok-skip-browser-warning": "true",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        limits = httpx.Limits(
            max_connections=max(16, int(max_connections)),
            max_keepalive_connections=max(8, int(max_connections)),
        )
        self.client = httpx.Client(
            base_url=self.base_url,
            headers=headers,
            timeout=timeout,
            limits=limits,
        )

    @staticmethod
    def _resolve_model(model: str) -> str:
        return _MODEL_ALIASES.get(model.strip().lower(), model.strip())

    def close(self) -> None:
        """Đóng HTTP connection pool."""
        self.client.close()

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

    def resolve_server_model(self, requested_model: str) -> tuple[str, list[str]]:
        """Đối chiếu tên model yêu cầu với `/models` của server (hỗ trợ cả Ollama `qwen3:14b` lẫn vLLM `Qwen/Qwen3-14B`)."""
        req = requested_model.strip()
        available = self.list_models()
        if not available:
            return self._resolve_model(req), available

        # 1. Khớp chính xác tuyệt đối
        if req in available:
            return req, available

        # 2. Khớp không phân biệt hoa thường
        req_lower = req.lower()
        for m in available:
            if m.lower() == req_lower:
                return m, available

        # 3. Khớp alias đã định nghĩa
        aliased = self._resolve_model(req)
        if aliased in available:
            return aliased, available

        # 4. Khớp chuẩn hóa (vd: 'qwen3-14b' <-> 'qwen3:14b' hoặc 'Qwen/Qwen3-14B' phần basename)
        req_norm = _normalize_model_key(req)
        for m in available:
            if _normalize_model_key(m) == req_norm:
                return m, available
        for m in available:
            tail = m.split("/")[-1]
            if _normalize_model_key(tail) == req_norm:
                return m, available

        # 5. Khớp tiền tố trên basename (vd: 'qwen3-14b' -> 'Qwen/Qwen3-14B-Instruct')
        for m in available:
            tail = m.split("/")[-1]
            if _normalize_model_key(tail).startswith(req_norm):
                return m, available

        # Không tìm thấy model khớp trên server
        return req, available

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

    def generate_with_meta(
        self,
        prompt: str,
        model: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        extra_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Sinh văn bản và trả về đầy đủ metadata (content, reasoning_content, finish_reason, usage, latency_sec)."""
        resolved_model = self._resolve_model(model) if model else self.default_model
        payload: dict[str, Any] = {
            "model": resolved_model,
            "messages": [{"role": "user", "content": prompt}],
        }
        if temperature is not None:
            payload["temperature"] = float(temperature)
        if max_output_tokens is not None:
            payload["max_tokens"] = int(max_output_tokens)

        merged_extra = dict(self.extra_body or {})
        if extra_body:
            merged_extra.update(extra_body)
        if merged_extra:
            payload.update(merged_extra)

        t0 = time.perf_counter()
        response = self.client.post("/chat/completions", json=payload)
        latency_sec = time.perf_counter() - t0
        response.raise_for_status()
        data = response.json()

        choices = data.get("choices") or []
        first_choice = choices[0] if choices and isinstance(choices[0], dict) else {}
        message = first_choice.get("message") or {}
        text = str(message.get("content") or "")
        reasoning = str(
            message.get("reasoning_content")
            or message.get("reasoning")
            or ""
        )
        finish_reason = str(first_choice.get("finish_reason") or "")
        usage_raw = data.get("usage") or {}
        usage = {
            "prompt_tokens": usage_raw.get("prompt_tokens"),
            "completion_tokens": usage_raw.get("completion_tokens"),
            "total_tokens": usage_raw.get("total_tokens"),
        }
        return {
            "text": text,
            "reasoning_content": reasoning,
            "finish_reason": finish_reason,
            "usage": usage,
            "model_returned": str(data.get("model") or resolved_model),
            "latency_sec": round(latency_sec, 4),
            "http_status": response.status_code,
        }

    def generate(
        self,
        prompt: str,
        model: str = DEFAULT_MODEL,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> str:
        meta = self.generate_with_meta(
            prompt=prompt,
            model=model,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        return str(meta["text"])

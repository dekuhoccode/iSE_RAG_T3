from pathlib import Path

from google import genai
from google.genai import types

from .base import BaseAIClient


def _load_env(env_path: str = ".env") -> dict[str, str]:
    env: dict[str, str] = {}
    for line in Path(env_path).read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            key, val = line.split("=", 1)
            env[key.strip()] = val.strip()
    return env


class VertexAIClient(BaseAIClient):
    """AI client gọi Vertex AI (Google Cloud Platform) qua google-genai SDK."""

    def __init__(self, env_path: str = ".env") -> None:
        env = _load_env(env_path)
        self.api_key = env["GEMINI_PLATFORM_API_KEY"]
        self.project = env["PLATFORM_PROJECT"]
        self.client = genai.Client(vertexai=True, api_key=self.api_key)

    def embed(
        self,
        texts: str | list[str],
        model: str = "gemini-embedding-001",
    ) -> list[list[float]]:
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
        response = self.client.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )
        return response.text or ""

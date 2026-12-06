from pathlib import Path

from google import genai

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
        model: str = "gemini-3-flash-preview",
    ) -> str:
        response = self.client.models.generate_content(model=model, contents=prompt)
        return response.text

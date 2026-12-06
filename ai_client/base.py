from abc import ABC, abstractmethod


class BaseAIClient(ABC):
    """Lớp abstraction cho AI client."""

    @abstractmethod
    def embed(self, texts: str | list[str], model: str) -> list[list[float]]:
        """Tạo vector embedding từ văn bản."""

    @abstractmethod
    def generate(self, prompt: str, model: str) -> str:
        """Sinh văn bản từ tên model và prompt."""

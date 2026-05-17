from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModelRequest:
    model: str
    prompt: str
    endpoint: str
    stream: bool = False
    options: dict[str, Any] = field(default_factory=dict)


@dataclass
class ModelResponse:
    status: str
    provider: str
    model: str
    response: str | None = None
    error: str | None = None


class BaseModelProvider:
    provider_name = "base"

    def list_models(self, endpoint: str) -> list[str]:
        return []

    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            status="not_implemented",
            provider=self.provider_name,
            model=request.model,
            error=f"{self.provider_name} provider is not implemented yet.",
        )

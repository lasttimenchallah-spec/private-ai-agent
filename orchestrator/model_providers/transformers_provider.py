from __future__ import annotations

from orchestrator.model_providers.base_provider import (
    BaseModelProvider,
    ModelRequest,
    ModelResponse,
)


class TransformersProvider(BaseModelProvider):
    provider_name = "transformers"

    def generate(self, request: ModelRequest) -> ModelResponse:
        return ModelResponse(
            status="not_implemented",
            provider=self.provider_name,
            model=request.model,
            error="Transformers local runtime is a planned backend. Configure later when local model path and runtime are selected.",
        )

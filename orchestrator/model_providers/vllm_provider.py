from __future__ import annotations

from orchestrator.model_providers.openai_compatible_provider import OpenAICompatibleProvider


class VLLMProvider(OpenAICompatibleProvider):
    provider_name = "vllm"

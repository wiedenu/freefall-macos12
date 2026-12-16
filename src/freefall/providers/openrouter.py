"""OpenRouter: one key, most models. Any model id OpenRouter lists works,
e.g. openrouter:google/gemini-3.1-flash-lite or openrouter:qwen/qwen2.5-vl-72b-instruct."""

from __future__ import annotations

from typing import AsyncIterator, Sequence

from .base import Frame, Message, ProviderError, ToolSpec
from .openai_compatible import OpenAICompatibleProvider


class OpenRouterProvider(OpenAICompatibleProvider):
    vendor = "openrouter"
    # Some models (e.g. google/gemini-3.8-flash) answer HTTP 400 "Reasoning is
    # mandatory for this endpoint" when reasoning is switched off. Set after
    # that answer: later calls ask for a little reasoning instead.
    reasoning_required = False

    def headers(self) -> dict[str, str]:
        if not self._key:
            raise ProviderError("no OpenRouter API key (set OPENROUTER_API_KEY)")
        h = super().headers()
        h["x-title"] = "Freefall"
        return h

    def payload(self, messages: list[Message], images: Sequence[Frame], max_tokens: int) -> dict:
        p = super().payload(messages, images, max_tokens)
        if self.reasoning_required:
            # Low effort, tokens not returned. They count against max_tokens, so leave room.
            p["reasoning"] = {"effort": "low", "exclude": True}
            p["max_tokens"] = max(max_tokens, 2000)
        else:
            # Keep latency low: no reasoning tokens unless the model requires them.
            p["reasoning"] = {"enabled": False}
        p["usage"] = {"include": True}
        return p

    async def stream(
        self,
        messages: list[Message],
        *,
        images: Sequence[Frame] = (),
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 800,
    ) -> AsyncIterator[str]:
        started = False
        try:
            async for text in super().stream(messages, images=images, tools=tools, max_tokens=max_tokens):
                started = True
                yield text
            return
        except ProviderError as exc:
            if started or self.reasoning_required or "reasoning is mandatory" not in str(exc).lower():
                raise
            self.reasoning_required = True
        # Nothing was streamed yet, so asking again cannot repeat or lose output.
        async for text in super().stream(messages, images=images, tools=tools, max_tokens=max_tokens):
            yield text


async def list_models(base_url: str = "https://openrouter.ai/api/v1") -> list[dict]:
    """Public model list (no key needed)."""
    from ._http import client

    resp = await client(base_url).get(f"{base_url}/models")
    resp.raise_for_status()
    return resp.json().get("data", [])


def create(model: str, config) -> OpenRouterProvider:
    return OpenRouterProvider(model, config.api_key("openrouter"), config.base_url("openrouter"))

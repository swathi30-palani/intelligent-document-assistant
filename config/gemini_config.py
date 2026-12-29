"""Google Gemini configuration."""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import get_settings, is_placeholder


@dataclass(frozen=True)
class GeminiConfig:
    api_key: str
    model: str
    temperature: float
    max_output_tokens: int

    @property
    def is_configured(self) -> bool:
        return not is_placeholder(self.api_key)


def get_gemini_config() -> GeminiConfig:
    s = get_settings()
    return GeminiConfig(
        api_key=s.gemini_api_key,
        model=s.gemini_model,
        temperature=s.gemini_temperature,
        max_output_tokens=s.gemini_max_output_tokens,
    )

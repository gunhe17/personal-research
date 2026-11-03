from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import ProviderUnknownError


@dataclass(frozen=True, kw_only=True)
class Provider(CoreValueObject):
    _value: str

    # hint
    _catalog: ClassVar[dict[str, dict]] = {
        "openai": {
            "label": "OpenAI",
            "cli": "Codex CLI",
            "runner": "codex",
            "variable": "CODEX_API_KEY",
            "models": (
                ("gpt-5.6-terra", "GPT-5.6-Terra"),
                ("gpt-5.6-luna", "GPT-5.6-Luna"),
                ("gpt-6-astra", "GPT-6-Astra"),
                ("gpt-6-sol", "GPT-6-Sol"),
                ("gpt-6-luna", "GPT-6-Luna"),
                ("gpt-6.1-sol", "GPT-6.1-Sol"),
            ),
        },
        "anthropic": {
            "label": "Anthropic",
            "cli": "Claude Code CLI",
            "runner": "claude",
            "variable": "ANTHROPIC_API_KEY",
            "models": (
                ("claude-opus-5-5", "Claude Opus 5.5"),
                ("claude-sonnet-5-5", "Claude Sonnet 5.5"),
                ("claude-fable-5-1", "Claude Fable 5.1"),
                ("claude-haiku-4-5-20251001", "Claude Haiku 4.5"),
            ),
        },
        "xai": {
            "label": "xAI",
            "cli": "Grok CLI",
            "runner": "grok",
            "variable": "XAI_API_KEY",
            "models": (
                ("grok-4.7", "Grok 4.7"),
                ("grok-4.7-build-fast", "Grok 4.7 Build Fast"),
                ("grok-4.6", "Grok 4.6"),
                ("grok-4.5", "Grok 4.5"),
            ),
        },
    }

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Provider":
        # format
        if not isinstance(value, str) or value not in cls._catalog:
            raise ProviderUnknownError()

        return cls(_value=value, by_factory=True)

    @classmethod
    def all(cls) -> list["Provider"]:
        return [
            cls.from_str(id) for id in cls._catalog
        ]

    # #
    # query

    def to_str(self) -> str:
        return self._value

    def label(self) -> str:
        return self._catalog[self._value]["label"]

    def cli(self) -> str:
        return self._catalog[self._value]["cli"]

    def runner(self) -> str:
        return self._catalog[self._value]["runner"]

    def variable(self) -> str:
        return self._catalog[self._value]["variable"]

    def models(self) -> list[dict]:
        return [
            {"id": id, "label": label} for id, label in self._catalog[self._value]["models"]
        ]

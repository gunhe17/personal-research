from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError

from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.version import Version


@dataclass(frozen=True, kw_only=True)
class Editions(CoreValueObject):
    _items: tuple[tuple[str, int], ...]

    # #
    # factory

    @classmethod
    def from_dict(cls, value) -> "Editions":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Editions")

        # format
        items = tuple(
            sorted(
                (Language.from_str(key).to_str(), Version.from_int(number).to_int())
                for key, number in value.items()
            )
        )
        if len(dict(items)) != len(items):
            raise InvalidFormatError("Editions")

        return cls(_items=items, by_factory=True)

    # #
    # evolve

    def with_version(self, *, language: Language, version: Version) -> "Editions":
        return Editions.from_dict({**self.to_dict(), language.to_str(): version.to_int()})

    # #
    # query

    def version(self, *, language: Language) -> int:
        return self.to_dict().get(language.to_str(), 0)

    def languages(self) -> list[str]:
        return [
            language for language, _ in self._items
        ]

    def to_dict(self) -> dict:
        return dict(self._items)

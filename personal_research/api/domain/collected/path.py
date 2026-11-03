from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Path(CoreValueObject):
    _value: str

    # hint
    _kinds: ClassVar[tuple[str, ...]] = ("document", "paper", "repository", "video")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Path":
        # type
        if not isinstance(value, str):
            raise InvalidError("Path")

        # format
        if not value.strip() or value.startswith("/"):
            raise InvalidFormatError("Path")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

    def name(self) -> str:
        return self._value.rsplit("/", 1)[-1]

    def is_document(self) -> bool:
        return self._value.endswith((".md", ".html"))

    @classmethod
    def kinds(cls) -> list[str]:
        return list(cls._kinds)

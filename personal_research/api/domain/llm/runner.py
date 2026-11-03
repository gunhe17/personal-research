from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Runner(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("codex", "claude", "grok")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Runner":
        # type
        if not isinstance(value, str):
            raise InvalidError("Runner")

        # format
        if value not in cls._allowed_list:
            raise InvalidFormatError("Runner")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

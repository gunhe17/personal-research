from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Attempts(CoreValueObject):
    _value: int

    # #
    # factory

    @classmethod
    def from_int(cls, value) -> "Attempts":
        # type
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidError("Attempts")

        # range
        if value < 0:
            raise InvalidFormatError("Attempts")

        return cls(_value=value, by_factory=True)

    @classmethod
    def zero(cls) -> "Attempts":
        return cls.from_int(0)

    # #
    # command

    def increment(self) -> "Attempts":
        return Attempts.from_int(self._value + 1)

    # #
    # query

    def to_int(self) -> int:
        return self._value

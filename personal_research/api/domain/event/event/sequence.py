from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Sequence(CoreValueObject):
    _value: int

    # #
    # factory

    @classmethod
    def from_int(cls, value) -> "Sequence":
        # type
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidError("Sequence")

        # range
        if value < 1:
            raise InvalidFormatError("Sequence")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_int(self) -> int:
        return self._value

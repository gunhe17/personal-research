from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Version(CoreValueObject):
    _value: int

    # #
    # factory

    @classmethod
    def from_int(cls, value) -> "Version":
        # type
        if not isinstance(value, int) or isinstance(value, bool):
            raise InvalidError("Version")

        # range
        if value < 1:
            raise InvalidFormatError("Version")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_int(self) -> int:
        return self._value

    def next(self) -> "Version":
        return Version.from_int(self._value + 1)

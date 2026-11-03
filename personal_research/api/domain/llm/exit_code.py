from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class ExitCode(CoreValueObject):
    _value: int

    # #
    # factory

    @classmethod
    def from_int(cls, value) -> "ExitCode":
        # type
        if not isinstance(value, int) or isinstance(value, bool):
            raise InvalidError("ExitCode")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_int(self) -> int:
        return self._value

from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Command(CoreValueObject):
    _value: tuple[str, ...]

    # #
    # factory

    @classmethod
    def from_list(cls, value) -> "Command":
        # type
        if not isinstance(value, list) or not all(isinstance(part, str) for part in value):
            raise InvalidError("Command")

        return cls(_value=tuple(value), by_factory=True)

    # #
    # query

    def to_list(self) -> list[str]:
        return list(self._value)

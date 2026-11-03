from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Title(CoreValueObject):
    _value: str

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Title":
        # type
        if not isinstance(value, str):
            raise InvalidError("Title")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

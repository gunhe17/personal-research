from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Url(CoreValueObject):
    _value: str

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Url":
        # type
        if not isinstance(value, str):
            raise InvalidError("Url")

        # format
        if not value.strip():
            raise InvalidFormatError("Url")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

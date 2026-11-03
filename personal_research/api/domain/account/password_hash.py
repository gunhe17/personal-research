from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class PasswordHash(CoreValueObject):
    _value: str

    # hint
    _sensitivity: ClassVar[str] = "secret"

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "PasswordHash":
        # type
        if not isinstance(value, str):
            raise InvalidError("PasswordHash")

        # format
        if not value:
            raise InvalidFormatError("PasswordHash")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

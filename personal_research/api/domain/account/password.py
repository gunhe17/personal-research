from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, PasswordTooShortError


@dataclass(frozen=True, kw_only=True)
class Password(CoreValueObject):
    _value: str

    # hint
    _min_length: ClassVar[int] = 8
    _sensitivity: ClassVar[str] = "secret"

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Password":
        # type
        if not isinstance(value, str):
            raise InvalidError("Password")

        # length
        if len(value) < cls._min_length:
            raise PasswordTooShortError(minimum=cls._min_length)

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

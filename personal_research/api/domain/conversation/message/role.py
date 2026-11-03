from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Role(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("user", "assistant")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Role":
        # type
        if not isinstance(value, str):
            raise InvalidError("Role")

        # format
        if value not in cls._allowed_list:
            raise InvalidFormatError("Role")

        return cls(_value=value, by_factory=True)

    @classmethod
    def user(cls) -> "Role":
        return cls.from_str("user")

    @classmethod
    def assistant(cls) -> "Role":
        return cls.from_str("assistant")

    # #
    # query

    def to_str(self) -> str:
        return self._value

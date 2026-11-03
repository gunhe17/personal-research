from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class ActorType(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("person", "system")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "ActorType":
        # type
        if not isinstance(value, str):
            raise InvalidError("ActorType")

        # format
        if value not in cls._allowed_list:
            raise InvalidFormatError("ActorType")

        return cls(_value=value, by_factory=True)

    @classmethod
    def person(cls) -> "ActorType":
        return cls.from_str("person")

    # #
    # query

    def to_str(self) -> str:
        return self._value

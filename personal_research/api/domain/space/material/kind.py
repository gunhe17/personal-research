from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Kind(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("plan", "lesson", "note", "log")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Kind":
        # type
        if not isinstance(value, str):
            raise InvalidError("Kind")

        # format
        if value not in cls._allowed_list:
            raise InvalidFormatError("Kind")

        return cls(_value=value, by_factory=True)

    @classmethod
    def plan(cls) -> "Kind":
        return cls.from_str("plan")

    # #
    # query

    def is_plan(self) -> bool:
        return self._value == "plan"

    def rank(self) -> int:
        return self._allowed_list.index(self._value)

    def to_str(self) -> str:
        return self._value

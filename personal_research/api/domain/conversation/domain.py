from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Domain(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("agent", "space")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Domain":
        # type
        if not isinstance(value, str):
            raise InvalidError("Domain")

        # format
        if value not in cls._allowed_list:
            raise InvalidFormatError("Domain")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def is_space(self) -> bool:
        return self._value == "space"

    def to_str(self) -> str:
        return self._value

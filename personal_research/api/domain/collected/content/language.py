from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Language(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("eng", "kor")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Language":
        # type
        if not isinstance(value, str):
            raise InvalidError("Language")

        # value
        if value not in cls._allowed_list:
            raise InvalidFormatError("Language")

        return cls(_value=value, by_factory=True)

    @classmethod
    def eng(cls) -> "Language":
        return cls.from_str("eng")

    @classmethod
    def kor(cls) -> "Language":
        return cls.from_str("kor")

    # #
    # query

    def to_str(self) -> str:
        return self._value

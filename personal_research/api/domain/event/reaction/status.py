from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Status(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("pending", "claimed", "succeeded", "failed")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Status":
        # type
        if not isinstance(value, str):
            raise InvalidError("Status")

        # format
        if value not in cls._allowed_list:
            raise InvalidFormatError("Status")

        return cls(_value=value, by_factory=True)

    @classmethod
    def pending(cls) -> "Status":
        return cls.from_str("pending")

    @classmethod
    def claimed(cls) -> "Status":
        return cls.from_str("claimed")

    @classmethod
    def succeeded(cls) -> "Status":
        return cls.from_str("succeeded")

    @classmethod
    def failed(cls) -> "Status":
        return cls.from_str("failed")

    # #
    # query

    def to_str(self) -> str:
        return self._value

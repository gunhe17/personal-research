from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Moment(CoreValueObject):
    _value: datetime

    # #
    # factory

    @classmethod
    def from_datetime(cls, value) -> "Moment":
        # type
        if not isinstance(value, datetime):
            raise InvalidError("Moment")

        # format
        if value.tzinfo is None:
            raise InvalidFormatError("Moment")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value.isoformat()

    def to_datetime(self) -> datetime:
        return self._value

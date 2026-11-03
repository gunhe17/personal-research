from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class FinishedAt(CoreValueObject):
    _value: datetime

    # #
    # factory

    @classmethod
    def from_datetime(cls, value) -> "FinishedAt":
        # type
        if not isinstance(value, datetime):
            raise InvalidError("FinishedAt")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value.astimezone(timezone.utc).replace(microsecond=0).isoformat()

    def to_datetime(self) -> datetime:
        return self._value

from __future__ import annotations

import json
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Value(CoreValueObject):
    _value: str

    # #
    # factory

    @classmethod
    def from_dict(cls, value) -> "Value":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Value")

        return cls(_value=json.dumps(value, ensure_ascii=False, sort_keys=True), by_factory=True)

    # #
    # query

    def to_dict(self) -> dict:
        return json.loads(self._value)

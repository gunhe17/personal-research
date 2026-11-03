from __future__ import annotations

import json
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Content(CoreValueObject):
    _value: str

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Content":
        # type
        if not isinstance(value, str):
            raise InvalidError("Content")

        return cls(_value=value, by_factory=True)

    @classmethod
    def from_dict(cls, value) -> "Content":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Content")

        return cls(_value=json.dumps(value, ensure_ascii=False), by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

    def to_dict(self) -> dict:
        return json.loads(self._value)

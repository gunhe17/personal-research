from __future__ import annotations

import re
from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Kind(CoreValueObject):
    _value: str

    # hint
    _pattern: ClassVar[str] = r"(openai|anthropic|xai)(_(plan_key|api_key)(_[2-9]|_[1-9][0-9]+)?)?"

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Kind":
        # type
        if not isinstance(value, str):
            raise InvalidError("Kind")

        # format
        if not re.fullmatch(cls._pattern, value):
            raise InvalidFormatError("Kind")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

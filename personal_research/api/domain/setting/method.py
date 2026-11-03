from __future__ import annotations

import re
from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Method(CoreValueObject):
    _value: str

    # hint
    _pattern: ClassVar[str] = r"(plan_key|api_key)(_[2-9]|_[1-9][0-9]+)?"
    _labels: ClassVar[dict[str, str]] = {"plan_key": "Plan login", "api_key": "API key"}

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Method":
        # type
        if not isinstance(value, str):
            raise InvalidError("Method")

        # format
        if not re.fullmatch(cls._pattern, value):
            raise InvalidFormatError("Method")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

    def type(self) -> str:
        return "plan_key" if self._value.startswith("plan_key") else "api_key"

    def label(self) -> str:
        number = self._value.removeprefix(self.type()).lstrip("_")

        return f"{self._labels[self.type()]} {number}".strip()

    def is_plan(self) -> bool:
        return self.type() == "plan_key"

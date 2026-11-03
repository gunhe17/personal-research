from __future__ import annotations

import re
from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Fingerprint(CoreValueObject):
    _value: str

    # hint
    _pattern: ClassVar[str] = r"^[0-9a-f]{64}$"
    _sensitivity: ClassVar[str] = "secret"

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Fingerprint":
        # type
        if not isinstance(value, str):
            raise InvalidError("Fingerprint")

        # format
        if not re.match(cls._pattern, value):
            raise InvalidFormatError("Fingerprint")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

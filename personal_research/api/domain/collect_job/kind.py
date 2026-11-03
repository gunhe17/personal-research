from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Kind(CoreValueObject):
    _value: str

    # hint
    _labels: ClassVar[dict[str, str]] = {
        "paper": "arXiv paper",
        "x": "X article",
        "repo": "GitHub repository card",
        "repo-doc": "GitHub document",
        "video": "YouTube transcript",
        "web": "Web document",
        "existing": "Already collected",
    }

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Kind":
        # type
        if not isinstance(value, str):
            raise InvalidError("Kind")

        # value
        if value not in cls._labels:
            raise InvalidFormatError("Kind")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

    def label(self) -> str:
        return self._labels[self._value]

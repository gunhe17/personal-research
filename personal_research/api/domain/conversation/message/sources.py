from __future__ import annotations

import json
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Sources(CoreValueObject):
    _text: str

    # #
    # factory

    @classmethod
    def from_json(cls, value) -> "Sources":
        # type
        if not isinstance(value, list):
            raise InvalidError("Sources")

        # normalize
        try:
            text = json.dumps(value, ensure_ascii=False)

        except (TypeError, ValueError):
            raise InvalidError("Sources")

        return cls(_text=text, by_factory=True)

    # #
    # query

    def to_json(self) -> list:
        return json.loads(self._text)

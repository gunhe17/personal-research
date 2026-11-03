from __future__ import annotations

import json
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Rich(CoreValueObject):
    _text: str

    # #
    # factory

    @classmethod
    def from_dict(cls, value) -> "Rich":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Rich")

        # normalize
        try:
            text = json.dumps(value, ensure_ascii=False)

        except (TypeError, ValueError):
            raise InvalidError("Rich")

        return cls(_text=text, by_factory=True)

    # #
    # query

    def to_dict(self) -> dict:
        return json.loads(self._text)

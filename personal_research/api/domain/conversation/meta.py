from __future__ import annotations

import json
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Meta(CoreValueObject):
    _text: str

    # #
    # factory

    @classmethod
    def from_dict(cls, value) -> "Meta":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Meta")

        # normalize
        try:
            text = json.dumps(value, ensure_ascii=False)

        except (TypeError, ValueError):
            raise InvalidError("Meta")

        return cls(_text=text, by_factory=True)

    # #
    # evolve

    def with_session(self, *, runner: str, values: dict) -> "Meta":
        found = self.to_dict()
        found[runner] = {**found.get(runner, {}), **values}
        return Meta.from_dict(found)

    # #
    # query

    def session(self, *, runner: str) -> dict:
        return self.to_dict().get(runner) or {}

    def to_dict(self) -> dict:
        return json.loads(self._text)

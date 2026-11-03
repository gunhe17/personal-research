from __future__ import annotations

import time
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Progress(CoreValueObject):
    _items: tuple[tuple[tuple[str, object], ...], ...]

    # #
    # factory

    @classmethod
    def from_list(cls, value) -> "Progress":
        # type
        if not isinstance(value, list):
            raise InvalidError("Progress")

        # format
        if not all(isinstance(item, dict) and isinstance(item.get("type"), str) for item in value):
            raise InvalidFormatError("Progress")

        return cls(_items=tuple(tuple(item.items()) for item in value), by_factory=True)

    # #
    # evolve

    def with_item(self, item: dict) -> "Progress":
        return Progress.from_list([*self.to_list(), {**item, "at": int(time.time() * 1000)}])

    # #
    # query

    def to_list(self) -> list[dict]:
        return [
            dict(item) for item in self._items
        ]

    def outcome(self) -> tuple[str, str | None]:
        merged = {}
        for item in self.to_list():
            if item["type"] in ("done", "error"):
                merged.update(item)

        return merged.get("text") or merged.get("error") or "수집을 마치지 못했습니다.", merged.get("id")

from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Payload(CoreValueObject):
    _items: tuple[tuple[str, object], ...]

    # #
    # factory

    @classmethod
    def from_dict(cls, value) -> "Payload":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Payload")

        # normalize
        # raw dict 는 unhashable 이라 frozen 불변성을 깨므로 방어적으로 복사한다
        items = tuple(sorted(value.items(), key=lambda kv: str(kv[0])))
        return cls(_items=items, by_factory=True)

    # #
    # query

    def to_dict(self) -> dict:
        return dict(self._items)

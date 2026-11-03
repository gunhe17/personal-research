from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError


@dataclass(frozen=True, kw_only=True)
class Meta(CoreValueObject):
    _items: tuple[tuple[str, object], ...]

    # #
    # factory

    @classmethod
    def from_dict(cls, value) -> "Meta":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Meta")

        # normalize
        items = tuple(
            (str(key), item) for key, item in value.items() if item not in (None, "")
        )
        return cls(_items=items, by_factory=True)

    # #
    # query

    def to_dict(self) -> dict:
        return dict(self._items)

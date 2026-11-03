from __future__ import annotations

import re
from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError
from personal_research.api.domain.common.exception import MethodAddDeniedError
from personal_research.api.domain.common.exception import MethodEnabledInvalidError
from personal_research.api.domain.common.exception import MethodNoneEnabledError
from personal_research.api.domain.common.exception import MethodOrderInvalidError
from personal_research.api.domain.common.exception import MethodRemoveDeniedError

from personal_research.api.domain.setting.method import Method


@dataclass(frozen=True, kw_only=True)
class Methods(CoreValueObject):
    _value: tuple[tuple[Method, bool], ...]

    # hint
    _types: ClassVar[tuple[str, ...]] = ("plan_key", "api_key")

    # #
    # factory

    @classmethod
    def from_dict(cls, value) -> "Methods":
        # type
        if not isinstance(value, dict):
            raise InvalidError("Methods")

        # normalize
        listed = value.get("methods") if isinstance(value.get("methods"), list) else []
        unique = {
            item["id"]: item.get("enabled", True) is not False
            for item in listed
            if isinstance(item, dict) and isinstance(item.get("id"), str) and re.fullmatch(Method._pattern, item["id"])
        }
        pairs = tuple(
            (Method.from_str(id), enabled) for id, enabled in unique.items()
        ) or tuple(
            (Method.from_str(type), True) for type in cls._types
        )

        return cls._ranked(pairs=pairs)

    @classmethod
    def _ranked(cls, *, pairs: tuple[tuple[Method, bool], ...]) -> "Methods":
        ranked = tuple(
            pair for pair in pairs if pair[1]
        ) + tuple(
            pair for pair in pairs if not pair[1]
        )

        return cls(_value=ranked, by_factory=True)

    # #
    # evolve

    def with_added(self, type) -> "Methods":
        # format
        if type not in self._types:
            raise MethodAddDeniedError()

        # number
        number = 1
        while self.has(type if number == 1 else f"{type}_{number}"):
            number += 1
        added = Method.from_str(type if number == 1 else f"{type}_{number}")

        return Methods(_value=(*self._value, (added, True)), by_factory=True)

    def with_removed(self, id) -> "Methods":
        # rule
        if not self.has(id) or len(self._value) == 1:
            raise MethodRemoveDeniedError()

        return Methods(
            _value=tuple(
                pair for pair in self._value if pair[0].to_str() != id
            ),
            by_factory=True,
        )

    def with_order(self, order) -> "Methods":
        # rule
        if not isinstance(order, list) or sorted(order) != sorted(self.ids()):
            raise MethodOrderInvalidError()
        found = dict(
            (pair[0].to_str(), pair) for pair in self._value
        )

        return Methods(
            _value=tuple(
                found[id] for id in order
            ),
            by_factory=True,
        )

    def with_enabled(self, enabled) -> "Methods":
        # rule
        if not isinstance(enabled, dict) or not all(self.has(id) and isinstance(on, bool) for id, on in enabled.items()):
            raise MethodEnabledInvalidError()

        return Methods(
            _value=tuple(
                (method, enabled.get(method.to_str(), on)) for method, on in self._value
            ),
            by_factory=True,
        )

    def ranked(self) -> "Methods":
        # rule
        if not any(on for _, on in self._value):
            raise MethodNoneEnabledError()

        return self._ranked(pairs=self._value)

    # #
    # query

    def has(self, id) -> bool:
        return id in self.ids()

    def ids(self) -> list[str]:
        return [
            method.to_str() for method, _ in self._value
        ]

    def items(self) -> list[tuple[Method, bool]]:
        return list(self._value)

    def to_dict(self) -> dict:
        return {
            "methods": [
                {"id": method.to_str(), "enabled": on} for method, on in self._value
            ],
        }

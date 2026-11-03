from __future__ import annotations

from typing import Self
from dataclasses import dataclass, field, fields

from personal_research.api.core.exception import DevelopError as CoreDevelopError


# #
# behaved

@dataclass(frozen=True, kw_only=True)
class Behaved:
    ...


# #
# memory

@dataclass(kw_only=True)
class Memory:
    _stored: set[str] = field(default_factory=set, init=False, repr=False)

    @classmethod
    def initialize(cls, **values) -> Self:
        memory = cls()
        memory.put(**values)
        return memory

    def put(self, **values) -> None:
        for name, value in values.items():
            self._declared(name)
            setattr(self, name, value)
            self._stored.add(name)

    def get(self, name: str):
        self._declared(name)
        if name not in self._stored:
            raise CoreDevelopError(
                message=f"{type(self).__name__}.{name} put 전 get (실제: 아직 저장 안 됨)",
                code=500,
            )
        return getattr(self, name)

    def _declared(self, name: str) -> None:
        if name not in {declared.name for declared in fields(self)} or name.startswith("_"):
            raise CoreDevelopError(
                message=f"{type(self).__name__}.{name} 선언 필요 (허용: Memory 필드)",
                code=500,
            )

from __future__ import annotations

from abc import ABC
from dataclasses import InitVar, dataclass, field
from typing import Generic, TypeVar
from uuid import UUID, uuid4

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.exception import DevelopError as CoreDevelopError
from personal_research.api.core.value_object import Act as CoreAct

E = TypeVar("E", bound=CoreEntity)


# #
# event

@dataclass(frozen=True, kw_only=True)
class Event(ABC, Generic[E]):
    _id: UUID = field(default_factory=uuid4)
    act: CoreAct
    entity: E
    payload: dict

    by_factory: InitVar[bool] = False

    def __post_init__(self, by_factory: bool):
        if not by_factory:
            raise CoreDevelopError(
                message=f"{type(self).__name__} 팩토리로만 생성 가능 (허용: created/read/updated/deleted)",
                code=500,
            )

    def id(self) -> UUID:
        return self._id

from __future__ import annotations

from uuid import UUID
from dataclasses import dataclass

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.event.event.entity_name import EntityName
from personal_research.api.domain.event.event.payload import Payload
from personal_research.api.domain.event.event.sequence import Sequence


@dataclass(frozen=True, kw_only=True)
class Event(CoreEntity):
    event_group_id: UUID
    act: CoreAct
    entity_name: EntityName
    entity_id: UUID
    payload: Payload
    sequence: Sequence | None = None

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        id: UUID,
        event_group_id: UUID,
        act: CoreAct,
        entity_name: EntityName,
        entity_id: UUID,
        payload: Payload,
    ) -> "Event":
        return cls(
            id=id,
            event_group_id=event_group_id,
            act=act,
            entity_name=entity_name,
            entity_id=entity_id,
            payload=payload,
            by_factory=True,
        )

    @classmethod
    def from_emit(cls, *, source: CoreEvent, event_group_id: UUID) -> "Event":
        return cls.new(
            id=source.id(),
            event_group_id=event_group_id,
            act=source.act,
            entity_name=EntityName.from_entity(type(source.entity)),
            entity_id=source.entity.id,
            payload=Payload.from_dict(source.payload),
        )

    # #
    # query

    def to_name(self) -> str:
        return (
            self.entity_name.to_str() +
            "." +
            self.act.to_str()
        )

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "sequence": (
                self.sequence.to_int() if self.sequence else None
            ),
            "event_group_id": str(self.event_group_id),
            "act": self.act.to_str(),
            "entity_name": self.entity_name.to_str(),
            "entity_id": str(self.entity_id),
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "event_group_id": self.event_group_id,
            "act": self.act.to_str(),
            "entity_name": self.entity_name.to_str(),
            "entity_id": self.entity_id,
            "payload": self.payload.to_dict(),
        }

from __future__ import annotations

from uuid import UUID
from dataclasses import dataclass

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.event.name import Name
from personal_research.api.domain.event.actor_type import ActorType


@dataclass(frozen=True, kw_only=True)
class EventGroup(CoreEntity):
    name: Name
    actor_type: ActorType
    actor_account_id: UUID | None = None

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        id: UUID,
        name: Name,
        actor_type: ActorType,
        actor_account_id: UUID | None = None,
    ) -> "EventGroup":
        event_group = cls(
            id=id,
            name=name,
            actor_type=actor_type,
            actor_account_id=actor_account_id,
            by_factory=True,
        )
        return event_group

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "name": self.name.to_str(),
            "actor_account_id": (
                str(self.actor_account_id) if self.actor_account_id else None
            ),
            "actor_type": self.actor_type.to_str(),
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "name": self.name.to_str(),
            "actor_account_id": self.actor_account_id,
            "actor_type": self.actor_type.to_str(),
        }

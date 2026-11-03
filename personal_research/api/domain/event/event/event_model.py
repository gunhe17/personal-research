from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, BigInteger, DateTime, Identity, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.event.event.event import Event
from personal_research.api.domain.event.event.entity_name import EntityName
from personal_research.api.domain.event.event.payload import Payload
from personal_research.api.domain.event.event.sequence import Sequence


# #
# model

class EventModel(CoreModel):
    __tablename__ = "events"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    sequence: Mapped[int] = mapped_column(
        BigInteger,
        Identity(),
        nullable=False,
        unique=True,
    )
    event_group_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
    )
    act: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    entity_name: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    entity_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"ref_by": "entity_name"},
    )
    payload: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        {"info": {"scope": "global"}},
    )


# #
# mapper

def _to_event(model: EventModel) -> Event:
    event = Event(
        id=model.id,
        sequence=Sequence.from_int(model.sequence),
        event_group_id=model.event_group_id,
        act=CoreAct.from_str(model.act),
        entity_name=EntityName.from_str(model.entity_name),
        entity_id=model.entity_id,
        payload=Payload.from_dict(model.payload),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return event

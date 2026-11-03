from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Integer, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel

from personal_research.api.domain.event.reaction.reaction import Reaction
from personal_research.api.domain.event.reaction.name import Name
from personal_research.api.domain.event.reaction.status import Status
from personal_research.api.domain.event.reaction.attempts import Attempts
from personal_research.api.domain.event.reaction.next_attempt_at import NextAttemptAt
from personal_research.api.domain.event.reaction.claimed_at import ClaimedAt
from personal_research.api.domain.event.reaction.error import Error


# #
# model

class ReactionModel(CoreModel):
    __tablename__ = "reactions"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    event_group_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
    )
    event_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String,
        nullable=False,
        index=True,
    )
    attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    next_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    claimed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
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
        UniqueConstraint("event_group_id", "name", "event_id"),
        {"info": {"scope": "global"}},
    )


# #
# mapper

def _to_reaction(model: ReactionModel) -> Reaction:
    reaction = Reaction(
        id=model.id,
        event_group_id=model.event_group_id,
        event_id=model.event_id,
        name=Name.from_str(model.name),
        status=Status.from_str(model.status),
        attempts=Attempts.from_int(model.attempts),
        next_attempt_at=(
            NextAttemptAt.from_datetime(model.next_attempt_at) if model.next_attempt_at else None
        ),
        claimed_at=(
            ClaimedAt.from_datetime(model.claimed_at) if model.claimed_at else None
        ),
        error=(
            Error.from_str(model.error) if model.error is not None else None
        ),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return reaction

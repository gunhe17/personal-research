from __future__ import annotations

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import DateTime, String, Uuid, and_, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.event.event_group import EventGroup
from personal_research.api.domain.event.name import Name
from personal_research.api.domain.event.actor_type import ActorType

from personal_research.api.domain.event.event.event import Event
from personal_research.api.domain.event.event.event_model import EventModel
from personal_research.api.domain.event.event.event_model import _to_event

from personal_research.api.domain.event.reaction.reaction import Reaction
from personal_research.api.domain.event.reaction.name import Name as ReactionName
from personal_research.api.domain.event.reaction.status import Status
from personal_research.api.domain.event.reaction.error import Error
from personal_research.api.domain.event.reaction.reaction_model import ReactionModel
from personal_research.api.domain.event.reaction.reaction_model import _to_reaction

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class EventGroupModel(CoreModel):
    __tablename__ = "event_groups"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    actor_account_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        nullable=True,
    )
    actor_type: Mapped[str] = mapped_column(
        String,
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

def _to_event_group(model: EventGroupModel) -> EventGroup:
    event_group = EventGroup(
        id=model.id,
        name=Name.from_str(model.name),
        actor_account_id=model.actor_account_id,
        actor_type=ActorType.from_str(model.actor_type),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return event_group


# #
# repository

class EventGroupRepository(PostgresRepository[EventGroup, EventGroupModel]):
    model = EventGroupModel
    mapper = _to_event_group

    # #
    # emit

    @classmethod
    @typecheck
    async def emit(
        cls,
        *,
        session: AsyncSession,
        id: UUID,
        name: str,
        sources: list[CoreEvent],
        actor_account_id: UUID | None = None,
    ) -> list[Event]:
        # guard
        if not sources:
            return []

        # event group
        await cls._rows_insert(
            session=session,
            model=cls.model,
            payloads=[
                EventGroup.new(
                    id=id,
                    name=Name.from_str(name),
                    actor_type=ActorType.person(),
                    actor_account_id=actor_account_id,
                ).to_model()
            ],
            ignore_conflict=True,
        )

        # event
        models = await cls._rows_insert(
            session=session,
            model=EventModel,
            payloads=[
                Event.from_emit(source=source, event_group_id=id).to_model() for source in sources
            ],
        )
        return [
            _to_event(model) for model in models
        ]

    # #
    # event

    @classmethod
    @typecheck
    async def filter_by_event_group_id(cls, *, session: AsyncSession, event_group_id: UUID) -> list[Event]:
        models = await cls._rows_select(
            session=session,
            model=EventModel,
            where=[EventModel.event_group_id == event_group_id],
            order_by="sequence",
        )
        return [
            _to_event(model) for model in models
        ]

    # #
    # enqueue

    @classmethod
    @typecheck
    async def enqueue_reactions(cls, *, session: AsyncSession, rows: list[tuple[UUID, UUID, str]]) -> list[Reaction]:
        # guard
        if not rows:
            return []

        models = await cls._rows_insert(
            session=session,
            model=ReactionModel,
            payloads=[
                Reaction.new(
                    event_group_id=event_group_id,
                    event_id=event_id,
                    name=ReactionName.from_str(name),
                ).to_model()
                for event_group_id, event_id, name in rows
            ],
        )
        return [
            _to_reaction(model) for model in models
        ]

    @classmethod
    @typecheck
    async def has_reactions(cls, *, session: AsyncSession, event_group_id: UUID) -> bool:
        count = await cls._rows_count(
            session=session,
            model=ReactionModel,
            where=[ReactionModel.event_group_id == event_group_id],
        )
        return count > 0

    # #
    # claim

    @classmethod
    @typecheck
    async def claim_reaction(
        cls,
        *,
        session: AsyncSession,
        now: datetime,
        lease_sec: int,
        event_group_id: UUID | None = None,
    ) -> Reaction | None:
        where = [_claimable(now=now, lease_sec=lease_sec)]
        if event_group_id is not None:
            where.append(ReactionModel.event_group_id == event_group_id)
        candidates = await cls._rows_select(
            session=session,
            model=ReactionModel,
            where=where,
            order_by="created_at",
            limit=1,
        )
        if not candidates:
            return None

        payload = _to_reaction(candidates[0]).claim(at=now).to_model()
        id = payload.pop("id")
        models = await cls._rows_update(
            session=session,
            model=ReactionModel,
            where=[
                ReactionModel.id == id,
                ReactionModel.deleted_at.is_(None),
                _claimable(now=now, lease_sec=lease_sec),
            ],
            values={**payload, "updated_at": func.now()},
        )
        return _to_reaction(models[0]) if models else None

    @classmethod
    @typecheck
    async def search_claimable_reactions(cls, *, session: AsyncSession, now: datetime, lease_sec: int, limit: int) -> list[Reaction]:
        models = await cls._rows_select(
            session=session,
            model=ReactionModel,
            where=[_claimable(now=now, lease_sec=lease_sec)],
            order_by="created_at",
            limit=limit,
        )
        return [
            _to_reaction(model) for model in models
        ]

    # #
    # settle

    @classmethod
    @typecheck
    async def succeed_reaction(cls, *, session: AsyncSession, id: UUID) -> Reaction | None:
        found = await cls._find_reaction(session=session, id=id)
        if found is None:
            return None
        return await cls._update_reaction(session=session, reaction=found.succeed())

    @classmethod
    @typecheck
    async def fail_reaction(
        cls,
        *,
        session: AsyncSession,
        id: UUID,
        at: datetime,
        error: str,
        retryable: bool,
        max_attempts: int,
        backoff_base_sec: int,
        backoff_cap_sec: int,
    ) -> Reaction | None:
        found = await cls._find_reaction(session=session, id=id)
        if found is None:
            return None
        return await cls._update_reaction(
            session=session,
            reaction=found.fail(
                at=at,
                error=Error.from_str(error),
                retryable=retryable,
                max_attempts=max_attempts,
                backoff_base_sec=backoff_base_sec,
                backoff_cap_sec=backoff_cap_sec,
            ),
        )

    @classmethod
    async def _find_reaction(cls, *, session: AsyncSession, id: UUID) -> Reaction | None:
        rows = await cls._rows_select(
            session=session,
            model=ReactionModel,
            where=[ReactionModel.id == id],
            limit=1,
        )
        return _to_reaction(rows[0]) if rows else None

    @classmethod
    async def _update_reaction(cls, *, session: AsyncSession, reaction: Reaction) -> Reaction | None:
        payload = reaction.to_model()
        id = payload.pop("id")
        models = await cls._rows_update(
            session=session,
            model=ReactionModel,
            where=[
                ReactionModel.id == id,
                ReactionModel.deleted_at.is_(None),
            ],
            values={**payload, "updated_at": func.now()},
        )
        return _to_reaction(models[0]) if models else None


# #
# internal

def _claimable(*, now: datetime, lease_sec: int):
    lease = timedelta(seconds=lease_sec)
    return or_(
        and_(
            ReactionModel.status == Status.pending().to_str(),
            or_(
                ReactionModel.next_attempt_at.is_(None),
                ReactionModel.next_attempt_at <= now,
            ),
        ),
        and_(
            ReactionModel.status == Status.claimed().to_str(),
            ReactionModel.claimed_at < now - lease,
        ),
    )

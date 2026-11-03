from __future__ import annotations

from uuid import UUID
from typing import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from personal_research.api.core.behavior import Behaved as CoreBehaved, Memory as CoreMemory

from personal_research.api.domain.event.event_group import EventGroup
from personal_research.api.domain.event.reaction.reaction import Reaction

from personal_research.api.infrastructure.database.postgresql.session import postgresql_transactional_session


# #
# behaved

@dataclass(frozen=True, kw_only=True)
class Behaved(CoreBehaved):
    session: AsyncSession
    reaction: Reaction
    event_group: EventGroup


# #
# memory

@dataclass(kw_only=True)
class Memory(CoreMemory):
    event_group_id: UUID | None = None
    reaction: Reaction | None = None
    event_group: EventGroup | None = None
    error: Exception | None = None


# #
# reaction

def reaction(
    *,
    event_group_id: UUID | None = None,
    event_claim: Callable[..., Awaitable[tuple[Reaction, EventGroup] | None]],
    event_fail: Callable[..., Awaitable[None]],
) -> AbstractAsyncContextManager[Behaved | None]:

    # #
    # flow

    @asynccontextmanager
    async def flow() -> AsyncIterator[Behaved | None]:
        memory = Memory.initialize(event_group_id=event_group_id)

        # #
        # Pre-Commit

        async with postgresql_transactional_session() as session:

            await _claim_reaction(memory, session=session)

        if memory.get("reaction") is None:
            yield None
            return

        try:
            async with postgresql_transactional_session() as session:

                yield Behaved(
                    session=session,
                    reaction=memory.get("reaction"),
                    event_group=memory.get("event_group"),
                )

        # #
        # Rollback

        except Exception as error:
            memory.put(error=error)

            async with postgresql_transactional_session() as session:

                await _fail_reaction(memory, session=session)

    # #
    # step

    async def _claim_reaction(memory: Memory, *, session: AsyncSession) -> None:
        claimed = await event_claim(
            session=session,
            event_group_id=memory.get("event_group_id"),
        )
        memory.put(
            reaction=(
                claimed[0] if claimed is not None else None
            ),
            event_group=(
                claimed[1] if claimed is not None else None
            ),
        )

    async def _fail_reaction(memory: Memory, *, session: AsyncSession) -> None:
        await event_fail(
            session=session,
            reaction=memory.get("reaction"),
            error=str(memory.get("error")),
            retryable=getattr(memory.get("error"), "retryable", False),
        )

    return flow()

from __future__ import annotations

from uuid import UUID
from typing import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass

from fastapi import BackgroundTasks, Cookie, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from personal_research.api.core.behavior import Behaved as CoreBehaved, Memory as CoreMemory

from personal_research.api.infrastructure.database.postgresql.session import postgresql_transactional_session


# #
# behaved

@dataclass(frozen=True, kw_only=True)
class Behaved(CoreBehaved):
    session: AsyncSession
    event_group_id: UUID
    account_id: UUID


# #
# memory

@dataclass(kw_only=True)
class Memory(CoreMemory):
    origin: str | None = None
    host: str | None = None
    forwarded_host: str | None = None
    token: str | None = None
    event_group_id: UUID | None = None
    account_id: UUID | None = None
    account_token_id: UUID | None = None


# #
# request admin

def request_admin(
    *,
    event_group_open: Callable[..., Awaitable[UUID]],
    origin_verify: Callable[..., Awaitable[None]],
    account_token_verify: Callable[..., Awaitable[tuple[UUID, UUID]]],
    account_verify: Callable[..., Awaitable[None]],
    event_notify: Callable[..., Awaitable[None]],
) -> Behaved:

    # #
    # flow

    async def flow(
        background: BackgroundTasks,
        origin: str | None = Header(default=None),
        host: str | None = Header(default=None),
        x_forwarded_host: str | None = Header(default=None),
        token: str | None = Cookie(default=None, alias="session"),
    ) -> AsyncIterator[Behaved]:
        memory = Memory.initialize(origin=origin, host=host, forwarded_host=x_forwarded_host, token=token)

        # #
        # Pre-Commit

        await _open_event_group(memory)
        await _verify_origin(memory)

        async with postgresql_transactional_session() as session:

            await _authenticate_account(memory, session=session)
            await _authorize_account(memory, session=session)

            yield Behaved(
                session=session,
                event_group_id=memory.get("event_group_id"),
                account_id=memory.get("account_id"),
            )

        # #
        # Post-Commit

        background.add_task(_post_commit, memory)

    # #
    # step

    async def _open_event_group(memory: Memory) -> None:
        memory.put(
            event_group_id=await event_group_open()
        )

    async def _verify_origin(memory: Memory) -> None:
        await origin_verify(
            origin=memory.get("origin"),
            host=memory.get("host"),
            forwarded_host=memory.get("forwarded_host"),
        )

    async def _authenticate_account(memory: Memory, *, session: AsyncSession) -> None:
        account_id, account_token_id = await account_token_verify(
            session=session,
            token=memory.get("token"),
        )
        memory.put(
            account_id=account_id,
            account_token_id=account_token_id,
        )

    async def _authorize_account(memory: Memory, *, session: AsyncSession) -> None:
        await account_verify(
            session=session,
            account_id=memory.get("account_id"),
        )

    async def _dispatch_events(memory: Memory, *, session: AsyncSession) -> None:
        await event_notify(
            session=session,
            event_group_id=memory.get("event_group_id"),
        )

    async def _post_commit(memory: Memory) -> None:
        async with postgresql_transactional_session() as session:

            await _dispatch_events(memory, session=session)

    return Depends(flow, scope="function")

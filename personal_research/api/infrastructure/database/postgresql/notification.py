from __future__ import annotations

import asyncpg
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from personal_research.api.config import get_postgres_config
from personal_research.api.infrastructure.database.common.exception import ListenError


# #
# notify

EVENT_CHANNEL = "event_group"
ANSWER_CHANNEL = "answer"


async def notify(session: AsyncSession, *, channel: str, payload: str) -> None:
    await session.execute(
        text("SELECT pg_notify(:channel, :payload)"),
        {"channel": channel, "payload": payload},
    )


# #
# listen

class Connection:
    def __init__(self, connection: asyncpg.Connection):
        self._connection = connection

    async def listen(self, *, channel: str, callback):
        try:
            await self._connection.add_listener(channel, callback)

        except (asyncpg.PostgresError, OSError) as exc:
            raise ListenError(operation=f"listen:{channel}", reason=str(exc))

    async def close(self):
        await self._connection.close()


# #
# factory

async def notification_connection() -> Connection:
    try:
        connection = await asyncpg.connect(get_postgres_config().app_database_url())

    except (asyncpg.PostgresError, OSError) as exc:
        raise ListenError(operation="connect", reason=str(exc))

    return Connection(connection=connection)
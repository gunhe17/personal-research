from __future__ import annotations

from typing import AsyncIterator
from dataclasses import dataclass
from contextlib import AbstractAsyncContextManager, asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession

from personal_research.api.core.behavior import Behaved as CoreBehaved

from personal_research.api.infrastructure.database.postgresql.session import postgresql_transactional_session


# #
# behaved

@dataclass(frozen=True, kw_only=True)
class Behaved(CoreBehaved):
    session: AsyncSession


# #
# sweep

def sweep() -> AbstractAsyncContextManager[Behaved]:

    # #
    # flow

    @asynccontextmanager
    async def flow() -> AsyncIterator[Behaved]:

        # #
        # Pre-Commit

        async with postgresql_transactional_session() as session:

            yield Behaved(session=session)

    return flow()

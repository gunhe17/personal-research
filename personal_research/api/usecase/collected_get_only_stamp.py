from __future__ import annotations

import asyncio

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_repository import CollectedRepository

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    pass


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, input: Input) -> Output:
    # find
    documents = len(await CollectedRepository.list_by_path(session=session))
    contents = await CollectedRepository.count_contents(session=session)
    latest = await CollectedRepository.find_latest_created_at(session=session)

    # return
    return Output(
        data=str((documents, contents, latest.isoformat() if latest else None)),
        event=[],
    )


# #
# cli

async def _main():
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                input=Input(),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

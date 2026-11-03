from __future__ import annotations

import argparse
import asyncio
from uuid import UUID

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collect_job.collect_job_repository import CollectJobRepository

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    limit: int = 30


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, input: Input, account_id: UUID) -> Output:
    # find
    jobs = await CollectJobRepository.list_recent_by_account(
        session=session,
        account_id=account_id,
        limit=input.limit,
    )

    # return
    return Output(
        data={"items": [job.to_dict() for job in jobs]},
        event=[],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                input=Input(),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

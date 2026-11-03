from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import NotFoundError
from personal_research.api.domain.collect_job.collect_job_event import CollectJobEvent
from personal_research.api.domain.collect_job.collect_job_repository import CollectJobRepository

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    id: str


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # parse
    try:
        id = UUID(input.id)
    except ValueError:
        raise NotFoundError("수집 작업", input.id)

    # find
    event, collect_job = CollectJobEvent.read(
        collect_job=await CollectJobRepository.get_by_id_and_account(
            session=session,
            id=id,
            account_id=account_id,
        ),
    )

    # return
    return Output(
        data=collect_job.to_dict(),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="collect_get",
                    sources=[event],
                    actor_account_id=account_id,
                )
            )
        ],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", required=True)
    parser.add_argument("--account-id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(id=args.id),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import InvalidFormatError
from personal_research.api.domain.opened.opened import Opened
from personal_research.api.domain.opened.opened_event import OpenedEvent
from personal_research.api.domain.opened.opened_repository import OpenedRepository

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    id: str = ""


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # parse
    wanted = input.id.strip()
    try:
        collected_id = UUID(wanted)
    except ValueError:
        raise InvalidFormatError("id")

    # put
    event, _ = OpenedEvent.updated(
        opened=await OpenedRepository.put_by_account_and_collected(
            session=session,
            entity=Opened.new(
                account_id=account_id,
                collected_id=collected_id,
            ),
        ),
    )

    # return
    return Output(
        data={"id": wanted},
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="opened_put",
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

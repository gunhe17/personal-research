from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.setting_event import SettingEvent
from personal_research.api.domain.setting.setting_repository import SettingRepository

from personal_research.api.usecase import event_record
from personal_research.api.usecase import setting_get_only_providers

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
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    events = [
        SettingEvent.read(setting=setting)[0]
        for setting in await SettingRepository.list_by_account_id(
            session=session,
            account_id=account_id,
        )
    ]

    # return
    return Output(
        data=await setting_get_only_providers.run(
            session=session,
            account_id=account_id,
        ),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="setting_get",
                    sources=events,
                    actor_account_id=account_id,
                )
            )
        ],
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
                event_group_id=uuid4(),
                input=Input(),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

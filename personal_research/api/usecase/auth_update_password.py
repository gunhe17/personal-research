from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.account.password import Password
from personal_research.api.domain.account.password_hash import PasswordHash
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.account.account_event import AccountEvent

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.hash.scrypt.client import scrypt
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    password: str = ""


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # validate
    password = Password.from_str(input.password)

    # find
    account = await AccountRepository.get_by_id(
        session=session,
        id=account_id,
    )

    # update
    event, _ = AccountEvent.updated(
        account=await AccountRepository.update(
            session=session,
            entity=account.with_password_hash(
                PasswordHash.from_str(
                    scrypt.hash(value=password.to_str())
                )
            ),
        ),
    )

    # return
    return Output(
        data={"ok": True},
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="auth_update_password",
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
    parser.add_argument("--account-id", required=True)
    parser.add_argument("--password", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(password=args.password),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

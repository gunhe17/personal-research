from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.account.account import Account
from personal_research.api.domain.account.name import Name
from personal_research.api.domain.account.email import Email
from personal_research.api.domain.account.password import Password
from personal_research.api.domain.account.password_hash import PasswordHash
from personal_research.api.domain.account.role import Role
from personal_research.api.domain.account.account_event import AccountEvent
from personal_research.api.domain.account.account_repository import AccountRepository

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.hash.scrypt.client import scrypt
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    email: str = ""
    name: str = ""
    password: str = ""


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input) -> Output:
    # validate
    email = Email.from_str(input.email)
    password = Password.from_str(input.password)

    # create
    event, account = AccountEvent.created(
        account=await AccountRepository.add_unique_by_email(
            session=session,
            entity=Account.new(
                name=Name.from_str(input.name.strip() or email.to_str().split("@")[0]),
                email=email,
                password_hash=PasswordHash.from_str(
                    scrypt.hash(value=password.to_str())
                ),
                role=Role.admin(),
            ),
        ),
    )

    # return
    return Output(
        data={**account.to_dict(), "password": ""},
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="user_create_admin",
                    sources=[event],
                )
            )
        ],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="")
    parser.add_argument("--password", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(email=args.email, name=args.name, password=args.password),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

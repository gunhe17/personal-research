from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.config import get_session_config

from personal_research.api.domain.common.exception import InvalidCredentialError, InvalidFormatError

from personal_research.api.domain.account.email import Email
from personal_research.api.domain.account.account_repository import AccountRepository

from personal_research.api.domain.account_token.account_token import AccountToken
from personal_research.api.domain.account_token.fingerprint import Fingerprint
from personal_research.api.domain.account_token.expires_at import ExpiresAt
from personal_research.api.domain.account_token.account_token_repository import AccountTokenRepository
from personal_research.api.domain.account_token.account_token_event import AccountTokenEvent

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.hash.scrypt.client import scrypt
from personal_research.api.infrastructure.hash.sha256.client import sha256
from personal_research.api.infrastructure.token.secrets.client import token
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    email: str = ""
    password: str = ""


# #
# output

@dataclass(frozen=True, kw_only=True)
class Output(CoreOut):
    token: str


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input) -> Output:
    # email
    try:
        email = Email.from_str(input.email)
    except InvalidFormatError:
        raise InvalidCredentialError()

    # find
    account = await AccountRepository.find_by_email(
        session=session,
        email=email,
    )
    if account is None:
        raise InvalidCredentialError()

    # verify
    if not scrypt.verify(
        hash=account.password_hash.to_str(),
        value=input.password,
    ):
        raise InvalidCredentialError()

    # issue
    raw_token = token.generate()

    event, _ = AccountTokenEvent.created(
        account_token=await AccountTokenRepository.add(
            session=session,
            entity=AccountToken.new(
                account_id=account.id,
                fingerprint=Fingerprint.from_str(
                    sha256.hash(value=raw_token)
                ),
                expires_at=ExpiresAt.from_datetime(
                    datetime.now(timezone.utc) + timedelta(days=get_session_config().SESSION_TTL_DAYS)
                ),
            ),
        ),
    )

    # return
    return Output(
        data=account.to_dict(),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="auth_login",
                    sources=[event],
                    actor_account_id=account.id,
                )
            )
        ],
        token=raw_token,
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(email=args.email, password=args.password),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

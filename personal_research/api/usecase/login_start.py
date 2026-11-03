from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import MethodLoginDeniedError
from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.method import Method

from personal_research.api.usecase import login_get_only_status
from personal_research.api.usecase import setting_get_only_environment

from personal_research.api.infrastructure.login.pty.client import login
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    provider: str = ""
    method: str = "plan_key"


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    found = Provider.from_str(input.provider)
    if not Method.from_str(input.method).is_plan():
        raise MethodLoginDeniedError()

    # start
    await login.start(
        account_id=str(account_id),
        runner=found.runner(),
        method=input.method,
        env=await setting_get_only_environment.run(
            session=session,
            account_id=account_id,
            provider=input.provider,
            method=input.method,
        ),
    )

    # return
    return Output(
        data=await login_get_only_status.run(
            session=session,
            account_id=account_id,
            provider=input.provider,
            method=input.method,
        ),
        event=[],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-id", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--method", default="plan_key")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(provider=args.provider, method=args.method),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

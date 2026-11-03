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
from personal_research.api.domain.setting.kind import Kind
from personal_research.api.domain.setting.setting_event import SettingEvent
from personal_research.api.domain.setting.setting_repository import SettingRepository

from personal_research.api.usecase import event_record
from personal_research.api.usecase import login_get_only_status
from personal_research.api.usecase import setting_get_only_environment

from personal_research.api.infrastructure.agent.cli.client import agent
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

    # signout
    login.cancel(account_id=str(account_id), runner=found.runner(), method=input.method)
    if found.runner() != "claude":
        await login.logout(
            runner=found.runner(),
            env=await setting_get_only_environment.run(
                session=session,
                account_id=account_id,
                provider=input.provider,
                method=input.method,
            ),
        )

    # persist
    removed = await SettingRepository.remove_by_account_id_and_kind(
        session=session,
        account_id=account_id,
        kind=Kind.from_str(f"{input.provider}_{input.method}"),
    )
    agent.write_auth(runner=found.runner(), account_id=str(account_id), method=input.method, content="")

    # return
    return Output(
        data=await login_get_only_status.run(
            session=session,
            account_id=account_id,
            provider=input.provider,
            method=input.method,
        ),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="login_signout",
                    sources=(
                        [SettingEvent.deleted(setting=removed)[0]] if removed else []
                    ),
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

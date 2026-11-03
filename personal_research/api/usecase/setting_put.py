from __future__ import annotations

import argparse
import asyncio
import json
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import MethodKeyDeniedError
from personal_research.api.domain.common.exception import ProviderUnknownError
from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.method import Method
from personal_research.api.domain.setting.kind import Kind
from personal_research.api.domain.setting.value import Value
from personal_research.api.domain.setting.ciphertext import Ciphertext
from personal_research.api.domain.setting.setting_event import SettingEvent
from personal_research.api.domain.setting.setting_repository import SettingRepository

from personal_research.api.usecase import event_record
from personal_research.api.usecase import setting_get_only_state
from personal_research.api.usecase import setting_get_only_providers

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.cipher.fernet.client import fernet
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    providers: dict[str, Any] = {}


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    states = await setting_get_only_state.run(
        session=session,
        account_id=account_id,
    )

    # edit
    options, keys, removed = {}, {}, []
    for id, given in input.providers.items():
        provider = Provider.from_str(id)
        if not isinstance(given, dict):
            raise ProviderUnknownError()
        methods = states[id].methods
        if given.get("add") is not None:
            methods = methods.with_added(given["add"])
        if given.get("remove") is not None:
            methods = methods.with_removed(given["remove"])
            removed.append((provider, Method.from_str(given["remove"])))
        if given.get("order") is not None:
            methods = methods.with_order(given["order"])
        if given.get("enabled") is not None:
            methods = methods.with_enabled(given["enabled"])
        options[provider] = methods.ranked()
        given_keys = given.get("keys") or {}
        if not isinstance(given_keys, dict):
            raise MethodKeyDeniedError()
        for method, value in given_keys.items():
            if not options[provider].has(method) or Method.from_str(method).type() != "api_key" or not (value is None or isinstance(value, str)):
                raise MethodKeyDeniedError()
            keys[(provider, method)] = (value or "").strip()

    # persist
    events = []
    for provider, methods in options.items():
        events.append(
            SettingEvent.updated(
                setting=await SettingRepository.set_by_account_id_and_kind(
                    session=session,
                    account_id=account_id,
                    kind=Kind.from_str(provider.to_str()),
                    value=Value.from_dict(methods.to_dict()),
                    secret=Ciphertext.from_str(""),
                ),
            )[0]
        )
    for (provider, method), key in keys.items():
        events += await _store(
            session=session,
            account_id=account_id,
            kind=Kind.from_str(f"{provider.to_str()}_{method}"),
            key=key,
        )
    for provider, method in removed:
        events += await _store(
            session=session,
            account_id=account_id,
            kind=Kind.from_str(f"{provider.to_str()}_{method.to_str()}"),
            key="",
        )
        agent.remove_home(runner=provider.runner(), account_id=str(account_id), method=method.to_str())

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
                    name="setting_put",
                    sources=events,
                    actor_account_id=account_id,
                )
            )
        ],
    )


async def _store(*, session, account_id: UUID, kind: Kind, key: str) -> list[SettingEvent]:
    if not key:
        removed = await SettingRepository.remove_by_account_id_and_kind(
            session=session,
            account_id=account_id,
            kind=kind,
        )
        return [SettingEvent.deleted(setting=removed)[0]] if removed else []

    stored = await SettingRepository.set_by_account_id_and_kind(
        session=session,
        account_id=account_id,
        kind=kind,
        value=Value.from_dict({}),
        secret=Ciphertext.from_str(
            fernet.encrypt(value=key)
        ),
    )
    return [SettingEvent.updated(setting=stored)[0]]


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-id", required=True)
    parser.add_argument("--providers", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(providers=json.loads(args.providers)),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

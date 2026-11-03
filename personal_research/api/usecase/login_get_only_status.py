from __future__ import annotations

from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import MethodLoginDeniedError
from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.method import Method

from personal_research.api.usecase import setting_sync
from personal_research.api.usecase import setting_get_only_environment

from personal_research.api.infrastructure.login.pty.client import login


# #
# usecase

@typecheck
async def run(*, session, account_id: UUID, provider: str, method: str) -> dict:
    found = Provider.from_str(provider)
    if not Method.from_str(method).is_plan():
        raise MethodLoginDeniedError()

    # signed
    signed = await login.signed(
        runner=found.runner(),
        env=await setting_get_only_environment.run(
            session=session,
            account_id=account_id,
            provider=provider,
            method=method,
        ),
    )
    await setting_sync.run(
        session=session,
        account_id=account_id,
        provider=provider,
        method=method,
    )

    return {
        **signed,
        "pending": login.pending(account_id=str(account_id), runner=found.runner(), method=method),
    }

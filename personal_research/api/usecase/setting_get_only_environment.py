from __future__ import annotations

from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.method import Method

from personal_research.api.usecase import setting_sync
from personal_research.api.usecase import setting_get_only_state

from personal_research.api.infrastructure.agent.cli.client import agent


# #
# usecase

@typecheck
async def run(*, session, account_id: UUID, provider: str, method: str) -> dict[str, str]:
    found = Provider.from_str(provider)
    chosen = Method.from_str(method)

    # sync
    await setting_sync.run(
        session=session,
        account_id=account_id,
        provider=provider,
        method=method,
    )

    # find
    token = (
        await setting_get_only_state.run(
            session=session,
            account_id=account_id,
        )
    )[provider].secrets.get(method, "")

    # environment
    if not chosen.is_plan():
        return {found.variable(): token}
    environment = agent.home(runner=found.runner(), account_id=str(account_id), method=method)
    if found.runner() == "claude" and token:
        environment["CLAUDE_CODE_OAUTH_TOKEN"] = token

    return environment

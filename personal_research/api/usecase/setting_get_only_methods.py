from __future__ import annotations

from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import CredentialBrokenError
from personal_research.api.domain.setting.provider import Provider

from personal_research.api.usecase import setting_get_only_state


# #
# usecase

@typecheck
async def run(*, session, account_id: UUID, provider: str) -> list[str]:
    # find
    found = Provider.from_str(provider)
    state = (
        await setting_get_only_state.run(
            session=session,
            account_id=account_id,
        )
    )[found.to_str()]

    # usable
    usable = []
    for method, enabled in state.methods.items():
        if not enabled:
            continue
        if state.is_broken(method.to_str()):
            raise CredentialBrokenError(label=f"{found.label()} {method.label()}")
        if state.secrets.get(method.to_str()):
            usable.append(method.to_str())

    return usable

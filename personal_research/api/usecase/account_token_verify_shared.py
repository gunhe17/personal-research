from __future__ import annotations

import hmac

from personal_research.api.core.validate import typecheck
from personal_research.api.config import get_agent_config

from personal_research.api.usecase import account_token_verify


# #
# usecase

@typecheck
async def run(*, session, token: str | None, authorization: str | None) -> None:
    # agent
    if authorization is not None and hmac.compare_digest(
        authorization.encode("utf-8"),
        f"Bearer {get_agent_config().AGENT_TOKEN}".encode("utf-8"),
    ):
        return

    # account
    await account_token_verify.run(
        session=session,
        token=token,
    )

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.llm.llm_repository import LlmRepository

from personal_research.api.usecase import setting_get_only_state


# #
# usecase

@typecheck
async def run(*, session, account_id: UUID) -> dict:
    # find
    states = await setting_get_only_state.run(
        session=session,
        account_id=account_id,
    )
    used = await _usage(session=session, account_id=account_id)

    # shape
    return {
        "providers": [
            {
                "id": provider.to_str(),
                "label": provider.label(),
                "cli": provider.cli(),
                "models": provider.models(),
                "methods": [
                    {
                        "id": method.to_str(),
                        "enabled": enabled,
                        "type": method.type(),
                        "label": method.label(),
                        "secret": _masked(secret=states[provider.to_str()].secrets.get(method.to_str(), "")),
                        "saved": (
                            states[provider.to_str()].saved[method.to_str()].isoformat()
                            if method.to_str() in states[provider.to_str()].saved
                            else ""
                        ),
                        "usage": used.get((provider.runner(), method.to_str()), {"month": 0, "last": ""}),
                    }
                    for method, enabled in states[provider.to_str()].methods.items()
                ],
            }
            for provider in Provider.all()
        ],
    }


async def _usage(*, session, account_id: UUID) -> dict:
    rows = await LlmRepository.usage_by_account_id(
        session=session,
        account_id=account_id,
        since=datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0),
    )
    found = {}
    for runner, auth, month, last in rows:
        # 옛 기록의 auth "subscription" 은 지금의 plan_key 다
        key = (runner, "plan_key" if auth == "subscription" else auth)
        before = found.get(key, {"month": 0, "last": ""})
        found[key] = {"month": before["month"] + month, "last": max(before["last"], last.isoformat())}

    return found


def _masked(*, secret: str) -> str:
    return f"…{secret[-4:]}" if secret else ""

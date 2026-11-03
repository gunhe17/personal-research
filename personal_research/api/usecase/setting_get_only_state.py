from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.methods import Methods
from personal_research.api.domain.setting.setting_repository import SettingRepository

from personal_research.api.infrastructure.cipher.fernet.client import fernet
from personal_research.api.infrastructure.cipher.common.exception import DecryptError


# #
# state

@dataclass(frozen=True, kw_only=True)
class State:
    methods: Methods
    secrets: dict[str, str]
    saved: dict[str, datetime]

    def is_broken(self, method: str) -> bool:
        return method in self.saved and not self.secrets[method]


# #
# usecase

@typecheck
async def run(*, session, account_id: UUID) -> dict[str, State]:
    # find
    found = {
        setting.kind.to_str(): setting
        for setting in await SettingRepository.list_by_account_id(
            session=session,
            account_id=account_id,
        )
    }

    # state
    states = {}
    for provider in Provider.all():
        options = found.get(provider.to_str())
        methods = Methods.from_dict(
            options.value.to_dict() if options else {}
        )
        secrets, saved = {}, {}
        for method, _ in methods.items():
            credential = found.get(f"{provider.to_str()}_{method.to_str()}")
            if credential is None:
                continue
            secrets[method.to_str()] = _reveal(secret=credential.secret.to_str())
            saved[method.to_str()] = credential.updated_at
        states[provider.to_str()] = State(methods=methods, secrets=secrets, saved=saved)

    return states


def _reveal(*, secret: str) -> str:
    if not secret:
        return ""
    try:
        return fernet.decrypt(value=secret)

    except DecryptError:
        return ""

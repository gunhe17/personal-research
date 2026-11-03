from __future__ import annotations

from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.method import Method
from personal_research.api.domain.setting.kind import Kind
from personal_research.api.domain.setting.value import Value
from personal_research.api.domain.setting.ciphertext import Ciphertext
from personal_research.api.domain.setting.setting_repository import SettingRepository

from personal_research.api.usecase import setting_get_only_state

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.cipher.fernet.client import fernet


# #
# usecase

@typecheck
async def run(*, session, account_id: UUID, provider: str, method: str) -> None:
    found = Provider.from_str(provider)
    chosen = Method.from_str(method)
    if not chosen.is_plan() or not agent.home(runner=found.runner(), account_id=str(account_id), method=method):
        return

    # find
    state = (
        await setting_get_only_state.run(
            session=session,
            account_id=account_id,
        )
    )[provider]
    token = state.secrets.get(method, "")
    saved = state.saved.get(method)
    content, changed = agent.read_auth(runner=found.runner(), account_id=str(account_id), method=method)
    if content == token:
        return

    # upload
    # CLI 가 토큰을 갱신해 파일이 DB 보다 새로우면 파일이 정본이다
    if content and (not token or saved is None or changed > saved):
        await SettingRepository.set_by_account_id_and_kind(
            session=session,
            account_id=account_id,
            kind=Kind.from_str(f"{provider}_{method}"),
            value=Value.from_dict({}),
            secret=Ciphertext.from_str(
                fernet.encrypt(value=content)
            ),
        )
        return

    # download
    if token:
        agent.write_auth(runner=found.runner(), account_id=str(account_id), method=method, content=token)

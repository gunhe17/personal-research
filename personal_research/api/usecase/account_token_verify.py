from __future__ import annotations

from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import UnauthorizedError
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.account_token.fingerprint import Fingerprint
from personal_research.api.domain.account_token.account_token_repository import AccountTokenRepository

from personal_research.api.infrastructure.hash.sha256.client import sha256


# #
# usecase

@typecheck
async def run(*, session, token: str | None) -> tuple[UUID, UUID]:
    # cookie
    if not token:
        raise UnauthorizedError()

    # find
    account_token = await AccountTokenRepository.find_valid_by_fingerprint(
        session=session,
        fingerprint=Fingerprint.from_str(
            sha256.hash(value=token)
        ),
    )
    if account_token is None:
        raise UnauthorizedError()

    # account
    if not await AccountRepository.exists_by_id(
        session=session,
        id=account_token.account_id,
    ):
        raise UnauthorizedError()

    # return
    return account_token.account_id, account_token.id

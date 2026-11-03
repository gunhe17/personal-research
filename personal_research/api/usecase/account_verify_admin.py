from __future__ import annotations

from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import ForbiddenError
from personal_research.api.domain.account.account_repository import AccountRepository


# #
# usecase

@typecheck
async def run(*, session, account_id: UUID) -> None:
    # role
    if not await AccountRepository.verify_admin_by_id(
        session=session,
        id=account_id,
    ):
        raise ForbiddenError()

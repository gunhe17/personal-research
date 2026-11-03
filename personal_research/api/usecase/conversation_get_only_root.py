from __future__ import annotations

import re
from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_repository import CollectedRepository


# #
# usecase

@typecheck
async def run(*, session, collected_id: str) -> UUID | None:
    # find
    if not collected_id:
        return None
    found = await CollectedRepository.get_by_reference(
        session=session,
        reference=collected_id,
    )

    # root
    matched = re.match(r"(repository/github/[^/]+/[^/]+)/", found.path.to_str())
    card = (
        await CollectedRepository.find_by_reference(
            session=session,
            reference=matched.group(1),
        )
        if matched
        else None
    )

    # return
    return card.id if card else found.id

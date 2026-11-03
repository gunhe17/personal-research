from __future__ import annotations

from datetime import datetime, timezone

from personal_research.api.core.validate import typecheck
from personal_research.api.config import get_reaction_config

from personal_research.api.domain.event.event_group_repository import EventGroupRepository


# #
# usecase

@typecheck
async def run(*, session) -> list:
    config = get_reaction_config()
    return [
        reaction.id
        for reaction in await EventGroupRepository.search_claimable_reactions(
            session=session,
            now=datetime.now(timezone.utc),
            lease_sec=config.LEASE_SEC,
            limit=config.SWEEP_LIMIT,
        )
    ]

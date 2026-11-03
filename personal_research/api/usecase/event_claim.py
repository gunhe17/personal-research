from __future__ import annotations

from uuid import UUID
from datetime import datetime, timezone

from personal_research.api.core.validate import typecheck
from personal_research.api.config import get_reaction_config

from personal_research.api.domain.event.event_group import EventGroup
from personal_research.api.domain.event.event_group_repository import EventGroupRepository
from personal_research.api.domain.event.reaction.reaction import Reaction


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID | None = None) -> tuple[Reaction, EventGroup] | None:
    # claim
    config = get_reaction_config()
    reaction = await EventGroupRepository.claim_reaction(
        session=session,
        now=datetime.now(timezone.utc),
        lease_sec=config.LEASE_SEC,
        event_group_id=event_group_id,
    )
    if reaction is None:
        return None

    # find
    event_group = await EventGroupRepository.find_by_id(
        session=session,
        id=reaction.event_group_id,
    )
    if event_group is None:
        return None

    # return
    return reaction, event_group

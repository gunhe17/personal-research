from __future__ import annotations

from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.core.event import Event as CoreEvent

from personal_research.api.domain.event.event_group_repository import EventGroupRepository
from personal_research.api.domain.event.event.event import Event

from personal_research.api.usecase import event_dispatch


# #
# record

@typecheck
async def run(
    *,
    session,
    id: UUID,
    name: str,
    sources: list[CoreEvent],
    actor_account_id: UUID | None = None,
) -> list[Event]:
    # audit
    stored = await EventGroupRepository.emit(
        session=session,
        id=id,
        name=name,
        sources=sources,
        actor_account_id=actor_account_id,
    )

    # queue
    rows = _reaction_rows(name=name, sources=stored)
    if rows:
        await EventGroupRepository.enqueue_reactions(
            session=session,
            rows=rows,
        )
    return stored


# #
# internal

def _reaction_rows(*, name: str, sources: list[Event]) -> list[tuple[UUID, UUID, str]]:
    reactions = event_dispatch.EVENT_REACTIONS.get(name, [])
    return [
        (event.event_group_id, event.id, reaction_name)
        for event in sources
        for source, reaction_name, _ in reactions
        if source == event.to_name()
    ]

from __future__ import annotations

import json
from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.event.event_group_repository import EventGroupRepository

from personal_research.api.infrastructure.database.postgresql import notification


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID) -> None:
    # find
    if not await EventGroupRepository.has_reactions(
        session=session,
        event_group_id=event_group_id,
    ):
        return

    # notify
    await notification.notify(
        session=session,
        channel=notification.EVENT_CHANNEL,
        payload=json.dumps(
            {
                "id": str(event_group_id),
            }
        ),
    )

from __future__ import annotations

import json
from uuid import UUID

from personal_research.api.behavior import reaction
from personal_research.api.behavior import sweep

from personal_research.api.usecase import event_claim
from personal_research.api.usecase import event_fail
from personal_research.api.usecase import event_dispatch
from personal_research.api.usecase import event_search


# #
# subscribe

async def on_event_group(raw: str) -> None:
    payload = json.loads(raw)
    await _drain(
        event_group_id=UUID(payload["id"]),
    )


async def on_sweep() -> None:
    # pending
    async with sweep() as behaved:
        pending = await event_search.run(session=behaved.session)

    # drain
    if pending:
        await _drain()


# #
# internal

async def _drain(*, event_group_id: UUID | None = None) -> None:
    while True:
        async with reaction(
            event_group_id=event_group_id,
            event_claim=event_claim.run,
            event_fail=event_fail.run,
        ) as behaved:
            if behaved is None:
                return
            await event_dispatch.run(
                session=behaved.session,
                reaction=behaved.reaction,
                event_group=behaved.event_group,
            )

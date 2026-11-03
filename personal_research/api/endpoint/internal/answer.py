from __future__ import annotations

import json
from uuid import UUID

from personal_research.api.behavior import sweep

from personal_research.api.usecase import conversation_answer_recover
from personal_research.api.usecase import conversation_answer_run
from personal_research.api.usecase import conversation_answer_start


# #
# subscribe

async def on_answer(raw: str) -> None:
    payload = json.loads(raw)
    await _answer(
        message_id=UUID(payload["id"]),
    )


async def on_sweep() -> None:
    # recover
    async with sweep() as behaved:
        waiting = await conversation_answer_recover.run(session=behaved.session)

    # answer
    for message_id in waiting:
        await _answer(message_id=message_id)


# #
# internal

async def _answer(*, message_id: UUID) -> None:
    async with sweep() as behaved:
        started = await conversation_answer_start.run(session=behaved.session, message_id=message_id)
    if not started:
        return

    async with sweep() as behaved:
        await conversation_answer_run.run(session=behaved.session, message_id=message_id)

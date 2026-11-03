from __future__ import annotations

import asyncio

from personal_research.api.bin.develop import check_code_rules
from personal_research.api.config import get_reaction_config

from personal_research.api.worker.worker import personal_research_worker
from personal_research.api.worker.work import Work
from personal_research.api.worker.sweep import Sweep

from personal_research.api.endpoint.internal import event
from personal_research.api.endpoint.internal import answer

from personal_research.api.infrastructure.database.postgresql.notification import EVENT_CHANNEL
from personal_research.api.infrastructure.database.postgresql.notification import ANSWER_CHANNEL


# #
# develop

check_code_rules()


# #
# worker

worker = personal_research_worker()

# work
worker.work(
    Work(
        channel=EVENT_CHANNEL,
        handler=event.on_event_group,
    )
)
worker.work(
    Work(
        channel=ANSWER_CHANNEL,
        handler=answer.on_answer,
    )
)

# sweep
worker.sweep(
    Sweep(
        name="event_sweep",
        interval_sec=get_reaction_config().SWEEP_INTERVAL_SEC,
        handler=event.on_sweep,
    )
)
worker.sweep(
    Sweep(
        name="answer_sweep",
        interval_sec=get_reaction_config().SWEEP_INTERVAL_SEC,
        handler=answer.on_sweep,
    )
)


# #
# run

if __name__ == "__main__":
    asyncio.run(worker.run())

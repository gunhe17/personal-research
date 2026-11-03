from __future__ import annotations

import sys
from datetime import datetime, timezone

from personal_research.api.core.validate import typecheck
from personal_research.api.config import get_reaction_config

from personal_research.api.domain.event.event_group_repository import EventGroupRepository
from personal_research.api.domain.event.reaction.reaction import Reaction
from personal_research.api.domain.event.reaction.status import Status


# #
# usecase

@typecheck
async def run(*, session, reaction: Reaction, error: str, retryable: bool) -> None:
    # persist
    config = get_reaction_config()
    settled = await EventGroupRepository.fail_reaction(
        session=session,
        id=reaction.id,
        at=datetime.now(timezone.utc),
        error=error,
        retryable=retryable,
        max_attempts=config.MAX_ATTEMPTS,
        backoff_base_sec=config.BACKOFF_BASE_SEC,
        backoff_cap_sec=config.BACKOFF_CAP_SEC,
    )

    # report
    if settled is not None and settled.status == Status.failed():
        print(
            f"[event_failed] event_group_id={reaction.event_group_id} name={reaction.name.to_str()} attempts={settled.attempts.to_int()} retryable={retryable}",
            file=sys.stderr,
        )

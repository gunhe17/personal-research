from __future__ import annotations

import sys
from datetime import datetime, timezone

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.log.log import Log
from personal_research.api.domain.log.level import Level
from personal_research.api.domain.log.message import Message
from personal_research.api.domain.log.log_repository import LogRepository


# #
# usecase

@typecheck
async def run(*, session, level: str, message: str) -> None:
    print(f"[{datetime.now(timezone.utc).replace(microsecond=0).isoformat()}] {level} {message}", file=sys.stderr)

    # persist
    await LogRepository.add(
        session=session,
        entity=Log.new(
            level=Level.from_str(level),
            message=Message.from_str(message),
        ),
    )

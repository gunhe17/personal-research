from __future__ import annotations

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.log.level import Level
from personal_research.api.domain.log.log_repository import LogRepository


# #
# usecase

@typecheck
async def run(*, session, limit: int = 50, level: str | None = None) -> list[str]:
    # find
    found = await LogRepository.list_recent(
        session=session,
        limit=limit,
        level=(
            Level.from_str(level) if level is not None else None
        ),
    )

    return [
        log.to_line() for log in reversed(found)
    ]

from __future__ import annotations

from uuid import UUID, uuid4

from personal_research.api.core.validate import typecheck


# #
# usecase

@typecheck
async def run() -> UUID:
    return uuid4()

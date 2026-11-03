from __future__ import annotations

from urllib.parse import urlparse

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import ForbiddenError


# #
# usecase

@typecheck
async def run(*, origin: str | None, host: str | None, forwarded_host: str | None) -> None:
    # absent
    if origin is None:
        return

    # match
    if urlparse(origin).netloc != (forwarded_host or host):
        raise ForbiddenError()

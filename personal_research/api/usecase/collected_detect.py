from __future__ import annotations

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import InvalidFormatError
from personal_research.api.domain.collected.collected_repository import CollectedRepository

from personal_research.api.infrastructure.source.arxiv.client import arxiv
from personal_research.api.infrastructure.source.github.client import github
from personal_research.api.infrastructure.source.web.client import web
from personal_research.api.infrastructure.source.x.client import x
from personal_research.api.infrastructure.source.youtube.client import youtube


# #
# usecase

@typecheck
async def run(*, session, input: str) -> str:
    text = input.strip()

    # source
    if arxiv.match(input=text):
        return "paper"
    if x.match(input=text):
        return "x"
    if github.match(input=text):
        return "repo-doc" if github.document(input=text) else "repo"
    if youtube.match(input=text):
        return "video"
    if web.match(input=text):
        return "web"

    # existing
    found = await CollectedRepository.find_by_reference(
        session=session,
        reference=text,
    )
    if found is None:
        raise InvalidFormatError(f"입력 {text}")

    return "existing"

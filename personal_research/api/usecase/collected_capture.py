from __future__ import annotations

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected import Collected
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.url import Url
from personal_research.api.domain.collected.image.image import Image
from personal_research.api.domain.collected.image.reference import Reference
from personal_research.api.domain.collected.image.mime import Mime
from personal_research.api.domain.collected.image.data import Data

from personal_research.api.infrastructure.source.image.client import image


# #
# usecase

@typecheck
async def run(*, session, collected: Collected, text: str) -> tuple[int, list[str]]:
    # find
    known = {
        stored.reference.to_str()
        for stored in await CollectedRepository.list_images(
            session=session,
            collected_id=collected.id,
        )
    }
    wanted = [
        reference for reference in image.references(text=text) if reference not in known
    ]
    if not wanted:
        return 0, []

    # capture
    captured, failed = await image.capture(references=wanted, url=collected.url.to_str())

    # persist
    stored = await CollectedRepository.put_images(
        session=session,
        collected_id=collected.id,
        images=[
            Image.new(
                collected_id=collected.id,
                reference=Reference.from_str(found.reference),
                source=Url.from_str(found.source),
                mime=Mime.from_str(found.mime),
                data=Data.from_str(found.data),
            )
            for found in captured
        ],
    )

    return len(stored), failed

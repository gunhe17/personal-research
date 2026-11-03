from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import NotFoundError
from personal_research.api.domain.common.exception import SyncedDocumentError
from personal_research.api.domain.collected.collected import Collected
from personal_research.api.domain.collected.collected_event import CollectedEvent
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.url import Url
from personal_research.api.domain.collected.path import Path
from personal_research.api.domain.collected.meta import Meta
from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.decoration import Decoration
from personal_research.api.domain.collected.content.body import Body

from personal_research.api.usecase import collected_capture
from personal_research.api.usecase import collected_detect
from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.source.arxiv.client import arxiv
from personal_research.api.infrastructure.source.github.client import github
from personal_research.api.infrastructure.source.web.client import web
from personal_research.api.infrastructure.source.x.client import x
from personal_research.api.infrastructure.source.youtube.client import youtube
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    input: str
    kind: str | None = None
    tweet_id: str | None = None
    path: str | None = None
    relative: str | None = None


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID | None = None) -> Output:
    # detect
    kind = input.kind or await collected_detect.run(session=session, input=input.input)

    # find
    found = await _existing(session=session, kind=kind, input=input)
    if found is not None:
        event, collected = CollectedEvent.read(collected=found)
        images, failed = 0, []

    # fetch
    else:
        if kind == "repo":
            card = await github.card(url=input.input)
            source, decoration, body = card, None, None
        else:
            document = await _fetch(kind=kind, input=input)
            source, decoration, body = document, document.decoration, document.content

        # persist
        collected = await CollectedRepository.put_by_path(
            session=session,
            entity=Collected.new(
                url=Url.from_str(source.url),
                path=Path.from_str(source.path),
                meta=Meta.from_dict(source.meta),
            ),
        )
        images, failed = 0, []
        if body is not None:
            collected = await CollectedRepository.put_original(
                session=session,
                collected=collected,
                decoration=Decoration.from_str(decoration),
                body=Body.from_str(body),
            )
            images, failed = await collected_capture.run(session=session, collected=collected, text=body)
        event, collected = CollectedEvent.updated(collected=collected)

    # size
    content = (
        None if kind == "repo" else await CollectedRepository.find_content(
            session=session,
            collected_id=collected.id,
            language=Language.eng(),
        )
    )

    # return
    return Output(
        data={
            "id": str(collected.id),
            "path": collected.path.to_str(),
            "kind": kind,
            "edition": collected.editions.version(language=Language.eng()),
            "size": (
                len(content.body.to_str()) if content is not None else 0
            ),
            "images": images,
            "failed": failed,
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="collected_collect",
                    sources=[event],
                    actor_account_id=account_id,
                )
            )
        ],
    )


# #
# internal

async def _existing(*, session, kind: str, input: Input) -> Collected | None:
    if kind == "existing":
        found = await CollectedRepository.get_by_reference(
            session=session,
            reference=input.input,
        )
        if not found.editions.version(language=Language.eng()):
            raise NotFoundError("원문", found.path.to_str())
        return found
    if kind != "web" or input.relative is not None:
        return None
    found = await CollectedRepository.find_original_by_url(
        session=session,
        url=input.input,
    )
    if found is None and web.synced(url=input.input):
        raise SyncedDocumentError(url=input.input)
    return found


async def _fetch(*, kind: str, input: Input):
    if kind == "paper":
        return await arxiv.get(id=input.input)
    if kind == "x":
        return await x.get(url=input.input, tweet_id=input.tweet_id)
    if kind == "repo-doc":
        return await github.get(url=input.input, path=input.path)
    if kind == "video":
        return await youtube.get(url=input.input)
    return await web.get(url=input.input, relative=input.relative)


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--kind")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(input=args.input, kind=args.kind),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

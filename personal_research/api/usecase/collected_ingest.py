from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected import Collected
from personal_research.api.domain.collected.collected_event import CollectedEvent
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.url import Url
from personal_research.api.domain.collected.path import Path
from personal_research.api.domain.collected.meta import Meta
from personal_research.api.domain.collected.content.decoration import Decoration
from personal_research.api.domain.collected.content.body import Body

from personal_research.api.usecase import collected_capture
from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.source.web.client import web
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    url: str
    path: str
    text: str


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID | None = None) -> Output:
    decoration, body = web.split(text=input.text)

    # persist
    collected = await CollectedRepository.put_by_path(
        session=session,
        entity=Collected.new(
            url=Url.from_str(input.url),
            path=Path.from_str(input.path),
            meta=Meta.from_dict({}),
        ),
    )
    collected = await CollectedRepository.put_original(
        session=session,
        collected=collected,
        decoration=Decoration.from_str(decoration),
        body=Body.from_str(body),
    )
    await collected_capture.run(session=session, collected=collected, text=body)
    event, collected = CollectedEvent.updated(collected=collected)

    # return
    return Output(
        data={"id": str(collected.id)},
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="collected_ingest",
                    sources=[event],
                    actor_account_id=account_id,
                )
            )
        ],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--text", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(url=args.url, path=args.path, text=args.text),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

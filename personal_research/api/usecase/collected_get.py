from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import NotFoundError
from personal_research.api.domain.collected.collected_event import CollectedEvent
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.content.language import Language

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.source.image.client import image
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    id: str = ""
    language: str = "eng"
    inline: bool = True


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID | None = None) -> Output:
    # find
    event, collected = CollectedEvent.read(
        collected=await CollectedRepository.get_by_reference(
            session=session,
            reference=input.id,
        ),
    )
    content = await CollectedRepository.find_content(
        session=session,
        collected_id=collected.id,
        language=Language.from_str(input.language),
    )
    if content is None:
        raise NotFoundError("문서", f"{input.id} {input.language}")

    # inline
    body = content.body.to_str()
    if input.inline and image.references(text=body):
        body = image.inline(
            text=body,
            images={
                stored.reference.to_str(): stored.to_uri()
                for stored in await CollectedRepository.list_images(
                    session=session,
                    collected_id=collected.id,
                )
            },
        )

    # return
    return Output(
        data={
            "id": str(collected.id),
            "path": collected.path.to_str(),
            "name": collected.path.name(),
            "language": content.language.to_str(),
            "content": body,
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="collected_get",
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
    parser.add_argument("--id", required=True)
    parser.add_argument("--language", default="eng")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(id=args.id, language=args.language),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

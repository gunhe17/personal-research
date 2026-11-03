from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_event import CollectedEvent
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.decoration import Decoration
from personal_research.api.domain.collected.content.body import Body
from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.source.x.client import x
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    reference: str
    language: str = "kor"
    text: str


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID | None = None) -> Output:
    # find
    collected = await CollectedRepository.get_by_reference(
        session=session,
        reference=input.reference,
    )
    language = Language.from_str(input.language)

    # put
    if language == Language.eng():
        collected = await CollectedRepository.put_original(
            session=session,
            collected=collected,
            decoration=Decoration.from_str(""),
            body=Body.from_str(input.text),
        )
    else:
        if collected.path.to_str().startswith("document/x/"):
            original = await CollectedRepository.find_content(
                session=session,
                collected_id=collected.id,
                language=Language.eng(),
            )
            x.verify(source=original.body.to_str() if original else "", translated=input.text)
        collected = await CollectedRepository.put_translation(
            session=session,
            collected=collected,
            language=language,
            body=Body.from_str(input.text),
        )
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
                    name="collected_put_content",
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
    parser.add_argument("--reference", required=True)
    parser.add_argument("--language", default="kor")
    parser.add_argument("--text", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(reference=args.reference, language=args.language, text=args.text),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

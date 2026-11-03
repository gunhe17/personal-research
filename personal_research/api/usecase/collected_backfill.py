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

from personal_research.api.usecase import collected_capture
from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    reference: str | None = None


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID | None = None) -> Output:
    # find
    targets = (
        [await CollectedRepository.get_by_reference(session=session, reference=input.reference)]
        if input.reference else await CollectedRepository.list_by_path(session=session)
    )

    # capture
    sources, stored, failed = [], 0, []
    for collected in targets:
        for language in collected.editions.languages():
            content = await CollectedRepository.find_content(
                session=session,
                collected_id=collected.id,
                language=Language.from_str(language),
            )
            count, missed = await collected_capture.run(session=session, collected=collected, text=content.body.to_str())
            stored += count
            failed += [f"{collected.path.to_str()} {reference}" for reference in missed]
            if count:
                sources.append(CollectedEvent.updated(collected=collected)[0])

    # return
    return Output(
        data={"documents": len(targets), "images": stored, "failed": failed},
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="collected_backfill",
                    sources=sources,
                    actor_account_id=account_id,
                )
            )
        ],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(reference=args.reference),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

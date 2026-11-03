from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.space.space_event import SpaceEvent
from personal_research.api.domain.space.space_repository import SpaceRepository
from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    pass


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    spaces = await SpaceRepository.search(
        session=session,
        account_id=account_id,
    )
    conversations = await ConversationRepository.search(
        session=session,
        account_id=account_id,
        domain=Domain.from_str("space"),
    )

    # search
    items = []
    for space in spaces:
        plan = await SpaceRepository.find_plan(
            session=session,
            space_id=space.id,
        )
        inside = [c for c in conversations if c.space_id == space.id]
        items.append({
            **space.to_dict(),
            "purpose": (
                plan.content.to_str()[:200] if plan else ""
            ),
            "updated_at": max([space.updated_at, *(c.updated_at for c in inside)]).isoformat(),
            "conversation_count": len(inside),
            "collected_count": len({c.collected_id for c in inside if c.collected_id}),
        })

    # return
    return Output(
        data={
            "items": sorted(items, key=lambda item: item["updated_at"], reverse=True),
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="space_search",
                    sources=[SpaceEvent.read(space=space)[0] for space in spaces],
                    actor_account_id=account_id,
                )
            )
        ],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

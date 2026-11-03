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
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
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
    spaces = await SpaceRepository.search_deleted(
        session=session,
        account_id=account_id,
    )
    active = {
        s.id: s for s in await SpaceRepository.search(
            session=session,
            account_id=account_id,
        )
    }
    deleted = [
        c
        for domain in ("space", "agent")
        for c in await ConversationRepository.search_deleted(
            session=session,
            account_id=account_id,
            domain=Domain.from_str(domain),
        )
        if not c.domain.is_space() or c.space_id in active
    ]

    # search
    items = []
    for space in spaces:
        items.append({
            "id": str(space.id),
            "title": space.title.to_str(),
            "deleted_at": space.deleted_at.isoformat(),
            "conversation_count": await ConversationRepository.count_deleted_with_space(
                session=session,
                space_id=space.id,
                deleted_at=space.deleted_at,
            ),
            "material_count": await SpaceRepository.count_materials_deleted_with(
                session=session,
                space=space,
            ),
        })

    # return
    return Output(
        data={
            "spaces": items,
            "conversations": [
                {
                    "id": str(c.id),
                    "title": c.title.to_str(),
                    "deleted_at": c.deleted_at.isoformat(),
                    "domain": c.domain.to_str(),
                    "space_id": (
                        str(c.space_id) if c.domain.is_space() else ""
                    ),
                    "space_title": (
                        active[c.space_id].title.to_str() if c.domain.is_space() else ""
                    ),
                }
                for c in sorted(deleted, key=lambda c: c.deleted_at, reverse=True)
            ],
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="trash_search",
                    sources=[
                        *(SpaceEvent.read(space=s)[0] for s in spaces),
                        *(ConversationEvent.read(conversation=c)[0] for c in deleted),
                    ],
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

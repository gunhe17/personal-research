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
from personal_research.api.domain.collected.collected_repository import CollectedRepository

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    id: UUID


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    event, space = SpaceEvent.read(
        space=await SpaceRepository.get_by_id(
            session=session,
            id=input.id,
            account_id=account_id,
        ),
    )
    materials = await SpaceRepository.search_materials(
        session=session,
        space_id=space.id,
    )
    conversations = await ConversationRepository.search(
        session=session,
        account_id=account_id,
        domain=Domain.from_str("space"),
        space_id=space.id,
    )

    # collected
    collected = []
    for collected_id in dict.fromkeys(c.collected_id for c in conversations if c.collected_id):
        root = await CollectedRepository.find_by_id(
            session=session,
            id=collected_id,
        )
        if root is None:
            continue
        documents = [
            {"id": str(d.id), "path": d.path.to_str(), "url": d.url.to_str()}
            for d in await CollectedRepository.list_under(
                session=session,
                collected_id=root.id,
            )
        ]
        linked = [c for c in conversations if c.collected_id == collected_id]
        collected.append({
            "id": str(root.id),
            "path": root.path.to_str(),
            "url": root.url.to_str(),
            "conversation_count": len(linked),
            "updated_at": max(c.updated_at for c in linked).isoformat(),
            "document_count": len(documents),
            "documents": documents,
        })

    # return
    return Output(
        data={
            **space.to_dict(),
            "purpose": next((m.content.to_str() for m in materials if m.kind.is_plan()), ""),
            "materials": [
                {k: v for k, v in m.to_dict().items() if k not in ("content", "space_id")}
                for m in materials
                if not m.kind.is_plan()
            ],
            "conversations": [
                c.to_item(
                    message_count=await ConversationRepository.count_messages(
                        session=session,
                        conversation_id=c.id,
                    ),
                )
                for c in conversations
            ],
            "collected": sorted(collected, key=lambda c: c["updated_at"], reverse=True),
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="space_get",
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
    parser.add_argument("--account-id", required=True)
    parser.add_argument("--id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(id=UUID(args.id)),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

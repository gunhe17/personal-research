from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.collected.collected_repository import CollectedRepository

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    collected_id: str = ""


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    wanted = (
        await CollectedRepository.find_by_reference(
            session=session,
            reference=input.collected_id,
        )
        if input.collected_id
        else None
    )
    parts = wanted.path.to_str().split("/") if wanted else []
    roots = []
    for end in range(1, len(parts) + 1):
        root = await CollectedRepository.find_by_reference(
            session=session,
            reference="/".join(parts[:end]),
        )
        if root is not None:
            roots.append(root.id)
    conversations = await ConversationRepository.search_by_collected_ids(
        session=session,
        account_id=account_id,
        collected_ids=roots,
    )

    # return
    return Output(
        data={
            "items": [
                {"id": str(c.id), "space_id": str(c.space_id), "title": c.title.to_str()}
                for c in conversations
            ],
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="conversation_search_by_collected",
                    sources=[ConversationEvent.read(conversation=c)[0] for c in conversations],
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
    parser.add_argument("--collected-id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(collected_id=args.collected_id),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

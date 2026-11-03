from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    domain: str
    space_id: UUID | None = None


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    conversations = await ConversationRepository.search(
        session=session,
        account_id=account_id,
        domain=Domain.from_str(input.domain),
        space_id=input.space_id,
    )

    # return
    return Output(
        data={
            "items": [
                c.to_item(
                    message_count=await ConversationRepository.count_messages(
                        session=session,
                        conversation_id=c.id,
                    ),
                )
                for c in conversations
            ],
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="conversation_search",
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
    parser.add_argument("--domain", required=True)
    parser.add_argument("--space-id")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(domain=args.domain, space_id=UUID(args.space_id) if args.space_id else None),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

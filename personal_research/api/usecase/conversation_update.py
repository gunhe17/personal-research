from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.title import Title
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository

from personal_research.api.usecase import event_record
from personal_research.api.usecase import conversation_get_only_detail
from personal_research.api.usecase import conversation_get_only_root

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    domain: str
    id: UUID
    title: Any = None
    collected_id: Any = None


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    conversation = await ConversationRepository.get_by_id(
        session=session,
        id=input.id,
        account_id=account_id,
        domain=Domain.from_str(input.domain),
    )

    # update
    if isinstance(input.title, str):
        conversation = conversation.with_title(Title.from_str(input.title))
    if isinstance(input.collected_id, str):
        conversation = conversation.with_collected_id(
            await conversation_get_only_root.run(
                session=session,
                collected_id=input.collected_id,
            )
        )

    # persist
    event, updated = ConversationEvent.updated(
        conversation=await ConversationRepository.update(
            session=session,
            entity=conversation,
        ),
    )

    # return
    return Output(
        data=await conversation_get_only_detail.run(
            session=session,
            conversation=updated,
        ),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="conversation_update",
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
    parser.add_argument("--domain", required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--title")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(domain=args.domain, id=UUID(args.id), title=args.title),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

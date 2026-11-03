from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.conversation import Conversation
from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.title import Title
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.space.space_repository import SpaceRepository

from personal_research.api.usecase import event_record
from personal_research.api.usecase import conversation_get_only_root
from personal_research.api.usecase import conversation_queue

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    domain: str
    space_id: UUID | None = None
    collected_id: Any = None
    title: Any = None
    question: Any = None
    client_id: Any = None


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # find
    domain = Domain.from_str(input.domain)
    space = (
        await SpaceRepository.get_by_id(
            session=session,
            id=input.space_id or UUID(int=0),
            account_id=account_id,
        )
        if domain.is_space()
        else None
    )

    # create
    event, conversation = ConversationEvent.created(
        conversation=await ConversationRepository.add(
            session=session,
            entity=Conversation.new(
                account_id=account_id,
                domain=domain,
                space_id=space.id if space else None,
                collected_id=await conversation_get_only_root.run(
                    session=session,
                    collected_id=str(input.collected_id or ""),
                ),
                title=Title.from_str(
                    (input.title.strip() if isinstance(input.title, str) else "") or "새 대화",
                ),
            ),
        ),
    )
    sources = [event]
    data = conversation.to_dict()

    # question
    if isinstance(input.question, str) and input.question.strip():
        question, queued = await conversation_queue.run(
            session=session,
            conversation=conversation,
            content=input.question,
            client_id=input.client_id,
        )
        sources += queued
        data["question"] = question.to_dict()

    # return
    return Output(
        data=data,
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="conversation_create",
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
    parser.add_argument("--account-id", required=True)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--space-id")
    parser.add_argument("--question")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(domain=args.domain, space_id=args.space_id, question=args.question),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

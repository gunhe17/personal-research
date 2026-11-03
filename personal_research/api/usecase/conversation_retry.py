from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import CodexMissingError
from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.conversation_event import MessageEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.conversation.message.status import Status

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.agent.cli.client import agent

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    domain: str
    id: UUID
    message_id: UUID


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
    message = await ConversationRepository.get_message_by_id(
        session=session,
        id=input.message_id,
        conversation_id=conversation.id,
    )
    if not agent.available(runner="codex"):
        raise CodexMissingError()

    # retry
    sources = []
    if message.status is not None and message.status.is_retryable():
        queued = await ConversationRepository.update_message(
            session=session,
            entity=message.with_status(Status.queued()),
            status_was=message.status,
        )
        if queued is not None:
            sources.append(MessageEvent.updated(message=queued)[0])

    # return
    return Output(
        data={"ok": True},
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="conversation_retry",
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
    parser.add_argument("--id", required=True)
    parser.add_argument("--message-id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(domain=args.domain, id=UUID(args.id), message_id=UUID(args.message_id)),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

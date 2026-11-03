from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import RestoreTargetInvalidError
from personal_research.api.domain.common.exception import SpaceDeletedError
from personal_research.api.domain.space.space_event import SpaceEvent
from personal_research.api.domain.space.space_repository import SpaceRepository
from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository

from personal_research.api.usecase import event_record
from personal_research.api.usecase import space_get
from personal_research.api.usecase import conversation_get_only_detail

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    kind: Any = None
    domain: Any = None
    id: UUID


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # space
    if input.kind == "space":
        removed = await SpaceRepository.get_deleted_by_id(
            session=session,
            id=input.id,
            account_id=account_id,
        )
        await ConversationRepository.restore_by_space_id(
            session=session,
            space_id=removed.id,
            deleted_at=removed.deleted_at,
        )
        recorded = await event_record.run(
            session=session,
            id=event_group_id,
            name="trash_restore",
            sources=[
                SpaceEvent.updated(
                    space=await SpaceRepository.restore_by_id(
                        session=session,
                        id=removed.id,
                        account_id=account_id,
                    ),
                )[0],
            ],
            actor_account_id=account_id,
        )
        found = await space_get.run(
            session=session,
            event_group_id=event_group_id,
            input=space_get.Input(id=removed.id),
            account_id=account_id,
        )
        return Output(
            data=found.data,
            event=[e.to_dict() for e in recorded] + found.event,
        )

    # conversation
    if input.kind != "conversation" or input.domain not in Domain._allowed_list:
        raise RestoreTargetInvalidError()
    removed = await ConversationRepository.get_deleted_by_id(
        session=session,
        id=input.id,
        account_id=account_id,
        domain=Domain.from_str(input.domain),
    )
    if removed.domain.is_space() and not await SpaceRepository.exists_by_id(
        session=session,
        id=removed.space_id,
    ):
        raise SpaceDeletedError()
    event, conversation = ConversationEvent.updated(
        conversation=await ConversationRepository.restore_by_id(
            session=session,
            id=removed.id,
        ),
    )

    # return
    return Output(
        data=await conversation_get_only_detail.run(
            session=session,
            conversation=conversation,
        ),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="trash_restore",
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
    parser.add_argument("--kind", required=True)
    parser.add_argument("--domain")
    parser.add_argument("--id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(kind=args.kind, domain=args.domain, id=UUID(args.id)),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.space.space import Space
from personal_research.api.domain.space.title import Title
from personal_research.api.domain.space.space_event import MaterialEvent
from personal_research.api.domain.space.space_event import SpaceEvent
from personal_research.api.domain.space.space_repository import SpaceRepository
from personal_research.api.domain.space.material.material import Material
from personal_research.api.domain.space.material.kind import Kind
from personal_research.api.domain.space.material.content import Content

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    title: Any = None
    purpose: Any = None


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # create
    event, space = SpaceEvent.created(
        space=await SpaceRepository.add(
            session=session,
            entity=Space.new(
                account_id=account_id,
                title=Title.from_str(
                    (input.title.strip() if isinstance(input.title, str) else "") or "새 space",
                ),
            ),
        ),
    )
    sources = [event]
    if isinstance(input.purpose, str) and input.purpose:
        sources.append(
            MaterialEvent.created(
                material=await SpaceRepository.add_material(
                    session=session,
                    entity=Material.new(
                        space_id=space.id,
                        account_id=account_id,
                        kind=Kind.plan(),
                        title=Title.from_str("목적"),
                        content=Content.from_str(input.purpose),
                    ),
                ),
            )[0]
        )

    # return
    return Output(
        data={
            "id": str(space.id),
            "title": space.title.to_str(),
            "created_at": space.created_at.isoformat(),
        },
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="space_create",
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
    parser.add_argument("--title", default="")
    parser.add_argument("--purpose", default="")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(title=args.title, purpose=args.purpose),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

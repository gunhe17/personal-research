from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.space.title import Title
from personal_research.api.domain.space.space_event import MaterialEvent
from personal_research.api.domain.space.space_event import SpaceEvent
from personal_research.api.domain.space.space_repository import SpaceRepository
from personal_research.api.domain.space.material.material import Material
from personal_research.api.domain.space.material.kind import Kind
from personal_research.api.domain.space.material.content import Content

from personal_research.api.usecase import event_record
from personal_research.api.usecase import space_get

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    id: UUID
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
    # find
    space = await SpaceRepository.get_by_id(
        session=session,
        id=input.id,
        account_id=account_id,
    )
    sources = []

    # update
    if isinstance(input.title, str) and input.title.strip():
        sources.append(
            SpaceEvent.updated(
                space=await SpaceRepository.update(
                    session=session,
                    entity=space.with_title(Title.from_str(input.title)),
                ),
            )[0]
        )
    if isinstance(input.purpose, str):
        plan = await SpaceRepository.find_plan(
            session=session,
            space_id=space.id,
        )
        if plan is not None:
            sources.append(
                MaterialEvent.updated(
                    material=await SpaceRepository.update_material(
                        session=session,
                        entity=plan.with_text(title=plan.title, content=Content.from_str(input.purpose)),
                    ),
                )[0]
            )
        elif input.purpose:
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

    # persist
    recorded = await event_record.run(
        session=session,
        id=event_group_id,
        name="space_update",
        sources=sources,
        actor_account_id=account_id,
    )

    # return
    found = await space_get.run(
        session=session,
        event_group_id=event_group_id,
        input=space_get.Input(id=space.id),
        account_id=account_id,
    )
    return Output(
        data=found.data,
        event=[e.to_dict() for e in recorded] + found.event,
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-id", required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--title")
    parser.add_argument("--purpose")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(id=UUID(args.id), title=args.title, purpose=args.purpose),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

from __future__ import annotations

import argparse
import asyncio
from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import MaterialKindDeniedError
from personal_research.api.domain.common.exception import MaterialTextMissingError
from personal_research.api.domain.space.title import Title
from personal_research.api.domain.space.space_event import MaterialEvent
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
    space_id: UUID
    kind: Any = None
    title: Any = None
    content: Any = None


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    # validate
    kind = input.kind or "note"
    if kind not in Kind._allowed_list or kind == "plan":
        raise MaterialKindDeniedError()
    if not isinstance(input.title, str) or not input.title.strip() or not isinstance(input.content, (str, dict)):
        raise MaterialTextMissingError()

    # find
    space = await SpaceRepository.get_by_id(
        session=session,
        id=input.space_id,
        account_id=account_id,
    )

    # create
    event, material = MaterialEvent.created(
        material=await SpaceRepository.add_material(
            session=session,
            entity=Material.new(
                space_id=space.id,
                account_id=account_id,
                kind=Kind.from_str(kind),
                title=Title.from_str(input.title),
                content=(
                    Content.from_dict(input.content) if isinstance(input.content, dict) else Content.from_str(input.content)
                ),
            ),
        ),
    )

    # return
    return Output(
        data=material.to_dict(),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="material_create",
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
    parser.add_argument("--space-id", required=True)
    parser.add_argument("--kind", default="note")
    parser.add_argument("--title", required=True)
    parser.add_argument("--content", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(space_id=UUID(args.space_id), kind=args.kind, title=args.title, content=args.content),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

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
from personal_research.api.domain.space.material.kind import Kind
from personal_research.api.domain.space.material.content import Content

from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    id: UUID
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
    # find
    material = await SpaceRepository.get_material_by_id(
        session=session,
        id=input.id,
        account_id=account_id,
    )
    found = material.to_dict()
    kind = input.kind if input.kind is not None else found["kind"]
    title = input.title if input.title is not None else found["title"]
    content = input.content if input.content is not None else found["content"]

    # validate
    if kind not in Kind._allowed_list or kind == "plan":
        raise MaterialKindDeniedError()
    if not isinstance(title, str) or not title.strip() or not isinstance(content, (str, dict)):
        raise MaterialTextMissingError()
    await SpaceRepository.get_by_id(
        session=session,
        id=material.space_id,
        account_id=account_id,
    )

    # update
    event, updated = MaterialEvent.updated(
        material=await SpaceRepository.update_material(
            session=session,
            entity=material.with_text(
                title=Title.from_str(title),
                content=(
                    Content.from_dict(content) if isinstance(content, dict) else Content.from_str(content)
                ),
            ),
        ),
    )

    # return
    return Output(
        data=updated.to_dict(),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="material_update",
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
    parser.add_argument("--title")
    parser.add_argument("--content")
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(id=UUID(args.id), title=args.title, content=args.content),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

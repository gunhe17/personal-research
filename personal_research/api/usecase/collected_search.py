from __future__ import annotations

import argparse
import asyncio
import re

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_repository import CollectedRepository

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    q: str = ""
    limit: int = 8


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, input: Input) -> Output:
    wanted = [
        term.strip().lower() for term in input.q.split() if term.strip()
    ]

    # find
    contents = await CollectedRepository.search_contents(
        session=session,
        terms=wanted,
    )
    collected = {
        found.id: found
        for found in await CollectedRepository.find_by_ids(
            session=session,
            ids=list({content.collected_id for content in contents}),
        )
    }

    # rank
    scored = []
    for content in contents:
        body = content.body.to_str()
        lowered = body.lower()
        document = collected[content.collected_id]
        scored.append(
            {
                "id": str(document.id),
                "path": document.path.to_str(),
                "url": document.url.to_str(),
                "language": content.language.to_str(),
                "hits": sum(lowered.count(term) for term in wanted),
                "excerpt": _excerpt(body=body, lowered=lowered, term=wanted[0]),
            }
        )
    scored.sort(key=lambda found: (-found["hits"], found["path"]))

    # return
    return Output(
        data={"items": scored[:input.limit]},
        event=[],
    )


# #
# internal

def _excerpt(*, body: str, lowered: str, term: str) -> str:
    where = max(lowered.find(term), 0)
    start = max(0, where - 260 // 3)

    return re.sub(r"\s+", " ", body[start:start + 260]).strip()


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--q", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                input=Input(q=args.q),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

from __future__ import annotations

import asyncio
from pathlib import PurePosixPath

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.path import Path

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    pass


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, input: Input) -> Output:
    # find
    collected = await CollectedRepository.list_by_path(
        session=session,
    )

    # tree
    root: dict = {kind: {} for kind in Path.kinds()}
    for found in collected:
        languages = found.editions.languages()
        if "eng" not in languages:
            continue
        path = found.path.to_str()
        node = {
            "type": "file",
            "id": str(found.id),
            "name": found.path.name(),
            "path": path,
            "ext": PurePosixPath(path).suffix.lower(),
            "languages": languages,
            "published": found.meta.to_dict().get("published"),
        }
        parent = root
        for part in path.split("/")[:-1]:
            parent = parent.setdefault(part, {})
        parent[node["name"]] = node

    # return
    return Output(
        data={"root": "collected", "tree": _nodes(level=root, prefix="")},
        event=[],
    )


# #
# internal

def _nodes(*, level: dict, prefix: str) -> list[dict]:
    listed = []
    for name, value in level.items():
        if value.get("type") == "file":
            listed.append(value)
        else:
            path = f"{prefix}/{name}".lstrip("/")
            listed.append({"type": "dir", "name": name, "path": path, "children": _nodes(level=value, prefix=path)})

    return sorted(listed, key=lambda node: (node["type"] != "dir", node.get("published") or "~", node["name"].lower()))


# #
# cli

async def _main():
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                input=Input(),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

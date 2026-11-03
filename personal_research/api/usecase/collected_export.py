from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path as FilePath

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.content.language import Language

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    folder: str


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, input: Input) -> Output:
    folder = FilePath(input.folder)

    # find
    collected = await CollectedRepository.list_by_path(
        session=session,
    )

    # export
    documents = 0
    for found in collected:
        for language in found.editions.languages():
            content = await CollectedRepository.find_content(
                session=session,
                collected_id=found.id,
                language=Language.from_str(language),
            )
            _write(path=folder / language / found.path.to_str(), text=content.body.to_str())
            documents += 1
        _write(
            path=folder / "meta" / f"{found.path.to_str()}.json",
            text=json.dumps({"id": str(found.id), "url": found.url.to_str(), **found.meta.to_dict()}, ensure_ascii=False, indent=2) + "\n",
        )

    # return
    return Output(
        data=f"{documents} documents and {len(collected)} metadata rows exported to {folder}",
        event=[],
    )


# #
# internal

def _write(*, path: FilePath, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                input=Input(folder=args.folder),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

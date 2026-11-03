from __future__ import annotations

import asyncio
import re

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

    # list
    lines, group = [], None
    for language in (Language.eng(), Language.kor()):
        for found in collected:
            number = found.editions.version(language=language)
            if not number or not found.path.is_document():
                continue
            content = await CollectedRepository.find_content(
                session=session,
                collected_id=found.id,
                language=language,
            )
            path = found.path.to_str()
            kind, _, rest = path.partition("/")
            current = f"{language.to_str()}/{kind}/{rest.partition('/')[0]}"
            if current != group:
                lines.append(f"\n[{current}]")
                group = current
            edition = f" v{number}" if number > 1 else ""
            lines.append(f"  {path}{edition}  {_title(path=path, body=content.body.to_str())}")

    # return
    return Output(
        data=lines,
        event=[],
    )


# #
# internal

def _title(*, path: str, body: str) -> str:
    if path.endswith(".html"):
        matched = re.search(r"<title>([^<]*)</title>", body)
        return matched.group(1).strip() if matched else ""
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()

    return ""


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

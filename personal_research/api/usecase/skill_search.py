from __future__ import annotations

import asyncio

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import SkillsUnavailableError

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.agent.common.exception import AgentError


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
async def run(*, input: Input) -> Output:
    # search
    try:
        skills = await agent.skills()

    except (AgentError, OSError) as exc:
        raise SkillsUnavailableError(reason=getattr(exc, "message", None) or str(exc))

    # return
    return Output(
        data={"items": skills},
        event=[],
    )


# #
# cli

if __name__ == "__main__":
    print(
        asyncio.run(
            run(
                input=Input(),
            )
        )
    )

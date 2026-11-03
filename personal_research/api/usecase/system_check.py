from __future__ import annotations

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.config import get_postgres_config

from personal_research.api.infrastructure.agent.cli.client import agent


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
def run(*, input: Input) -> Output:
    # return
    return Output(
        data={
            "ok": True,
            "codex_available": agent.available(runner="codex"),
            "database": get_postgres_config().POSTGRES_DB,
        },
        event=[],
    )


# #
# cli

if __name__ == "__main__":
    print(
        run(
            input=Input(),
        )
    )

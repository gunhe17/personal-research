from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.llm.llm import Llm
from personal_research.api.domain.llm.runner import Runner
from personal_research.api.domain.llm.text import Text
from personal_research.api.domain.llm.command import Command
from personal_research.api.domain.llm.exit_code import ExitCode
from personal_research.api.domain.llm.moment import Moment
from personal_research.api.domain.llm.llm_repository import LlmRepository


# #
# usecase

@typecheck
async def run(
    *,
    session,
    account_id: UUID,
    provider: str,
    model: str,
    purpose: str,
    owner_id: str,
    command: list,
    request: str,
    response: str,
    stderr: str,
    exit_code: int | None,
    started_at: datetime,
    auth: str = "",
) -> UUID:
    # persist
    created = await LlmRepository.add(
        session=session,
        entity=Llm.new(
            account_id=account_id,
            runner=Runner.from_str(provider),
            model=Text.from_str(model),
            purpose=Text.from_str(purpose),
            owner_id=Text.from_str(owner_id),
            command=Command.from_list(command),
            request=Text.from_str(request),
            response=Text.from_str(response),
            stderr=Text.from_str(stderr),
            exit_code=(
                ExitCode.from_int(exit_code) if exit_code is not None else None
            ),
            started_at=Moment.from_datetime(started_at),
            finished_at=Moment.from_datetime(datetime.now(timezone.utc)),
            auth=Text.from_str(auth),
        ),
    )

    return created.id

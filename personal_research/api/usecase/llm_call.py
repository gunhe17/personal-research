from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.method import Method

from personal_research.api.usecase import llm_create
from personal_research.api.usecase import setting_sync
from personal_research.api.usecase import setting_get_only_environment

from personal_research.api.infrastructure.agent.cli.client import agent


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
    method: str,
    command: list,
    request: str,
    cwd: str,
    stdin: str,
    timeout: int,
) -> tuple:
    found = Provider.from_str(provider)
    started_at = datetime.now(timezone.utc)
    exit_code, stdout, stderr = -1, "", ""

    # run
    try:
        exit_code, stdout, stderr = await agent.run(
            id=owner_id,
            command=command,
            cwd=cwd,
            env=await setting_get_only_environment.run(
                session=session,
                account_id=account_id,
                provider=provider,
                method=method,
            ),
            stdin=stdin,
            timeout=timeout,
        )

    # record
    finally:
        if Method.from_str(method).is_plan():
            await setting_sync.run(
                session=session,
                account_id=account_id,
                provider=provider,
                method=method,
            )
        await llm_create.run(
            session=session,
            account_id=account_id,
            provider=found.runner(),
            model=model,
            purpose=purpose,
            owner_id=owner_id,
            command=command,
            request=request,
            response=stdout,
            stderr=stderr,
            exit_code=exit_code,
            started_at=started_at,
            auth=method,
        )

    return exit_code, stdout, stderr

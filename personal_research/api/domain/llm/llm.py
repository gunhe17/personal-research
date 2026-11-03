from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.llm.runner import Runner
from personal_research.api.domain.llm.text import Text
from personal_research.api.domain.llm.command import Command
from personal_research.api.domain.llm.exit_code import ExitCode
from personal_research.api.domain.llm.moment import Moment


@dataclass(frozen=True, kw_only=True)
class Llm(CoreEntity):
    account_id: UUID
    runner: Runner
    model: Text
    purpose: Text
    owner_id: Text
    command: Command
    request: Text
    response: Text
    stderr: Text
    exit_code: ExitCode | None
    started_at: Moment
    finished_at: Moment
    auth: Text

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        account_id: UUID,
        runner: Runner,
        model: Text,
        purpose: Text,
        owner_id: Text,
        command: Command,
        request: Text,
        response: Text,
        stderr: Text,
        exit_code: ExitCode | None,
        started_at: Moment,
        finished_at: Moment,
        auth: Text,
    ) -> "Llm":
        llm = cls(
            account_id=account_id,
            runner=runner,
            model=model,
            purpose=purpose,
            owner_id=owner_id,
            command=command,
            request=request,
            response=response,
            stderr=stderr,
            exit_code=exit_code,
            started_at=started_at,
            finished_at=finished_at,
            auth=auth,
            by_factory=True,
        )
        return llm

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "runner": self.runner.to_str(),
            "model": self.model.to_str(),
            "purpose": self.purpose.to_str(),
            "owner_id": self.owner_id.to_str(),
            "exit_code": (
                self.exit_code.to_int() if self.exit_code else None
            ),
            "started_at": self.started_at.to_str(),
            "finished_at": self.finished_at.to_str(),
            "auth": self.auth.to_str(),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "runner": self.runner.to_str(),
            "model": self.model.to_str(),
            "purpose": self.purpose.to_str(),
            "owner_id": self.owner_id.to_str(),
            "command": self.command.to_list(),
            "request": self.request.to_str(),
            "response": self.response.to_str(),
            "stderr": self.stderr.to_str(),
            "exit_code": (
                self.exit_code.to_int() if self.exit_code else None
            ),
            "started_at": self.started_at.to_datetime(),
            "finished_at": self.finished_at.to_datetime(),
            "auth": self.auth.to_str(),
        }

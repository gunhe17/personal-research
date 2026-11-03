from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, Integer, String, Text as SqlText, Uuid, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.llm.llm import Llm
from personal_research.api.domain.llm.runner import Runner
from personal_research.api.domain.llm.text import Text
from personal_research.api.domain.llm.command import Command
from personal_research.api.domain.llm.exit_code import ExitCode
from personal_research.api.domain.llm.moment import Moment

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class LlmModel(CoreModel):
    __tablename__ = "llms"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    account_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
        info={"scope": "account"},
    )
    runner: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    model: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    purpose: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    owner_id: Mapped[str] = mapped_column(
        String,
        nullable=False,
        index=True,
        info={"ref_by": "purpose"},
    )
    command: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
    )
    request: Mapped[str] = mapped_column(
        SqlText,
        nullable=False,
    )
    response: Mapped[str] = mapped_column(
        SqlText,
        nullable=False,
    )
    stderr: Mapped[str] = mapped_column(
        SqlText,
        nullable=False,
    )
    exit_code: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    finished_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    auth: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )


# #
# mapper

def _to_llm(model: LlmModel) -> Llm:
    llm = Llm(
        id=model.id,
        account_id=model.account_id,
        runner=Runner.from_str(model.runner),
        model=Text.from_str(model.model),
        purpose=Text.from_str(model.purpose),
        owner_id=Text.from_str(model.owner_id),
        command=Command.from_list(model.command),
        request=Text.from_str(model.request),
        response=Text.from_str(model.response),
        stderr=Text.from_str(model.stderr),
        exit_code=(
            ExitCode.from_int(model.exit_code) if model.exit_code is not None else None
        ),
        started_at=Moment.from_datetime(model.started_at),
        finished_at=Moment.from_datetime(model.finished_at),
        auth=Text.from_str(model.auth),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return llm


# #
# repository

class LlmRepository(PostgresRepository[Llm, LlmModel]):
    model = LlmModel
    mapper = _to_llm

    # #
    # read

    @classmethod
    @typecheck
    async def usage_by_account_id(cls, *, session: AsyncSession, account_id: UUID, since: datetime) -> list[tuple[str, str, int, datetime]]:
        # ponytail: base 에 집계 코어가 없어 GROUP BY 를 여기서 조립한다. 두 번째 집계가 생기면 PostgresRepository 로 올린다
        result = await session.execute(
            select(
                LlmModel.runner,
                LlmModel.auth,
                func.count().filter(LlmModel.started_at >= since),
                func.max(LlmModel.started_at),
            )
            .where(
                LlmModel.deleted_at.is_(None),
                LlmModel.account_id == account_id,
                LlmModel.auth != "",
                LlmModel.exit_code == 0,
            )
            .group_by(LlmModel.runner, LlmModel.auth)
        )
        return [
            (runner, auth, month, last) for runner, auth, month, last in result
        ]

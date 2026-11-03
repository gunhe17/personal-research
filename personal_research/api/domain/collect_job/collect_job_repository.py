from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, String, Text, Uuid, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import NotFoundError

from personal_research.api.domain.collected.path import Path

from personal_research.api.domain.collect_job.collect_job import CollectJob
from personal_research.api.domain.collect_job.reference import Reference
from personal_research.api.domain.collect_job.kind import Kind
from personal_research.api.domain.collect_job.state import State
from personal_research.api.domain.collect_job.progress import Progress
from personal_research.api.domain.collect_job.finished_at import FinishedAt

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class CollectJobModel(CoreModel):
    __tablename__ = "collect_jobs"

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
    conversation_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"ref": "conversations"},
    )
    collected_id: Mapped[UUID | None] = mapped_column(
        Uuid,
        nullable=True,
        info={"ref": "collected"},
    )
    input: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    kind: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )
    state: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    progress: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
    )
    path: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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

def _to_collect_job(model: CollectJobModel) -> CollectJob:
    collect_job = CollectJob(
        id=model.id,
        account_id=model.account_id,
        conversation_id=model.conversation_id,
        reference=Reference.from_str(model.input),
        kind=(
            Kind.from_str(model.kind) if model.kind else None
        ),
        state=State.from_str(model.state),
        progress=Progress.from_list(model.progress),
        collected_id=model.collected_id,
        path=(
            Path.from_str(model.path) if model.path else None
        ),
        finished_at=(
            FinishedAt.from_datetime(model.finished_at) if model.finished_at else None
        ),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return collect_job


# #
# repository

class CollectJobRepository(PostgresRepository[CollectJob, CollectJobModel]):
    model = CollectJobModel
    mapper = _to_collect_job

    # #
    # read

    @classmethod
    @typecheck
    async def get_by_id(cls, *, session: AsyncSession, id: UUID) -> CollectJob:
        collect_job = await cls.find_by_id(session=session, id=id)
        if collect_job is None:
            raise NotFoundError("수집 작업", str(id))
        return collect_job

    @classmethod
    @typecheck
    async def get_by_id_and_account(cls, *, session: AsyncSession, id: UUID, account_id: UUID) -> CollectJob:
        collect_job = await cls._find(
            session=session,
            where=[
                CollectJobModel.id == id,
                CollectJobModel.account_id == account_id,
            ],
        )
        if collect_job is None:
            raise NotFoundError("수집 작업", str(id))
        return collect_job

    @classmethod
    @typecheck
    async def list_recent_by_account(cls, *, session: AsyncSession, account_id: UUID, limit: int) -> list[CollectJob]:
        return await cls._filter(
            session=session,
            where=[CollectJobModel.account_id == account_id],
            order_by="created_at",
            descending=True,
            limit=limit,
        )

    # #
    # update

    @classmethod
    @typecheck
    async def update(cls, *, session: AsyncSession, entity: CollectJob) -> CollectJob:
        collect_job = await cls._update(session=session, entity=entity)
        if collect_job is None:
            raise NotFoundError("수집 작업", str(entity.id))
        return collect_job

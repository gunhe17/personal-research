from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, Uuid, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.opened.opened import Opened

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class OpenedModel(CoreModel):
    __tablename__ = "opened"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    account_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"scope": "account"},
    )
    collected_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"ref": "collected"},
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

    __table_args__ = (
        Index(
            "uq_opened_account_collected_active",
            "account_id",
            "collected_id",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )


# #
# mapper

def _to_opened(model: OpenedModel) -> Opened:
    opened = Opened(
        id=model.id,
        account_id=model.account_id,
        collected_id=model.collected_id,
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return opened


# #
# repository

class OpenedRepository(PostgresRepository[Opened, OpenedModel]):
    model = OpenedModel
    mapper = _to_opened

    # #
    # update

    @classmethod
    @typecheck
    async def put_by_account_and_collected(cls, *, session: AsyncSession, entity: Opened) -> Opened:
        found = await cls._find(
            session=session,
            where=[
                OpenedModel.account_id == entity.account_id,
                OpenedModel.collected_id == entity.collected_id,
            ],
        )
        if found is None:
            return await cls.add(session=session, entity=entity)
        return await cls._update(session=session, entity=found)

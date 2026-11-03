from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String, Text, Uuid, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.log.log import Log
from personal_research.api.domain.log.level import Level
from personal_research.api.domain.log.message import Message

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class LogModel(CoreModel):
    __tablename__ = "logs"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    level: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.clock_timestamp(),
        nullable=False,
        index=True,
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
        {"info": {"scope": "global"}},
    )


# #
# mapper

def _to_log(model: LogModel) -> Log:
    log = Log(
        id=model.id,
        level=Level.from_str(model.level),
        message=Message.from_str(model.message),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return log


# #
# repository

class LogRepository(PostgresRepository[Log, LogModel]):
    model = LogModel
    mapper = _to_log

    # #
    # read

    @classmethod
    @typecheck
    async def list_recent(cls, *, session: AsyncSession, limit: int, level: Level | None) -> list[Log]:
        return await cls._filter(
            session=session,
            where=(
                [LogModel.level == level.to_str()] if level is not None else []
            ),
            order_by="created_at",
            descending=True,
            limit=limit,
        )

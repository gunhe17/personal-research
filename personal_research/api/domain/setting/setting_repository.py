from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, Index, String, Uuid, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.setting import Setting
from personal_research.api.domain.setting.kind import Kind
from personal_research.api.domain.setting.value import Value
from personal_research.api.domain.setting.ciphertext import Ciphertext

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class SettingModel(CoreModel):
    __tablename__ = "settings"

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
    kind: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    value: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )
    secret: Mapped[str] = mapped_column(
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

    __table_args__ = (
        Index(
            "uq_settings_account_kind_active",
            "account_id",
            "kind",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )


# #
# mapper

def _to_setting(model: SettingModel) -> Setting:
    setting = Setting(
        id=model.id,
        account_id=model.account_id,
        kind=Kind.from_str(model.kind),
        value=Value.from_dict(model.value),
        secret=Ciphertext.from_str(model.secret),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return setting


# #
# repository

class SettingRepository(PostgresRepository[Setting, SettingModel]):
    model = SettingModel
    mapper = _to_setting

    # #
    # read

    @classmethod
    @typecheck
    async def list_by_account_id(cls, *, session: AsyncSession, account_id: UUID) -> list[Setting]:
        return await cls._filter(
            session=session,
            where=[SettingModel.account_id == account_id],
            order_by="kind",
        )

    @classmethod
    @typecheck
    async def find_by_account_id_and_kind(cls, *, session: AsyncSession, account_id: UUID, kind: Kind) -> Setting | None:
        return await cls._find(
            session=session,
            where=[
                SettingModel.account_id == account_id,
                SettingModel.kind == kind.to_str(),
            ],
        )

    # #
    # command

    @classmethod
    @typecheck
    async def set_by_account_id_and_kind(
        cls,
        *,
        session: AsyncSession,
        account_id: UUID,
        kind: Kind,
        value: Value,
        secret: Ciphertext,
    ) -> Setting:
        # upsert
        existing = await cls.find_by_account_id_and_kind(
            session=session,
            account_id=account_id,
            kind=kind,
        )
        if existing is not None:
            updated = await cls.update(
                session=session,
                entity=existing.with_value(value).with_secret(secret),
            )
            if updated is not None:
                return updated
        return await cls.add(
            session=session,
            entity=Setting.new(account_id=account_id, kind=kind, value=value, secret=secret),
        )

    @classmethod
    @typecheck
    async def remove_by_account_id_and_kind(cls, *, session: AsyncSession, account_id: UUID, kind: Kind) -> Setting | None:
        existing = await cls.find_by_account_id_and_kind(
            session=session,
            account_id=account_id,
            kind=kind,
        )
        if existing is None:
            return None

        # 지운 행에도 암호문이 남지 않게 비우고 지운다
        await cls.update(
            session=session,
            entity=existing.with_secret(Ciphertext.from_str("")),
        )
        return await cls.remove_by_id(
            session=session,
            id=existing.id,
        )

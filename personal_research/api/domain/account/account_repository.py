from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, String, Uuid, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import AlreadyExistsError, NotFoundError

from personal_research.api.domain.account.account import Account
from personal_research.api.domain.account.name import Name
from personal_research.api.domain.account.email import Email
from personal_research.api.domain.account.password_hash import PasswordHash
from personal_research.api.domain.account.role import Role

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository
from personal_research.api.infrastructure.database.common.exception import UniqueViolationError


# #
# model

class AccountModel(CoreModel):
    __tablename__ = "accounts"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
        info={"scope": "account"},
    )
    name: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    password_hash: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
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
            "uq_accounts_email_active",
            "email",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )


# #
# mapper

def _to_account(model: AccountModel) -> Account:
    account = Account(
        id=model.id,
        name=Name.from_str(model.name),
        email=Email.from_str(model.email),
        password_hash=PasswordHash.from_str(model.password_hash),
        role=Role.from_str(model.role),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return account


# #
# repository

class AccountRepository(PostgresRepository[Account, AccountModel]):
    model = AccountModel
    mapper = _to_account

    # #
    # create

    @classmethod
    @typecheck
    async def add_unique_by_email(cls, *, session: AsyncSession, entity: Account) -> Account:
        try:
            await cls._ensure_unique(session=session, entity=entity, unique=["email"])
        except UniqueViolationError:
            raise AlreadyExistsError("Account", entity.email.to_str())
        return await cls.add(session=session, entity=entity)

    # #
    # read

    @classmethod
    @typecheck
    async def find_by_email(cls, *, session: AsyncSession, email: Email) -> Account | None:
        return await cls._find_by(session=session, column="email", value=email.to_str())

    @classmethod
    @typecheck
    async def get_by_email(cls, *, session: AsyncSession, email: Email) -> Account:
        account = await cls.find_by_email(session=session, email=email)
        if account is None:
            raise NotFoundError("Account", email.to_str())
        return account

    @classmethod
    @typecheck
    async def get_by_id(cls, *, session: AsyncSession, id: UUID) -> Account:
        account = await cls.find_by_id(session=session, id=id)
        if account is None:
            raise NotFoundError("Account", str(id))
        return account

    @classmethod
    @typecheck
    async def verify_admin_by_id(cls, *, session: AsyncSession, id: UUID) -> bool:
        count = await cls._count(
            session=session,
            where=[
                AccountModel.id == id,
                AccountModel.role == Role.admin().to_str(),
            ],
        )
        return count > 0

    @classmethod
    @typecheck
    async def list_active(cls, *, session: AsyncSession) -> list[Account]:
        return await cls._filter(session=session, order_by="created_at")

    @classmethod
    @typecheck
    async def list_deleted(cls, *, session: AsyncSession) -> list[Account]:
        return await cls._filter(session=session, order_by="deleted_at", descending=True, deleted=True)

    # #
    # update

    @classmethod
    @typecheck
    async def update(cls, *, session: AsyncSession, entity: Account) -> Account:
        account = await cls._update(session=session, entity=entity)
        if account is None:
            raise NotFoundError("Account", str(entity.id))
        return account

    # #
    # restore

    @classmethod
    @typecheck
    async def restore_unique_by_email(cls, *, session: AsyncSession, id: UUID) -> Account:
        removed = await cls._find(session=session, where=[AccountModel.id == id], deleted=True)
        if removed is None:
            raise NotFoundError("Account", str(id))
        if await cls._exists_by(session=session, column="email", value=removed.email.to_str()):
            raise AlreadyExistsError("Account", removed.email.to_str())
        account = await cls._restore(session=session, id=id)
        if account is None:
            raise NotFoundError("Account", str(id))
        return account

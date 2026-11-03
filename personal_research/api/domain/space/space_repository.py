from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import NotFoundError

from personal_research.api.domain.space.space import Space
from personal_research.api.domain.space.title import Title
from personal_research.api.domain.space.material.material import Material
from personal_research.api.domain.space.material.material_model import MaterialModel
from personal_research.api.domain.space.material.material_model import to_material

from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class SpaceModel(CoreModel):
    __tablename__ = "spaces"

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
    title: Mapped[str] = mapped_column(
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

def _to_space(model: SpaceModel) -> Space:
    space = Space(
        id=model.id,
        account_id=model.account_id,
        title=Title.from_str(model.title),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return space


# #
# repository

class SpaceRepository(PostgresRepository[Space, SpaceModel]):
    model = SpaceModel
    mapper = _to_space

    # #
    # read

    @classmethod
    @typecheck
    async def get_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID) -> Space:
        space = await cls._find(
            session=session,
            where=[
                SpaceModel.id == id,
                SpaceModel.account_id == account_id,
            ],
        )
        if space is None:
            raise NotFoundError("Space", str(id))
        return space

    @classmethod
    @typecheck
    async def search(cls, *, session: AsyncSession, account_id: UUID) -> list[Space]:
        return await cls._filter(session=session, where=[SpaceModel.account_id == account_id], order_by="updated_at", descending=True)

    @classmethod
    @typecheck
    async def search_deleted(cls, *, session: AsyncSession, account_id: UUID) -> list[Space]:
        return await cls._filter(
            session=session,
            where=[SpaceModel.account_id == account_id],
            order_by="deleted_at",
            descending=True,
            deleted=True,
        )

    @classmethod
    @typecheck
    async def get_deleted_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID) -> Space:
        space = await cls._find(
            session=session,
            where=[
                SpaceModel.id == id,
                SpaceModel.account_id == account_id,
            ],
            deleted=True,
        )
        if space is None:
            raise NotFoundError("Space", str(id))
        return space

    # #
    # update

    @classmethod
    @typecheck
    async def update(cls, *, session: AsyncSession, entity: Space) -> Space:
        space = await cls._update(session=session, entity=entity)
        if space is None:
            raise NotFoundError("Space", str(entity.id))
        return space

    # #
    # delete

    @classmethod
    @typecheck
    async def remove_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID) -> Space:
        space = await cls._remove(session=session, id=id, where=[SpaceModel.account_id == account_id])
        if space is None:
            raise NotFoundError("Space", str(id))
        await cls._rows_update(
            session=session,
            model=MaterialModel,
            where=[
                MaterialModel.space_id == id,
                MaterialModel.deleted_at.is_(None),
            ],
            values={"deleted_at": space.deleted_at},
        )
        return space

    # #
    # restore

    @classmethod
    @typecheck
    async def restore_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID) -> Space:
        removed = await cls.get_deleted_by_id(
            session=session,
            id=id,
            account_id=account_id,
        )
        await cls._rows_update(
            session=session,
            model=MaterialModel,
            where=[
                MaterialModel.space_id == id,
                MaterialModel.deleted_at == removed.deleted_at,
            ],
            values={"deleted_at": None, "updated_at": func.now()},
        )
        space = await cls._restore(session=session, id=id)
        if space is None:
            raise NotFoundError("Space", str(id))
        return space

    # #
    # material

    @classmethod
    @typecheck
    async def search_materials(cls, *, session: AsyncSession, space_id: UUID) -> list[Material]:
        models = await cls._rows_select(
            session=session,
            model=MaterialModel,
            where=[MaterialModel.space_id == space_id],
            order_by="created_at",
        )
        # ponytail: kind 순서는 파이썬 안정 정렬, base 가 다중 키 정렬을 받으면 SQL 로
        return sorted(
            (to_material(m) for m in models),
            key=lambda m: m.kind.rank(),
        )

    @classmethod
    @typecheck
    async def find_plan(cls, *, session: AsyncSession, space_id: UUID) -> Material | None:
        models = await cls._rows_select(
            session=session,
            model=MaterialModel,
            where=[
                MaterialModel.space_id == space_id,
                MaterialModel.kind == "plan",
            ],
            limit=1,
        )
        return to_material(models[0]) if models else None

    @classmethod
    @typecheck
    async def get_material_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID) -> Material:
        models = await cls._rows_select(
            session=session,
            model=MaterialModel,
            where=[
                MaterialModel.id == id,
                MaterialModel.account_id == account_id,
            ],
            limit=1,
        )
        if not models:
            raise NotFoundError("Material", str(id))
        return to_material(models[0])

    @classmethod
    @typecheck
    async def count_materials_deleted_with(cls, *, session: AsyncSession, space: Space) -> int:
        return await cls._rows_count(
            session=session,
            model=MaterialModel,
            where=[
                MaterialModel.space_id == space.id,
                MaterialModel.kind != "plan",
                MaterialModel.deleted_at == space.deleted_at,
            ],
            deleted=True,
        )

    @classmethod
    @typecheck
    async def add_material(cls, *, session: AsyncSession, entity: Material) -> Material:
        [model] = await cls._rows_insert(
            session=session,
            model=MaterialModel,
            payloads=[entity.to_model()],
        )
        return to_material(model)

    @classmethod
    @typecheck
    async def update_material(cls, *, session: AsyncSession, entity: Material) -> Material:
        payload = entity.to_model()
        id = payload.pop("id")
        models = await cls._rows_update(
            session=session,
            model=MaterialModel,
            where=[
                MaterialModel.id == id,
                MaterialModel.deleted_at.is_(None),
            ],
            values={**payload, "updated_at": func.now()},
        )
        if not models:
            raise NotFoundError("Material", str(id))
        return to_material(models[0])

    @classmethod
    @typecheck
    async def remove_material_by_id(cls, *, session: AsyncSession, id: UUID, account_id: UUID) -> Material:
        models = await cls._rows_update(
            session=session,
            model=MaterialModel,
            where=[
                MaterialModel.id == id,
                MaterialModel.account_id == account_id,
                MaterialModel.kind != "plan",
                MaterialModel.deleted_at.is_(None),
            ],
            values={"deleted_at": func.now()},
        )
        if not models:
            raise NotFoundError("Material", str(id))
        return to_material(models[0])

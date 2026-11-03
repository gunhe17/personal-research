from __future__ import annotations

from typing import Any, Callable, Generic, TypeVar, cast
from uuid import UUID

from sqlalchemy import ColumnElement, Table, func, insert, select
from sqlalchemy import update as sql_update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.model import Model as CoreModel

from personal_research.api.infrastructure.database.common.repository import Repository
from personal_research.api.infrastructure.database.common.exception import UniqueViolationError

E = TypeVar("E", bound=CoreEntity)
M = TypeVar("M", bound=CoreModel)


class PostgresRepository(Repository, Generic[E, M]):
    model: type[M]
    mapper: Callable[[M], E]

    # #
    # create

    @classmethod
    async def add(cls, *, session: AsyncSession, entity: E) -> E:
        [model] = await cls._rows_insert(
            session=session,
            model=cls.model,
            payloads=[entity.to_model()],
        )
        persisted = cls.mapper(model)
        return persisted

    @classmethod
    async def add_many(cls, *, session: AsyncSession, entities: list[E]) -> list[E]:
        models = await cls._rows_insert(
            session=session,
            model=cls.model,
            payloads=[e.to_model() for e in entities],
        )
        persisted = [cls.mapper(m) for m in models]
        return persisted

    # #
    # read

    @classmethod
    async def find_by_id(cls, *, session: AsyncSession, id: UUID) -> E | None:
        return await cls._find(session=session, where=[cls.model.id == id])  # type: ignore[attr-defined]

    @classmethod
    async def find_by_ids(cls, *, session: AsyncSession, ids: list[UUID]) -> list[E]:
        if not ids:
            return []
        return await cls._filter(session=session, where=[cls.model.id.in_(ids)])  # type: ignore[attr-defined]

    @classmethod
    async def exists_by_id(cls, *, session: AsyncSession, id: UUID) -> bool:
        return await cls._count(session=session, where=[cls.model.id == id]) > 0  # type: ignore[attr-defined]

    @classmethod
    async def list_all(cls, *, session: AsyncSession) -> list[E]:
        return await cls._filter(session=session)

    # #
    # update

    @classmethod
    async def update(cls, *, session: AsyncSession, entity: E) -> E | None:
        return await cls._update(session=session, entity=entity)

    @classmethod
    async def update_many(cls, *, session: AsyncSession, entities: list[E]) -> list[E | None]:
        persisted = [await cls.update(session=session, entity=entity) for entity in entities]
        return persisted

    # #
    # delete

    @classmethod
    async def remove_by_id(cls, *, session: AsyncSession, id: UUID) -> E | None:
        return await cls._remove(session=session, id=id)

    # #
    # restore

    @classmethod
    async def restore_by_id(cls, *, session: AsyncSession, id: UUID) -> E | None:
        return await cls._restore(session=session, id=id)

    # #
    # write

    @classmethod
    async def _update(
        cls,
        *,
        session: AsyncSession,
        entity: E,
        where: list[ColumnElement[bool]] | None = None,
    ) -> E | None:
        payload = entity.to_model()
        id = payload.pop("id")
        models = await cls._rows_update(
            session=session,
            model=cls.model,
            where=[
                cls.model.id == id,  # type: ignore[attr-defined]
                cls.model.deleted_at.is_(None),  # type: ignore[attr-defined]
                *(where or []),
            ],
            values={**payload, "updated_at": func.now()},
        )
        return cls.mapper(models[0]) if models else None

    @classmethod
    async def _remove(
        cls,
        *,
        session: AsyncSession,
        id: UUID,
        where: list[ColumnElement[bool]] | None = None,
    ) -> E | None:
        models = await cls._rows_update(
            session=session,
            model=cls.model,
            where=[
                cls.model.id == id,  # type: ignore[attr-defined]
                cls.model.deleted_at.is_(None),  # type: ignore[attr-defined]
                *(where or []),
            ],
            values={"deleted_at": func.now()},
        )
        return cls.mapper(models[0]) if models else None

    @classmethod
    async def _restore(
        cls,
        *,
        session: AsyncSession,
        id: UUID,
        where: list[ColumnElement[bool]] | None = None,
    ) -> E | None:
        models = await cls._rows_update(
            session=session,
            model=cls.model,
            where=[
                cls.model.id == id,  # type: ignore[attr-defined]
                cls.model.deleted_at.is_not(None),  # type: ignore[attr-defined]
                *(where or []),
            ],
            values={"deleted_at": None, "updated_at": func.now()},
        )
        return cls.mapper(models[0]) if models else None

    # #
    # query

    @classmethod
    async def _filter(
        cls,
        *,
        session: AsyncSession,
        where: list[ColumnElement[bool]] | None = None,
        order_by: str | None = None,
        descending: bool = False,
        limit: int | None = None,
        offset: int | None = None,
        deleted: bool = False,
    ) -> list[E]:
        models = await cls._rows_select(
            session=session,
            model=cls.model,
            where=where,
            order_by=order_by,
            descending=descending,
            limit=limit,
            offset=offset,
            deleted=deleted,
        )
        entities = [cls.mapper(m) for m in models]
        return entities

    @classmethod
    async def _find(
        cls,
        *,
        session: AsyncSession,
        where: list[ColumnElement[bool]] | None = None,
        order_by: str | None = None,
        descending: bool = False,
        deleted: bool = False,
    ) -> E | None:
        rows = await cls._filter(
            session=session,
            where=where,
            order_by=order_by,
            descending=descending,
            limit=1,
            deleted=deleted,
        )
        return rows[0] if rows else None

    @classmethod
    async def _count(
        cls,
        *,
        session: AsyncSession,
        where: list[ColumnElement[bool]] | None = None,
        deleted: bool = False,
    ) -> int:
        return await cls._rows_count(
            session=session,
            model=cls.model,
            where=where,
            deleted=deleted,
        )

    @classmethod
    async def _page(
        cls,
        *,
        session: AsyncSession,
        limit: int,
        offset: int = 0,
        where: list[ColumnElement[bool]] | None = None,
        order_by: str | None = None,
        descending: bool = False,
    ) -> tuple[list[E], int]:
        items = await cls._filter(
            session=session,
            where=where,
            order_by=order_by,
            descending=descending,
            limit=limit,
            offset=offset,
        )
        total = await cls._count(session=session, where=where)
        return items, total

    # #
    # query sugar

    @classmethod
    async def _find_by(cls, *, session: AsyncSession, column: str, value: Any) -> E | None:
        return await cls._find(session=session, where=[getattr(cls.model, column) == value])

    @classmethod
    async def _exists_by(cls, *, session: AsyncSession, column: str, value: Any) -> bool:
        return await cls._count(session=session, where=[getattr(cls.model, column) == value]) > 0

    @classmethod
    async def _filter_by(cls, *, session: AsyncSession, column: str, value: Any) -> list[E]:
        return await cls._filter(session=session, where=[getattr(cls.model, column) == value])

    @classmethod
    async def _filter_by_all(cls, *, session: AsyncSession, criteria: dict[str, Any]) -> list[E]:
        return await cls._filter(
            session=session,
            where=[getattr(cls.model, column) == value for column, value in criteria.items()],
        )

    # #
    # rows

    @classmethod
    async def _rows_select(
        cls,
        *,
        session: AsyncSession,
        model: type[CoreModel],
        where: list[ColumnElement[bool]] | None = None,
        order_by: str | None = None,
        descending: bool = False,
        limit: int | None = None,
        offset: int | None = None,
        deleted: bool = False,
    ) -> list[Any]:
        target = cast(Table, model.__table__)
        conditions = [cls._deleted_clause(model=model, deleted=deleted), *(where or [])]
        statement = (
            select(*target.c)
            .where(*conditions)
        )
        if order_by is not None:
            ordered = getattr(model, order_by)
            statement = statement.order_by(ordered.desc() if descending else ordered.asc())
        if offset is not None:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)
        result = await session.execute(statement)
        return [
            model(**row._mapping) for row in result
        ]

    @classmethod
    async def _rows_count(
        cls,
        *,
        session: AsyncSession,
        model: type[CoreModel],
        where: list[ColumnElement[bool]] | None = None,
        deleted: bool = False,
    ) -> int:
        target = cast(Table, model.__table__)
        conditions = [cls._deleted_clause(model=model, deleted=deleted), *(where or [])]
        count = await session.scalar(
            select(func.count())
            .select_from(target)
            .where(*conditions)
        )
        return count or 0

    @classmethod
    async def _rows_insert(
        cls,
        *,
        session: AsyncSession,
        model: type[CoreModel],
        payloads: list[dict],
        ignore_conflict: bool = False,
    ) -> list[Any]:
        if not payloads:
            return []
        target = cast(Table, model.__table__)
        statement = (
            pg_insert(target).values(payloads).on_conflict_do_nothing(index_elements=["id"])
            if ignore_conflict
            else insert(target).values(payloads)
        )
        result = await session.execute(statement.returning(*target.c))
        return [
            model(**row._mapping) for row in result
        ]

    @classmethod
    async def _rows_update(
        cls,
        *,
        session: AsyncSession,
        model: type[CoreModel],
        where: list[ColumnElement[bool]],
        values: dict,
    ) -> list[Any]:
        target = cast(Table, model.__table__)
        result = await session.execute(
            sql_update(target)
            .where(*where)
            .values(**values)
            .returning(*target.c)
        )
        return [
            model(**row._mapping) for row in result
        ]

    @classmethod
    def _deleted_clause(cls, *, model: type[CoreModel], deleted: bool) -> ColumnElement[bool]:
        column = model.deleted_at  # type: ignore[attr-defined]
        return column.is_not(None) if deleted else column.is_(None)

    # #
    # guard

    @classmethod
    async def _ensure_unique(
        cls,
        *,
        session: AsyncSession,
        entity: E,
        unique: list[str | tuple[str, ...]],
        exclude_id: UUID | None = None,
    ) -> None:
        payload = entity.to_model()
        for constraint in unique:
            columns = (constraint,) if isinstance(constraint, str) else tuple(constraint)
            where = [getattr(cls.model, c) == payload[c] for c in columns]
            if exclude_id is not None:
                where.append(cls.model.id != exclude_id)  # type: ignore[attr-defined]
            if await cls._count(session=session, where=where) > 0:
                raise UniqueViolationError()


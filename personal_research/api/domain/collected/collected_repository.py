from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, Index, String, Text, Uuid, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, aliased, mapped_column

from personal_research.api.core.model import Model as CoreModel
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import AlreadyExistsError, NotFoundError

from personal_research.api.domain.collected.collected import Collected
from personal_research.api.domain.collected.url import Url
from personal_research.api.domain.collected.path import Path
from personal_research.api.domain.collected.meta import Meta
from personal_research.api.domain.collected.editions import Editions

from personal_research.api.domain.collected.content.content import Content
from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.version import Version
from personal_research.api.domain.collected.content.decoration import Decoration
from personal_research.api.domain.collected.content.body import Body
from personal_research.api.domain.collected.content.content_model import ContentModel
from personal_research.api.domain.collected.content.content_model import _to_content

from personal_research.api.domain.collected.image.image import Image
from personal_research.api.domain.collected.image.image_model import ImageModel
from personal_research.api.domain.collected.image.image_model import _to_image

from personal_research.api.infrastructure.database.common.exception import UniqueViolationError
from personal_research.api.infrastructure.database.postgresql.repository import PostgresRepository


# #
# model

class CollectedModel(CoreModel):
    __tablename__ = "collected"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        index=True,
    )
    path: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    meta: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )
    editions: Mapped[dict] = mapped_column(
        JSON,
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
            "uq_collected_path_active",
            "path",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        {"info": {"scope": "global"}},
    )


# #
# mapper

def _to_collected(model: CollectedModel) -> Collected:
    collected = Collected(
        id=model.id,
        url=Url.from_str(model.url),
        path=Path.from_str(model.path),
        meta=Meta.from_dict(model.meta),
        editions=Editions.from_dict(model.editions),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return collected


# #
# repository

class CollectedRepository(PostgresRepository[Collected, CollectedModel]):
    model = CollectedModel
    mapper = _to_collected

    # #
    # create

    @classmethod
    @typecheck
    async def add_unique_by_path(cls, *, session: AsyncSession, entity: Collected) -> Collected:
        try:
            await cls._ensure_unique(session=session, entity=entity, unique=["path"])
        except UniqueViolationError:
            raise AlreadyExistsError("Collected", entity.path.to_str())
        return await cls.add(session=session, entity=entity)

    # #
    # read

    @classmethod
    @typecheck
    async def get_by_id(cls, *, session: AsyncSession, id: UUID) -> Collected:
        collected = await cls.find_by_id(session=session, id=id)
        if collected is None:
            raise NotFoundError("문서", str(id))
        return collected

    @classmethod
    @typecheck
    async def find_by_reference(cls, *, session: AsyncSession, reference: str) -> Collected | None:
        wanted = reference.strip()
        where = [
            CollectedModel.path == wanted,
            func.rtrim(CollectedModel.url, "/") == wanted.rstrip("/"),
        ]
        if _uuid(wanted) is not None:
            where.append(CollectedModel.id == _uuid(wanted))
        return await cls._find(session=session, where=[or_(*where)], order_by="path")

    @classmethod
    @typecheck
    async def get_by_reference(cls, *, session: AsyncSession, reference: str) -> Collected:
        collected = await cls.find_by_reference(session=session, reference=reference)
        if collected is None:
            raise NotFoundError("문서", reference)
        return collected

    @classmethod
    @typecheck
    async def find_by_path(cls, *, session: AsyncSession, path: Path) -> Collected | None:
        return await cls._find_by(session=session, column="path", value=path.to_str())

    @classmethod
    @typecheck
    async def find_original_by_url(cls, *, session: AsyncSession, url: str) -> Collected | None:
        trimmed = url.rstrip("/")
        return await cls._find(
            session=session,
            where=[
                func.rtrim(CollectedModel.url, "/").in_([trimmed, trimmed + ".md"]),
                CollectedModel.editions[Language.eng().to_str()].as_integer().is_not(None),
            ],
            order_by="path",
        )

    @classmethod
    @typecheck
    async def list_by_path(cls, *, session: AsyncSession) -> list[Collected]:
        return await cls._filter(session=session, order_by="path")

    @classmethod
    @typecheck
    async def list_under(cls, *, session: AsyncSession, collected_id: UUID) -> list[Collected]:
        root = await cls.find_by_id(session=session, id=collected_id)
        if root is None:
            return []
        return await cls._filter(
            session=session,
            where=[
                or_(
                    CollectedModel.id == root.id,
                    CollectedModel.path.startswith(root.path.to_str() + "/", autoescape=True),
                ),
            ],
            order_by="path",
        )

    # #
    # update

    @classmethod
    @typecheck
    async def update(cls, *, session: AsyncSession, entity: Collected) -> Collected:
        collected = await cls._update(session=session, entity=entity)
        if collected is None:
            raise NotFoundError("문서", str(entity.id))
        return collected

    @classmethod
    @typecheck
    async def put_by_path(cls, *, session: AsyncSession, entity: Collected) -> Collected:
        found = await cls.find_by_path(session=session, path=entity.path)
        if found is None:
            return await cls.add_unique_by_path(session=session, entity=entity)
        return await cls.update(session=session, entity=found.with_source(url=entity.url, meta=entity.meta))

    # #
    # content

    @classmethod
    @typecheck
    async def put_original(cls, *, session: AsyncSession, collected: Collected, decoration: Decoration, body: Body) -> Collected:
        latest = await cls.find_content(session=session, collected_id=collected.id, language=Language.eng())
        if latest is not None and latest.same(decoration=decoration, body=body):
            return collected
        version = latest.version.next() if latest is not None else Version.from_int(1)
        await cls.put_content(
            session=session,
            entity=Content.new(
                collected_id=collected.id,
                language=Language.eng(),
                version=version,
                decoration=decoration,
                body=body,
            ),
        )
        return await cls.update(session=session, entity=collected.with_edition(language=Language.eng(), version=version))

    @classmethod
    @typecheck
    async def put_translation(cls, *, session: AsyncSession, collected: Collected, language: Language, body: Body) -> Collected:
        original = collected.editions.version(language=Language.eng())
        if not original:
            raise NotFoundError("원문", collected.path.to_str())
        version = Version.from_int(original)
        await cls.put_content(
            session=session,
            entity=Content.new(
                collected_id=collected.id,
                language=language,
                version=version,
                decoration=Decoration.from_str(""),
                body=body,
            ),
        )
        return await cls.update(session=session, entity=collected.with_edition(language=language, version=version))

    @classmethod
    @typecheck
    async def find_content(cls, *, session: AsyncSession, collected_id: UUID, language: Language) -> Content | None:
        rows = await cls._rows_select(
            session=session,
            model=ContentModel,
            where=[
                ContentModel.collected_id == collected_id,
                ContentModel.language == language.to_str(),
            ],
            order_by="version",
            descending=True,
            limit=1,
        )
        return _to_content(rows[0]) if rows else None

    @classmethod
    @typecheck
    async def put_content(cls, *, session: AsyncSession, entity: Content) -> Content:
        payload = entity.to_model()
        rows = await cls._rows_update(
            session=session,
            model=ContentModel,
            where=[
                ContentModel.collected_id == entity.collected_id,
                ContentModel.language == entity.language.to_str(),
                ContentModel.version == entity.version.to_int(),
                ContentModel.deleted_at.is_(None),
            ],
            values={
                "decoration": payload["decoration"],
                "body": payload["body"],
                "created_at": func.now(),
                "updated_at": func.now(),
            },
        )
        if not rows:
            rows = await cls._rows_insert(
                session=session,
                model=ContentModel,
                payloads=[payload],
            )
        return _to_content(rows[0])

    @classmethod
    @typecheck
    async def search_contents(cls, *, session: AsyncSession, terms: list[str]) -> list[Content]:
        if not terms:
            return []
        rows = await cls._rows_select(
            session=session,
            model=ContentModel,
            where=[
                _latest(),
                *[ContentModel.body.ilike(f"%{term}%") for term in terms],
            ],
        )
        return [
            _to_content(row) for row in rows
        ]

    @classmethod
    @typecheck
    async def find_latest_created_at(cls, *, session: AsyncSession) -> datetime | None:
        rows = await cls._rows_select(
            session=session,
            model=ContentModel,
            order_by="created_at",
            descending=True,
            limit=1,
        )
        return rows[0].created_at if rows else None

    @classmethod
    @typecheck
    async def count_contents(cls, *, session: AsyncSession) -> int:
        return await cls._rows_count(session=session, model=ContentModel)

    # #
    # image

    @classmethod
    @typecheck
    async def list_images(cls, *, session: AsyncSession, collected_id: UUID) -> list[Image]:
        rows = await cls._rows_select(
            session=session,
            model=ImageModel,
            where=[ImageModel.collected_id == collected_id],
            order_by="reference",
        )
        return [
            _to_image(row) for row in rows
        ]

    @classmethod
    @typecheck
    async def put_images(cls, *, session: AsyncSession, collected_id: UUID, images: list[Image]) -> list[Image]:
        known = {
            image.reference.to_str(): image.id
            for image in await cls.list_images(session=session, collected_id=collected_id)
        }
        stored = []
        for image in images:
            payload = image.to_model()
            if payload["reference"] not in known:
                continue
            rows = await cls._rows_update(
                session=session,
                model=ImageModel,
                where=[ImageModel.id == known[payload["reference"]]],
                values={
                    "source": payload["source"],
                    "mime": payload["mime"],
                    "data": payload["data"],
                    "updated_at": func.now(),
                },
            )
            stored += [_to_image(row) for row in rows]
        rows = await cls._rows_insert(
            session=session,
            model=ImageModel,
            payloads=[image.to_model() for image in images if image.reference.to_str() not in known],
        )
        return stored + [_to_image(row) for row in rows]


# #
# internal

def _uuid(text: str) -> UUID | None:
    try:
        return UUID(text)
    except ValueError:
        return None


def _latest():
    newer = aliased(ContentModel)
    return ContentModel.version == (
        select(func.max(newer.version))
        .where(
            newer.collected_id == ContentModel.collected_id,
            newer.language == ContentModel.language,
            newer.deleted_at.is_(None),
        )
        .scalar_subquery()
    )

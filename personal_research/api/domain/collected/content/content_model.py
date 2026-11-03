from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, Integer, String, Text, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel

from personal_research.api.domain.collected.content.content import Content
from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.version import Version
from personal_research.api.domain.collected.content.decoration import Decoration
from personal_research.api.domain.collected.content.body import Body


# #
# model

class ContentModel(CoreModel):
    __tablename__ = "collected_contents"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    collected_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"ref": "collected"},
    )
    language: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    decoration: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    body: Mapped[str] = mapped_column(
        Text,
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
            "uq_collected_contents_edition_active",
            "collected_id",
            "language",
            "version",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        {"info": {"scope": "global"}},
    )


# #
# mapper

def _to_content(model: ContentModel) -> Content:
    content = Content(
        id=model.id,
        collected_id=model.collected_id,
        language=Language.from_str(model.language),
        version=Version.from_int(model.version),
        decoration=Decoration.from_str(model.decoration),
        body=Body.from_str(model.body),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return content

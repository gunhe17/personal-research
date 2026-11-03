from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel

from personal_research.api.domain.space.title import Title
from personal_research.api.domain.space.material.material import Material
from personal_research.api.domain.space.material.kind import Kind
from personal_research.api.domain.space.material.content import Content


# #
# model

class MaterialModel(CoreModel):
    __tablename__ = "materials"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    space_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        index=True,
    )
    account_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"scope": "account"},
    )
    kind: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    content: Mapped[str] = mapped_column(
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


# #
# mapper

def to_material(model: MaterialModel) -> Material:
    material = Material(
        id=model.id,
        space_id=model.space_id,
        account_id=model.account_id,
        kind=Kind.from_str(model.kind),
        title=Title.from_str(model.title),
        content=Content.from_str(model.content),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return material

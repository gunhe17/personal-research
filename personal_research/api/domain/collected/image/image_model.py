from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, String, Text, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column

from personal_research.api.core.model import Model as CoreModel

from personal_research.api.domain.collected.url import Url

from personal_research.api.domain.collected.image.image import Image
from personal_research.api.domain.collected.image.reference import Reference
from personal_research.api.domain.collected.image.mime import Mime
from personal_research.api.domain.collected.image.data import Data


# #
# model

class ImageModel(CoreModel):
    __tablename__ = "collected_images"

    id: Mapped[UUID] = mapped_column(
        Uuid,
        primary_key=True,
    )
    collected_id: Mapped[UUID] = mapped_column(
        Uuid,
        nullable=False,
        info={"ref": "collected"},
    )
    reference: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    source: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    mime: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )
    data: Mapped[str] = mapped_column(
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
            "uq_collected_images_reference_active",
            "collected_id",
            "reference",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
        ),
        {"info": {"scope": "global"}},
    )


# #
# mapper

def _to_image(model: ImageModel) -> Image:
    image = Image(
        id=model.id,
        collected_id=model.collected_id,
        reference=Reference.from_str(model.reference),
        source=Url.from_str(model.source),
        mime=Mime.from_str(model.mime),
        data=Data.from_str(model.data),
        created_at=model.created_at,
        updated_at=model.updated_at,
        deleted_at=model.deleted_at,
        by_factory=True,
    )
    return image

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.url import Url

from personal_research.api.domain.collected.image.reference import Reference
from personal_research.api.domain.collected.image.mime import Mime
from personal_research.api.domain.collected.image.data import Data


@dataclass(frozen=True, kw_only=True)
class Image(CoreEntity):
    collected_id: UUID
    reference: Reference
    source: Url
    mime: Mime
    data: Data

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        collected_id: UUID,
        reference: Reference,
        source: Url,
        mime: Mime,
        data: Data,
    ) -> "Image":
        image = cls(
            collected_id=collected_id,
            reference=reference,
            source=source,
            mime=mime,
            data=data,
            by_factory=True,
        )
        return image

    # #
    # query

    def to_uri(self) -> str:
        return f"data:{self.mime.to_str()};base64,{self.data.to_str()}"

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "collected_id": str(self.collected_id),
            "reference": self.reference.to_str(),
            "source": self.source.to_str(),
            "mime": self.mime.to_str(),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "collected_id": self.collected_id,
            "reference": self.reference.to_str(),
            "source": self.source.to_str(),
            "mime": self.mime.to_str(),
            "data": self.data.to_str(),
        }

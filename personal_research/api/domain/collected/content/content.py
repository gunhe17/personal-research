from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.version import Version
from personal_research.api.domain.collected.content.decoration import Decoration
from personal_research.api.domain.collected.content.body import Body


@dataclass(frozen=True, kw_only=True)
class Content(CoreEntity):
    collected_id: UUID
    language: Language
    version: Version
    decoration: Decoration
    body: Body

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        collected_id: UUID,
        language: Language,
        version: Version,
        decoration: Decoration,
        body: Body,
    ) -> "Content":
        content = cls(
            collected_id=collected_id,
            language=language,
            version=version,
            decoration=decoration,
            body=body,
            by_factory=True,
        )
        return content

    # #
    # query

    def same(self, *, decoration: Decoration, body: Body) -> bool:
        return self.decoration == decoration and self.body == body

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "collected_id": str(self.collected_id),
            "language": self.language.to_str(),
            "version": self.version.to_int(),
            "decoration": self.decoration.to_str(),
            "content": self.body.to_str(),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "collected_id": self.collected_id,
            "language": self.language.to_str(),
            "version": self.version.to_int(),
            "decoration": self.decoration.to_str(),
            "body": self.body.to_str(),
        }

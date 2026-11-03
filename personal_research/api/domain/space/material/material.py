from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.space.title import Title
from personal_research.api.domain.space.material.kind import Kind
from personal_research.api.domain.space.material.content import Content


@dataclass(frozen=True, kw_only=True)
class Material(CoreEntity):
    space_id: UUID
    account_id: UUID
    kind: Kind
    title: Title
    content: Content

    # #
    # factory

    @classmethod
    @typecheck
    def new(cls, *, space_id: UUID, account_id: UUID, kind: Kind, title: Title, content: Content) -> "Material":
        material = cls(
            space_id=space_id,
            account_id=account_id,
            kind=kind,
            title=title,
            content=content,
            by_factory=True,
        )
        return material

    # #
    # evolve

    def with_text(self, *, title: Title, content: Content) -> "Material":
        return replace(
            self,
            title=title,
            content=content,
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "space_id": str(self.space_id),
            "kind": self.kind.to_str(),
            "title": self.title.to_str(),
            "content": (
                self.content.to_dict() if self.kind.to_str() == "lesson" else self.content.to_str()
            ),
            "created_at": (
                self.created_at.isoformat() if self.created_at else ""
            ),
            "updated_at": (
                self.updated_at.isoformat() if self.updated_at else ""
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "space_id": self.space_id,
            "account_id": self.account_id,
            "kind": self.kind.to_str(),
            "title": self.title.to_str(),
            "content": self.content.to_str(),
        }

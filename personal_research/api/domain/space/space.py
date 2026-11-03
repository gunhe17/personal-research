from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.space.title import Title


@dataclass(frozen=True, kw_only=True)
class Space(CoreEntity):
    account_id: UUID
    title: Title

    # #
    # factory

    @classmethod
    @typecheck
    def new(cls, *, account_id: UUID, title: Title) -> "Space":
        space = cls(
            account_id=account_id,
            title=title,
            by_factory=True,
        )
        return space

    # #
    # evolve

    def with_title(self, title: Title) -> "Space":
        return replace(
            self,
            title=title,
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "title": self.title.to_str(),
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
            "account_id": self.account_id,
            "title": self.title.to_str(),
        }

from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.title import Title
from personal_research.api.domain.conversation.meta import Meta


@dataclass(frozen=True, kw_only=True)
class Conversation(CoreEntity):
    account_id: UUID
    domain: Domain
    space_id: UUID | None
    collected_id: UUID | None
    title: Title
    meta: Meta

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        account_id: UUID,
        domain: Domain,
        space_id: UUID | None,
        collected_id: UUID | None,
        title: Title,
        id: UUID | None = None,
    ) -> "Conversation":
        conversation = cls(
            **({"id": id} if id else {}),
            account_id=account_id,
            domain=domain,
            space_id=space_id,
            collected_id=collected_id,
            title=title,
            meta=Meta.from_dict({}),
            by_factory=True,
        )
        return conversation

    # #
    # evolve

    def with_title(self, title: Title) -> "Conversation":
        return replace(
            self,
            title=title,
            by_factory=True,
        )

    def with_collected_id(self, collected_id: UUID | None) -> "Conversation":
        return replace(
            self,
            collected_id=collected_id,
            by_factory=True,
        )

    def with_meta(self, meta: Meta) -> "Conversation":
        return replace(
            self,
            meta=meta,
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        found = {
            "id": str(self.id),
            "collected_id": (
                str(self.collected_id) if self.collected_id else ""
            ),
            "title": self.title.to_str(),
            "meta": self.meta.to_dict(),
            "created_at": (
                self.created_at.isoformat() if self.created_at else ""
            ),
            "updated_at": (
                self.updated_at.isoformat() if self.updated_at else ""
            ),
            "user_id": str(self.account_id),
        }
        if self.domain.is_space():
            found["space_id"] = str(self.space_id)
        return found

    def to_item(self, *, message_count: int) -> dict:
        return {
            "id": str(self.id),
            "title": self.title.to_str(),
            "collected_id": (
                str(self.collected_id) if self.collected_id else ""
            ),
            "created_at": (
                self.created_at.isoformat() if self.created_at else ""
            ),
            "updated_at": (
                self.updated_at.isoformat() if self.updated_at else ""
            ),
            "message_count": message_count,
        }

    def to_detail(self, *, messages: list[dict], documents: list[dict]) -> dict:
        return {
            **self.to_dict(),
            "deleted_at": (
                self.deleted_at.isoformat() if self.deleted_at else ""
            ),
            "domain": self.domain.to_str(),
            "messages": messages,
            "documents": documents,
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "domain": self.domain.to_str(),
            "space_id": self.space_id,
            "collected_id": self.collected_id,
            "title": self.title.to_str(),
            "meta": self.meta.to_dict(),
        }

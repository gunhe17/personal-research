from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck


@dataclass(frozen=True, kw_only=True)
class Opened(CoreEntity):
    account_id: UUID
    collected_id: UUID

    # #
    # factory

    @classmethod
    @typecheck
    def new(cls, *, account_id: UUID, collected_id: UUID) -> "Opened":
        opened = cls(
            account_id=account_id,
            collected_id=collected_id,
            by_factory=True,
        )
        return opened

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.collected_id),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "collected_id": self.collected_id,
        }

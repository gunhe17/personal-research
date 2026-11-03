from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.setting.kind import Kind
from personal_research.api.domain.setting.value import Value
from personal_research.api.domain.setting.ciphertext import Ciphertext


@dataclass(frozen=True, kw_only=True)
class Setting(CoreEntity):
    account_id: UUID
    kind: Kind
    value: Value
    secret: Ciphertext

    # #
    # factory

    @classmethod
    @typecheck
    def new(cls, *, account_id: UUID, kind: Kind, value: Value, secret: Ciphertext) -> "Setting":
        setting = cls(account_id=account_id, kind=kind, value=value, secret=secret, by_factory=True)
        return setting

    # #
    # evolve

    def with_value(self, value: Value) -> "Setting":
        return replace(self, value=value, by_factory=True)

    def with_secret(self, secret: Ciphertext) -> "Setting":
        return replace(self, secret=secret, by_factory=True)

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "kind": self.kind.to_str(),
            "value": self.value.to_dict(),
            "updated_at": (
                self.updated_at.isoformat() if self.updated_at else None
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "kind": self.kind.to_str(),
            "value": self.value.to_dict(),
            "secret": self.secret.to_str(),
        }

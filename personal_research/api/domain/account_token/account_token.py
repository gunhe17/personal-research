from __future__ import annotations

from uuid import UUID
from dataclasses import dataclass

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.account_token.fingerprint import Fingerprint
from personal_research.api.domain.account_token.expires_at import ExpiresAt


@dataclass(frozen=True, kw_only=True)
class AccountToken(CoreEntity):
    account_id: UUID
    fingerprint: Fingerprint
    expires_at: ExpiresAt

    # #
    # factory

    @classmethod
    @typecheck
    def new(cls, *, account_id: UUID, fingerprint: Fingerprint, expires_at: ExpiresAt) -> "AccountToken":
        account_token = cls(
            account_id=account_id,
            fingerprint=fingerprint,
            expires_at=expires_at,
            by_factory=True,
        )
        return account_token

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "account_id": str(self.account_id),
            "expires_at": self.expires_at.to_str(),
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "fingerprint": self.fingerprint.to_str(),
            "expires_at": self.expires_at.to_datetime(),
        }

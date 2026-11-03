from __future__ import annotations

from dataclasses import dataclass, replace

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.account.name import Name
from personal_research.api.domain.account.email import Email
from personal_research.api.domain.account.password_hash import PasswordHash
from personal_research.api.domain.account.role import Role


@dataclass(frozen=True, kw_only=True)
class Account(CoreEntity):
    name: Name
    email: Email
    password_hash: PasswordHash
    role: Role

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        name: Name,
        email: Email,
        password_hash: PasswordHash,
        role: Role,
    ) -> "Account":
        account = cls(
            name=name,
            email=email,
            password_hash=password_hash,
            role=role,
            by_factory=True,
        )
        return account

    # #
    # evolve

    def with_password_hash(self, password_hash: PasswordHash) -> "Account":
        return replace(
            self,
            password_hash=password_hash,
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "name": self.name.to_str(),
            "email": self.email.to_str(),
            "role": self.role.to_str(),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "name": self.name.to_str(),
            "email": self.email.to_str(),
            "password_hash": self.password_hash.to_str(),
            "role": self.role.to_str(),
        }

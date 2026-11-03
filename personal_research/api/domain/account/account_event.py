from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.account.account import Account


@dataclass(frozen=True, kw_only=True)
class AccountEvent(CoreEvent[Account]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, account: Account) -> tuple["AccountEvent", Account]:
        return cls(act=CoreAct.created(), entity=account, payload=cls._payload(account), by_factory=True), account

    @classmethod
    @typecheck
    def read(cls, *, account: Account) -> tuple["AccountEvent", Account]:
        return cls(act=CoreAct.read(), entity=account, payload=cls._payload(account), by_factory=True), account

    @classmethod
    @typecheck
    def updated(cls, *, account: Account) -> tuple["AccountEvent", Account]:
        return cls(act=CoreAct.updated(), entity=account, payload=cls._payload(account), by_factory=True), account

    @classmethod
    @typecheck
    def deleted(cls, *, account: Account) -> tuple["AccountEvent", Account]:
        return cls(act=CoreAct.deleted(), entity=account, payload=cls._payload(account), by_factory=True), account

    # #
    # payload

    @staticmethod
    def _payload(account: Account) -> dict:
        return {"email": account.email.to_str(), "role": account.role.to_str()}

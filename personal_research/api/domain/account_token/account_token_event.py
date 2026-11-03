from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.account_token.account_token import AccountToken


@dataclass(frozen=True, kw_only=True)
class AccountTokenEvent(CoreEvent[AccountToken]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, account_token: AccountToken) -> tuple["AccountTokenEvent", AccountToken]:
        return cls(act=CoreAct.created(), entity=account_token, payload=cls._payload(account_token), by_factory=True), account_token

    @classmethod
    @typecheck
    def deleted(cls, *, account_token: AccountToken) -> tuple["AccountTokenEvent", AccountToken]:
        return cls(act=CoreAct.deleted(), entity=account_token, payload=cls._payload(account_token), by_factory=True), account_token

    # #
    # payload

    @staticmethod
    def _payload(account_token: AccountToken) -> dict:
        return {"account_id": str(account_token.account_id)}

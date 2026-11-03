from __future__ import annotations

from datetime import datetime, timedelta, timezone

from personal_research.api.domain.account.account import Account
from personal_research.api.domain.account.name import Name
from personal_research.api.domain.account.email import Email
from personal_research.api.domain.account.password_hash import PasswordHash
from personal_research.api.domain.account.role import Role

from personal_research.api.domain.account_token.account_token import AccountToken
from personal_research.api.domain.account_token.fingerprint import Fingerprint
from personal_research.api.domain.account_token.expires_at import ExpiresAt

from personal_research.api.infrastructure.hash.scrypt.client import scrypt
from personal_research.api.infrastructure.hash.sha256.client import sha256


def make_account(
    *,
    email: str = "me@example.com",
    name: str = "Me",
    password: str = "correct horse",
    role: str = "user",
) -> Account:
    return Account.new(
        name=Name.from_str(name),
        email=Email.from_str(email),
        password_hash=PasswordHash.from_str(scrypt.hash(value=password)),
        role=Role.from_str(role),
    )


def make_token(*, account_id, raw: str = "raw-token", expires_at: datetime | None = None) -> AccountToken:
    return AccountToken.new(
        account_id=account_id,
        fingerprint=Fingerprint.from_str(sha256.hash(value=raw)),
        expires_at=ExpiresAt.from_datetime(
            expires_at if expires_at is not None else datetime.now(timezone.utc) + timedelta(hours=1)
        ),
    )

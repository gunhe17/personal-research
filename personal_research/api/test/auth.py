from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from personal_research.api.config import get_agent_config

from personal_research.api.domain.common.exception import AlreadyExistsError
from personal_research.api.domain.common.exception import ForbiddenError
from personal_research.api.domain.common.exception import InvalidCredentialError
from personal_research.api.domain.common.exception import NotFoundError
from personal_research.api.domain.common.exception import PasswordTooShortError
from personal_research.api.domain.common.exception import UnauthorizedError

from personal_research.api.domain.account.email import Email
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.account_token.fingerprint import Fingerprint
from personal_research.api.domain.account_token.account_token_repository import AccountTokenRepository

from personal_research.api.usecase import account_token_verify
from personal_research.api.usecase import account_token_verify_shared
from personal_research.api.usecase import account_verify_admin
from personal_research.api.usecase import auth_get
from personal_research.api.usecase import auth_login
from personal_research.api.usecase import auth_logout
from personal_research.api.usecase import auth_update_password
from personal_research.api.usecase import origin_verify

from personal_research.api.infrastructure.hash.scrypt.client import scrypt
from personal_research.api.infrastructure.hash.sha256.client import sha256

from factories import make_account, make_token
from harness import client, committed, expect_raises


LEGACY_HASH = (
    "scrypt$000102030405060708090a0b0c0d0e0f$"
    "25b376840366f4d3b0e21e414476676e3cd0e89af4430356a234ce0b65a021b5"
    "6233e7b0b24f07bc9340195f19c90a1da7562514ed0762a6dae3c27ff5b07d62"
)


async def login(session, *, email="me@example.com", password="correct horse"):
    return await auth_login.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=auth_login.Input(email=email, password=password),
    )


# #
# hash

async def scrypt_verifies_legacy_hash(session):
    assert scrypt.verify(hash=LEGACY_HASH, value="correct horse") is True
    assert scrypt.verify(hash=LEGACY_HASH, value="wrong horse") is False
    assert scrypt.verify(hash="", value="correct horse") is False
    fresh = scrypt.hash(value="correct horse")
    assert fresh.startswith("scrypt$") and fresh != scrypt.hash(value="correct horse")
    assert scrypt.verify(hash=fresh, value="correct horse") is True


# #
# account repository

async def account_add_unique_by_email(session):
    await AccountRepository.add_unique_by_email(session=session, entity=make_account())
    await expect_raises(
        AlreadyExistsError,
        AccountRepository.add_unique_by_email(session=session, entity=make_account(email=" ME@example.com ")),
    )


async def account_soft_delete_list_and_restore(session):
    first = await AccountRepository.add(session=session, entity=make_account(email="a@example.com"))
    second = await AccountRepository.add(session=session, entity=make_account(email="b@example.com"))
    await AccountRepository.remove_by_id(session=session, id=first.id)
    assert [a.id for a in await AccountRepository.list_active(session=session)] == [second.id]
    assert [a.id for a in await AccountRepository.list_deleted(session=session)] == [first.id]
    assert await AccountRepository.find_by_email(session=session, email=Email.from_str("a@example.com")) is None

    again = await AccountRepository.add_unique_by_email(session=session, entity=make_account(email="a@example.com"))
    await expect_raises(AlreadyExistsError, AccountRepository.restore_unique_by_email(session=session, id=first.id))
    await AccountRepository.remove_by_id(session=session, id=again.id)
    restored = await AccountRepository.restore_unique_by_email(session=session, id=first.id)
    assert restored.id == first.id and restored.deleted_at is None
    await expect_raises(NotFoundError, AccountRepository.restore_unique_by_email(session=session, id=uuid.uuid4()))


async def account_get_by_id_and_admin(session):
    admin = await AccountRepository.add(session=session, entity=make_account(email="a@example.com", role="admin"))
    user = await AccountRepository.add(session=session, entity=make_account(email="u@example.com"))
    assert await AccountRepository.verify_admin_by_id(session=session, id=admin.id) is True
    assert await AccountRepository.verify_admin_by_id(session=session, id=user.id) is False
    await expect_raises(NotFoundError, AccountRepository.get_by_id(session=session, id=uuid.uuid4()))


# #
# auth usecases

async def auth_login_issues_token_bound_to_account(session):
    account = await AccountRepository.add(session=session, entity=make_account(role="admin"))
    logged_in = await login(session, email=" Me@Example.com")
    assert logged_in.data == {"id": str(account.id), "name": "Me", "email": "me@example.com", "role": "admin"}
    assert logged_in.to_dict().keys() == {"data", "event"}
    stored = await AccountTokenRepository.find_valid_by_fingerprint(
        session=session,
        fingerprint=Fingerprint.from_str(sha256.hash(value=logged_in.token)),
    )
    assert stored.account_id == account.id


async def auth_login_rejects_wrong_password_unknown_and_malformed(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    await expect_raises(InvalidCredentialError, login(session, password="wrong"))
    await expect_raises(InvalidCredentialError, login(session, email="nobody@example.com"))
    await expect_raises(InvalidCredentialError, login(session, email="not-an-email"))
    await AccountRepository.remove_by_id(session=session, id=account.id)
    await expect_raises(InvalidCredentialError, login(session))


async def auth_login_accepts_legacy_hash(session):
    account = make_account()
    await AccountRepository.add(
        session=session,
        entity=account.with_password_hash(type(account.password_hash).from_str(LEGACY_HASH)),
    )
    assert (await login(session)).data["email"] == "me@example.com"


async def account_token_verify_resolves_and_rejects(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    token = await AccountTokenRepository.add(session=session, entity=make_token(account_id=account.id, raw="abc"))
    await AccountTokenRepository.add(
        session=session,
        entity=make_token(account_id=account.id, raw="old", expires_at=datetime.now(timezone.utc) - timedelta(hours=1)),
    )
    assert await account_token_verify.run(session=session, token="abc") == (account.id, token.id)
    for value in [None, "", "nope", "old"]:
        await expect_raises(UnauthorizedError, account_token_verify.run(session=session, token=value))
    await AccountRepository.remove_by_id(session=session, id=account.id)
    await expect_raises(UnauthorizedError, account_token_verify.run(session=session, token="abc"))


async def account_token_verify_shared_accepts_agent_or_session(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    await AccountTokenRepository.add(session=session, entity=make_token(account_id=account.id, raw="abc"))
    agent = f"Bearer {get_agent_config().AGENT_TOKEN}"
    await account_token_verify_shared.run(session=session, token=None, authorization=agent)
    await account_token_verify_shared.run(session=session, token="abc", authorization=None)
    for token, authorization in [(None, None), (None, "Bearer wrong"), ("nope", "Bearer 토큰")]:
        await expect_raises(
            UnauthorizedError,
            account_token_verify_shared.run(session=session, token=token, authorization=authorization),
        )


async def account_verify_admin_forbids_user(session):
    admin = await AccountRepository.add(session=session, entity=make_account(email="a@example.com", role="admin"))
    user = await AccountRepository.add(session=session, entity=make_account(email="u@example.com"))
    await account_verify_admin.run(session=session, account_id=admin.id)
    await expect_raises(ForbiddenError, account_verify_admin.run(session=session, account_id=user.id))


async def origin_verify_matches_forwarded_host(session):
    await origin_verify.run(origin=None, host="api:8765", forwarded_host=None)
    await origin_verify.run(origin="http://localhost:3000", host="api:8765", forwarded_host="localhost:3000")
    await origin_verify.run(origin="http://api:8765", host="api:8765", forwarded_host=None)
    await expect_raises(ForbiddenError, origin_verify.run(origin="http://evil.test", host="api:8765", forwarded_host="localhost:3000"))


async def auth_update_password_and_logout(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    logged_in = await login(session)
    account_id, account_token_id = await account_token_verify.run(session=session, token=logged_in.token)
    await expect_raises(
        PasswordTooShortError,
        auth_update_password.run(
            session=session,
            event_group_id=uuid.uuid4(),
            input=auth_update_password.Input(password="short"),
            account_id=account.id,
        ),
    )
    updated = await auth_update_password.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=auth_update_password.Input(password="new password!"),
        account_id=account.id,
    )
    assert updated.data == {"ok": True}
    await expect_raises(InvalidCredentialError, login(session))
    await login(session, password="new password!")
    me = await auth_get.run(session=session, event_group_id=uuid.uuid4(), input=auth_get.Input(), account_id=account_id)
    assert me.data["id"] == str(account.id) and me.event[0]["act"] == "read"
    out = await auth_logout.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=auth_logout.Input(),
        account_id=account_id,
        account_token_id=account_token_id,
    )
    assert out.data == {"ok": True}
    await expect_raises(UnauthorizedError, account_token_verify.run(session=session, token=logged_in.token))


# #
# http

async def http_login_me_password_logout(session):
    async with client(session) as http:
        async with committed() as seed:
            await AccountRepository.add(session=seed, entity=make_account(role="admin"))

        health = await http.get("/api/health")
        assert health.status_code == 200 and health.json()["data"]["ok"] is True and health.json()["event"] == []

        anonymous = await http.get("/api/auth/me")
        assert anonymous.status_code == 401
        assert anonymous.json()["error"] == "UnauthorizedError" and anonymous.json()["message"] == "로그인이 필요합니다"

        wrong = await http.post("/api/auth/login", json={"email": "me@example.com", "password": "nope"})
        assert wrong.status_code == 401 and wrong.json()["message"] == "이메일이나 비밀번호가 맞지 않습니다"

        foreign = await http.post("/api/auth/login", json={"email": "me@example.com", "password": "correct horse"}, headers={"Origin": "http://evil.test"})
        assert foreign.status_code == 403 and foreign.json()["message"] == "권한이 없습니다"

        logged_in = await http.post("/api/auth/login", json={"email": "me@example.com", "password": "correct horse"}, headers={"Origin": "http://test"})
        assert logged_in.status_code == 200
        assert logged_in.json()["data"]["role"] == "admin" and "token" not in logged_in.json()["data"]
        cookie = logged_in.headers["set-cookie"]
        assert cookie.startswith("session=") and "HttpOnly" in cookie and "SameSite=lax" in cookie and "Path=/" in cookie and "Max-Age=" in cookie

        me = await http.get("/api/auth/me")
        assert me.status_code == 200 and me.json()["data"]["email"] == "me@example.com"

        short = await http.post("/api/auth/password", json={"password": "short"})
        assert short.status_code == 400 and short.json()["message"] == "새 비밀번호는 8자 이상이어야 합니다"
        changed = await http.post("/api/auth/password", json={"password": "new password!"})
        assert changed.status_code == 200 and changed.json()["data"] == {"ok": True}

        out = await http.post("/api/auth/logout")
        assert out.status_code == 200 and out.json()["data"] == {"ok": True}
        assert "session=" in out.headers["set-cookie"] and "Max-Age=0" in out.headers["set-cookie"]
        assert (await http.get("/api/auth/me")).status_code == 401


TESTS = [
    scrypt_verifies_legacy_hash,
    account_add_unique_by_email,
    account_soft_delete_list_and_restore,
    account_get_by_id_and_admin,
    auth_login_issues_token_bound_to_account,
    auth_login_rejects_wrong_password_unknown_and_malformed,
    auth_login_accepts_legacy_hash,
    account_token_verify_resolves_and_rejects,
    account_token_verify_shared_accepts_agent_or_session,
    account_verify_admin_forbids_user,
    origin_verify_matches_forwarded_host,
    auth_update_password_and_logout,
    http_login_me_password_logout,
]

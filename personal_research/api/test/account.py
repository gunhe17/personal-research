from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from personal_research.api.domain.common.exception import AlreadyExistsError
from personal_research.api.domain.common.exception import CredentialBrokenError
from personal_research.api.domain.common.exception import MethodAddDeniedError
from personal_research.api.domain.common.exception import MethodEnabledInvalidError
from personal_research.api.domain.common.exception import MethodKeyDeniedError
from personal_research.api.domain.common.exception import MethodLoginDeniedError
from personal_research.api.domain.common.exception import MethodNoneEnabledError
from personal_research.api.domain.common.exception import MethodOrderInvalidError
from personal_research.api.domain.common.exception import MethodRemoveDeniedError
from personal_research.api.domain.common.exception import NotFoundError
from personal_research.api.domain.common.exception import ProviderUnknownError
from personal_research.api.domain.common.exception import SelfDeleteError

from personal_research.api.domain.setting.methods import Methods
from personal_research.api.domain.setting.method import Method
from personal_research.api.domain.setting.kind import Kind
from personal_research.api.domain.setting.value import Value
from personal_research.api.domain.setting.ciphertext import Ciphertext
from personal_research.api.domain.setting.setting_repository import SettingRepository
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.account_token.account_token_repository import AccountTokenRepository

from personal_research.api.usecase import setting_get
from personal_research.api.usecase import setting_put
from personal_research.api.usecase import setting_get_only_methods
from personal_research.api.usecase import setting_get_only_environment
from personal_research.api.usecase import llm_call
from personal_research.api.usecase import log_create
from personal_research.api.usecase import log_search
from personal_research.api.usecase import login_get
from personal_research.api.usecase import user_create
from personal_research.api.usecase import user_create_admin
from personal_research.api.usecase import user_delete
from personal_research.api.usecase import user_reset
from personal_research.api.usecase import user_restore
from personal_research.api.usecase import user_search
from personal_research.api.usecase import user_search_deleted

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.login.pty.client import Pty

from factories import make_account, make_token
from harness import client, committed, expect_raises


async def put(session, account_id, providers):
    return await setting_put.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=setting_put.Input(providers=providers),
        account_id=account_id,
    )


def methods_of(found, provider):
    return {
        method["id"]: method
        for item in found.data["providers"] if item["id"] == provider
        for method in item["methods"]
    }


# #
# methods

async def methods_normalize_and_edit(session):
    assert Methods.from_dict({}).to_dict() == {"methods": [{"id": "plan_key", "enabled": True}, {"id": "api_key", "enabled": True}]}
    normalized = Methods.from_dict({"methods": [{"id": "api_key_2", "enabled": False}, {"id": "../x"}, {"id": "plan_key"}]})
    assert normalized.to_dict()["methods"] == [{"id": "plan_key", "enabled": True}, {"id": "api_key_2", "enabled": False}]
    added = Methods.from_dict({}).with_added("plan_key").with_added("api_key")
    assert added.ids() == ["plan_key", "api_key", "plan_key_2", "api_key_2"]
    reordered = added.with_order(["api_key_2", "plan_key", "api_key", "plan_key_2"]).with_enabled({"plan_key": False}).ranked()
    assert reordered.ids() == ["api_key_2", "api_key", "plan_key_2", "plan_key"]
    assert Method.from_str("plan_key_2").label() == "Plan login 2" and Method.from_str("api_key").label() == "API key"
    only = Methods.from_dict({"methods": [{"id": "plan_key"}]})
    for error, attempt in [
        (MethodAddDeniedError, lambda: only.with_added("token")),
        (MethodRemoveDeniedError, lambda: only.with_removed("plan_key")),
        (MethodRemoveDeniedError, lambda: added.with_removed("nope")),
        (MethodOrderInvalidError, lambda: added.with_order(["api_key"])),
        (MethodEnabledInvalidError, lambda: added.with_enabled({"plan_key": "yes"})),
        (MethodNoneEnabledError, lambda: only.with_enabled({"plan_key": False}).ranked()),
    ]:
        try:
            attempt()
        except error:
            continue
        raise AssertionError(error.__name__)


async def login_output_parsing(session):
    sample = "\x1b[1mOpen\x1b[0m https://accounts.x.ai/oauth2/device?user_code=NZDE-QF6K\n\x1b]0;t\x07Code NZDE-QF6K"
    cleaned = Pty._escape.sub("", sample)
    assert Pty._url.findall(cleaned)[0] == "https://accounts.x.ai/oauth2/device?user_code=NZDE-QF6K"
    assert Pty._code.search(cleaned).group(0) == "NZDE-QF6K"
    assert Pty._code.search("2. Enter this one-time code\n   IX1A-GXWGB").group(0) == "IX1A-GXWGB"
    assert Pty._token.search("Your token:\r\nsk-ant-oat01-Ab_c-9xyzAA\r\nStore this token securely").group(0) == "sk-ant-oat01-Ab_c-9xyzAA"


# #
# setting

async def setting_put_get_keys_and_remove(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    first = await setting_get.run(session=session, event_group_id=uuid.uuid4(), input=setting_get.Input(), account_id=account.id)
    assert [p["id"] for p in first.data["providers"]] == ["openai", "anthropic", "xai"]
    openai = first.data["providers"][0]
    assert openai["label"] == "OpenAI" and openai["cli"] == "Codex CLI" and openai["models"][0] == {"id": "gpt-5.6-terra", "label": "GPT-5.6-Terra"}
    assert openai["methods"][0] == {
        "id": "plan_key", "enabled": True, "type": "plan_key", "label": "Plan login",
        "secret": "", "saved": "", "usage": {"month": 0, "last": ""},
    }

    await put(session, account.id, {"openai": {"add": "api_key"}})
    edited = await put(session, account.id, {"openai": {"keys": {"api_key_2": " sk-two-2222 "}}})
    found = methods_of(edited, "openai")
    assert list(found) == ["plan_key", "api_key", "api_key_2"]
    assert found["api_key_2"]["secret"] == "…2222" and found["api_key_2"]["saved"]
    stored = await SettingRepository.find_by_account_id_and_kind(session=session, account_id=account.id, kind=Kind.from_str("openai_api_key_2"))
    assert stored.secret.to_str() and "sk-two" not in stored.secret.to_str()
    assert edited.event and {e["act"] for e in edited.event} == {"updated"}

    assert await setting_get_only_methods.run(session=session, account_id=account.id, provider="openai") == ["api_key_2"]
    environment = await setting_get_only_environment.run(session=session, account_id=account.id, provider="openai", method="api_key_2")
    assert environment == {"CODEX_API_KEY": "sk-two-2222"}

    disabled = await put(session, account.id, {"openai": {"order": ["api_key_2", "plan_key", "api_key"], "enabled": {"plan_key": False}}})
    assert list(methods_of(disabled, "openai")) == ["api_key_2", "api_key", "plan_key"]

    removed = await put(session, account.id, {"openai": {"remove": "api_key_2"}})
    assert "api_key_2" not in methods_of(removed, "openai")
    assert await SettingRepository.find_by_account_id_and_kind(session=session, account_id=account.id, kind=Kind.from_str("openai_api_key_2")) is None
    assert await setting_get_only_methods.run(session=session, account_id=account.id, provider="openai") == []

    for broken, error in [
        ({"x": {}}, ProviderUnknownError),
        ({"xai": "nope"}, ProviderUnknownError),
        ({"xai": {"order": ["api_key"]}}, MethodOrderInvalidError),
        ({"xai": {"enabled": {"plan_key": False, "api_key": False}}}, MethodNoneEnabledError),
        ({"xai": {"add": "token"}}, MethodAddDeniedError),
        ({"xai": {"keys": {"plan_key": "x"}}}, MethodKeyDeniedError),
        ({"xai": {"remove": "nope"}}, MethodRemoveDeniedError),
    ]:
        await expect_raises(error, put(session, account.id, broken))


async def setting_broken_credential_and_claude_token(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    await SettingRepository.set_by_account_id_and_kind(
        session=session,
        account_id=account.id,
        kind=Kind.from_str("anthropic_api_key"),
        value=Value.from_dict({}),
        secret=Ciphertext.from_str("not-a-fernet-token"),
    )
    await expect_raises(CredentialBrokenError, setting_get_only_methods.run(session=session, account_id=account.id, provider="anthropic"))
    found = await setting_get.run(session=session, event_group_id=uuid.uuid4(), input=setting_get.Input(), account_id=account.id)
    assert methods_of(found, "anthropic")["api_key"]["secret"] == ""

    await put(session, account.id, {"anthropic": {"keys": {"api_key": ""}}})
    await expect_raises(MethodLoginDeniedError, login_get.run(
        session=session, event_group_id=uuid.uuid4(), input=login_get.Input(provider="anthropic", method="api_key"), account_id=account.id,
    ))
    status = await login_get.run(
        session=session, event_group_id=uuid.uuid4(), input=login_get.Input(provider="anthropic", method="plan_key"), account_id=account.id,
    )
    assert status.data == {"logged_in": False, "detail": "", "pending": None}


async def setting_plan_home_syncs_both_ways(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    account_id = str(account.id)
    try:
        environment = await setting_get_only_environment.run(session=session, account_id=account.id, provider="openai", method="plan_key_2")
        assert environment["CODEX_HOME"].endswith(f"data/cli/codex/{account_id}/plan_key_2")

        agent.write_auth(runner="codex", account_id=account_id, method="plan_key_2", content='{"tokens": "login-2"}')
        await setting_get_only_environment.run(session=session, account_id=account.id, provider="openai", method="plan_key_2")
        await put(session, account.id, {"openai": {"add": "plan_key"}})
        found = await setting_get.run(session=session, event_group_id=uuid.uuid4(), input=setting_get.Input(), account_id=account.id)
        assert methods_of(found, "openai")["plan_key_2"]["secret"] == '…-2"}'

        agent.write_auth(runner="codex", account_id=account_id, method="plan_key_2", content="")
        await setting_get_only_environment.run(session=session, account_id=account.id, provider="openai", method="plan_key_2")
        assert agent.read_auth(runner="codex", account_id=account_id, method="plan_key_2")[0] == '{"tokens": "login-2"}'

        await put(session, account.id, {"openai": {"remove": "plan_key_2"}})
        assert agent.read_auth(runner="codex", account_id=account_id, method="plan_key_2") == ("", None)
    finally:
        shutil.rmtree(Path(agent.home(runner="codex", account_id=account_id, method="plan_key")["CODEX_HOME"]).parent)


# #
# llm

async def llm_call_records_and_counts_usage(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    await put(session, account.id, {"xai": {"keys": {"api_key": "xai-key-9999"}}})
    seen = {}

    async def run(**kwargs):
        seen.update(kwargs)
        return 0, "answer", ""

    original = agent.run
    agent.run = run
    try:
        result = await llm_call.run(
            session=session,
            account_id=account.id,
            provider="xai",
            model="grok-4.7",
            purpose="agent_answer",
            owner_id="message-1",
            method="api_key",
            command=["grok", "--prompt-file", "x"],
            request="question",
            cwd="/tmp",
            stdin="question",
            timeout=10,
        )
    finally:
        agent.run = original
    assert result == (0, "answer", "")
    assert seen["env"] == {"XAI_API_KEY": "xai-key-9999"} and seen["id"] == "message-1"
    found = await setting_get.run(session=session, event_group_id=uuid.uuid4(), input=setting_get.Input(), account_id=account.id)
    usage = methods_of(found, "xai")["api_key"]["usage"]
    assert usage["month"] == 1 and usage["last"].startswith(str(datetime.now(timezone.utc).year))


# #
# log

async def log_create_and_search(session):
    await log_create.run(session=session, level="info", message="first")
    await log_create.run(session=session, level="error", message="second")
    lines = await log_search.run(session=session, limit=10)
    assert [line.split()[-1] for line in lines] == ["first", "second"]
    assert lines[1].split()[1] == "error" and "  info   first" in lines[0]
    assert [line.split()[-1] for line in await log_search.run(session=session, level="error")] == ["second"]


# #
# user

async def user_admin_flow(session):
    admin = await AccountRepository.add(session=session, entity=make_account(email="admin@example.com", role="admin"))
    created = await user_create.run(
        session=session, event_group_id=uuid.uuid4(), input=user_create.Input(email=" New@Example.com", name=""), account_id=admin.id,
    )
    assert created.data["email"] == "new@example.com" and created.data["name"] == "new" and created.data["role"] == "user"
    assert len(created.data["password"]) >= 16
    await expect_raises(AlreadyExistsError, user_create.run(
        session=session, event_group_id=uuid.uuid4(), input=user_create.Input(email="new@example.com"), account_id=admin.id,
    ))
    listed = await user_search.run(session=session, event_group_id=uuid.uuid4(), input=user_search.Input(), account_id=admin.id)
    assert [u["email"] for u in listed.data["items"]] == ["admin@example.com", "new@example.com"]
    assert set(listed.data["items"][0]) == {"id", "name", "email", "role", "created_at"}

    new_id = uuid.UUID(created.data["id"])
    await AccountTokenRepository.add(session=session, entity=make_token(account_id=new_id, raw="t"))
    await expect_raises(SelfDeleteError, user_delete.run(
        session=session, event_group_id=uuid.uuid4(), input=user_delete.Input(id=admin.id), account_id=admin.id,
    ))
    deleted = await user_delete.run(session=session, event_group_id=uuid.uuid4(), input=user_delete.Input(id=new_id), account_id=admin.id)
    assert deleted.data == {"ok": True}
    assert await AccountTokenRepository.remove_many_by_account_id(session=session, account_id=new_id) == []
    await expect_raises(NotFoundError, user_delete.run(
        session=session, event_group_id=uuid.uuid4(), input=user_delete.Input(id=new_id), account_id=admin.id,
    ))
    gone = await user_search_deleted.run(session=session, event_group_id=uuid.uuid4(), input=user_search_deleted.Input(), account_id=admin.id)
    assert [u["id"] for u in gone.data["items"]] == [str(new_id)] and gone.data["items"][0]["deleted_at"]

    again = await user_create.run(
        session=session, event_group_id=uuid.uuid4(), input=user_create.Input(email="new@example.com"), account_id=admin.id,
    )
    await expect_raises(AlreadyExistsError, user_restore.run(
        session=session, event_group_id=uuid.uuid4(), input=user_restore.Input(id=new_id), account_id=admin.id,
    ))
    await user_delete.run(session=session, event_group_id=uuid.uuid4(), input=user_delete.Input(id=uuid.UUID(again.data["id"])), account_id=admin.id)
    restored = await user_restore.run(session=session, event_group_id=uuid.uuid4(), input=user_restore.Input(id=new_id), account_id=admin.id)
    assert restored.data == {"ok": True}
    await expect_raises(NotFoundError, user_restore.run(
        session=session, event_group_id=uuid.uuid4(), input=user_restore.Input(id=new_id), account_id=admin.id,
    ))


async def user_cli_admin_and_reset(session):
    created = await user_create_admin.run(
        session=session, event_group_id=uuid.uuid4(), input=user_create_admin.Input(email="Boss@Example.com", password="correct horse"),
    )
    assert created.data["role"] == "admin" and created.data["password"] == ""
    account_id = uuid.UUID(created.data["id"])
    await AccountTokenRepository.add(session=session, entity=make_token(account_id=account_id, raw="t"))
    reset = await user_reset.run(session=session, event_group_id=uuid.uuid4(), input=user_reset.Input(email="boss@example.com", password="another pass"))
    assert reset.data == {"ok": True}
    assert await AccountTokenRepository.remove_many_by_account_id(session=session, account_id=account_id) == []
    await expect_raises(NotFoundError, user_reset.run(
        session=session, event_group_id=uuid.uuid4(), input=user_reset.Input(email="nobody@example.com", password="another pass"),
    ))


# #
# http

def _routes(app) -> None:
    from personal_research.api.endpoint import login
    from personal_research.api.endpoint import setting
    from personal_research.api.endpoint import user

    known = {(route.path, method) for route in app.routes for method in getattr(route, "methods", ())}
    for path, method, endpoint in [
        ("/api/users", "GET", user.get_users),
        ("/api/users/deleted", "GET", user.get_deleted),
        ("/api/users", "POST", user.post_create),
        ("/api/users/{id}/restore", "POST", user.post_restore),
        ("/api/users/{id}", "DELETE", user.delete_user),
        ("/api/settings", "GET", setting.get_settings),
        ("/api/settings", "PUT", setting.put_settings),
        ("/api/login", "GET", login.get_login),
        ("/api/login", "POST", login.post_login),
        ("/api/login", "DELETE", login.delete_login),
    ]:
        if (path, method) not in known:
            app.add_api_route(path, endpoint, methods=[method])


async def http_admin_settings_and_login(session):
    from personal_research.api.bin.server import app

    _routes(app)
    async with client(session) as http:
        async with committed() as seed:
            await AccountRepository.add(session=seed, entity=make_account(role="admin"))
            await AccountRepository.add(session=seed, entity=make_account(email="user@example.com"))

        assert (await http.get("/api/users")).status_code == 401
        await http.post("/api/auth/login", json={"email": "me@example.com", "password": "correct horse"})

        users = await http.get("/api/users")
        assert users.status_code == 200 and [u["email"] for u in users.json()["data"]["items"]] == ["me@example.com", "user@example.com"]
        created = await http.post("/api/users", json={"name": "Friend", "email": "friend@example.com"})
        assert created.status_code == 200 and created.json()["data"]["password"]
        friend = created.json()["data"]["id"]
        assert (await http.delete(f"/api/users/{friend}")).json()["data"] == {"ok": True}
        assert [u["id"] for u in (await http.get("/api/users/deleted")).json()["data"]["items"]] == [friend]
        assert (await http.post(f"/api/users/{friend}/restore")).json()["data"] == {"ok": True}

        settings = await http.get("/api/settings")
        assert settings.status_code == 200 and len(settings.json()["data"]["providers"]) == 3
        edited = await http.put("/api/settings", json={"providers": {"xai": {"keys": {"api_key": "xai-1234"}}}})
        assert edited.status_code == 200
        assert [m["secret"] for p in edited.json()["data"]["providers"] if p["id"] == "xai" for m in p["methods"] if m["id"] == "api_key"] == ["…1234"]
        unknown = await http.put("/api/settings", json={"providers": {"x": {}}})
        assert unknown.status_code == 400 and unknown.json()["message"] == "알 수 없는 제공사입니다"

        status = await http.get("/api/login", params={"provider": "anthropic", "method": "plan_key"})
        assert status.status_code == 200 and status.json()["data"] == {"logged_in": False, "detail": "", "pending": None}
        cancelled = await http.delete("/api/login", params={"provider": "anthropic", "method": "plan_key"})
        assert cancelled.json()["data"] == {"ok": True}
        missing = await http.post("/api/login", json={"provider": "anthropic", "method": "plan_key", "code": "abc"})
        assert missing.status_code == 400 and missing.json()["message"] == "진행 중인 로그인이 없습니다"
        denied = await http.get("/api/login", params={"provider": "anthropic", "method": "api_key"})
        assert denied.status_code == 400 and denied.json()["message"] == "로그인할 수 없는 인증 수단입니다"

        await http.post("/api/auth/logout")
        await http.post("/api/auth/login", json={"email": "user@example.com", "password": "correct horse"})
        assert (await http.get("/api/users")).status_code == 403
        assert (await http.get("/api/settings")).status_code == 200


TESTS = [
    methods_normalize_and_edit,
    login_output_parsing,
    setting_put_get_keys_and_remove,
    setting_broken_credential_and_claude_token,
    setting_plan_home_syncs_both_ways,
    llm_call_records_and_counts_usage,
    log_create_and_search,
    user_admin_flow,
    user_cli_admin_and_reset,
    http_admin_settings_and_login,
]

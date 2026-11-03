from __future__ import annotations

import contextlib
import json
import uuid

from sqlalchemy import text

from personal_research.api.domain.common.exception import ContextInvalidError
from personal_research.api.domain.common.exception import MaterialKindDeniedError
from personal_research.api.domain.common.exception import MaterialTextMissingError
from personal_research.api.domain.common.exception import NotFoundError
from personal_research.api.domain.common.exception import QuestionInvalidError
from personal_research.api.domain.common.exception import SpaceDeletedError
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.account_token.account_token_repository import AccountTokenRepository
from personal_research.api.domain.collected.collected import Collected
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.url import Url
from personal_research.api.domain.collected.path import Path
from personal_research.api.domain.collected.meta import Meta
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository

from personal_research.api.usecase import conversation_answer_recover
from personal_research.api.usecase import conversation_answer_run
from personal_research.api.usecase import conversation_answer_start
from personal_research.api.usecase import conversation_ask
from personal_research.api.usecase import conversation_cancel
from personal_research.api.usecase import conversation_collect
from personal_research.api.usecase import conversation_create
from personal_research.api.usecase import conversation_delete
from personal_research.api.usecase import conversation_get
from personal_research.api.usecase import conversation_retry
from personal_research.api.usecase import conversation_search_by_collected
from personal_research.api.usecase import conversation_update
from personal_research.api.usecase import event_dispatch
from personal_research.api.usecase import material_create
from personal_research.api.usecase import material_delete
from personal_research.api.usecase import material_get
from personal_research.api.usecase import material_update
from personal_research.api.usecase import space_create
from personal_research.api.usecase import space_delete
from personal_research.api.usecase import space_get
from personal_research.api.usecase import space_search
from personal_research.api.usecase import trash_restore
from personal_research.api.usecase import trash_search

from personal_research.api.endpoint import conversation
from personal_research.api.endpoint import material
from personal_research.api.endpoint import model
from personal_research.api.endpoint import skill
from personal_research.api.endpoint import space
from personal_research.api.endpoint import trash

from personal_research.api.infrastructure.agent.cli.client import agent

from factories import make_account, make_token
from harness import app_db, committed, expect_raises


ANSWER = {
    "title": "제목",
    "blocks": [{"kind": "paragraph", "text": "본문", "playground": None, "visual": None}],
    "follow_up": "다음",
    "learning_note": "기록",
    "sources": ["document/t/a.md", "missing.md"],
}
ROUTES = [
    ("GET", "/api/spaces", space.get_search),
    ("GET", "/api/spaces/{space_id}", space.get_detail),
    ("POST", "/api/spaces", space.post_create),
    ("PUT", "/api/spaces/{space_id}", space.put_update),
    ("DELETE", "/api/spaces/{space_id}", space.delete_space),
    ("POST", "/api/spaces/{space_id}/materials", space.post_material),
    ("GET", "/api/materials/{material_id}", material.get_detail),
    ("PUT", "/api/materials/{material_id}", material.put_update),
    ("DELETE", "/api/materials/{material_id}", material.delete_material),
    ("GET", "/api/conversations", conversation.get_search_by_collected),
    ("GET", "/api/{domain}/conversations", conversation.get_search),
    ("GET", "/api/{domain}/conversations/{conversation_id}", conversation.get_detail),
    ("POST", "/api/{domain}/conversations", conversation.post_create),
    ("PUT", "/api/{domain}/conversations/{conversation_id}", conversation.put_update),
    ("DELETE", "/api/{domain}/conversations/{conversation_id}", conversation.delete_conversation),
    ("POST", "/api/{domain}/conversations/{conversation_id}/messages", conversation.post_message),
    ("POST", "/api/{domain}/conversations/{conversation_id}/retry", conversation.post_retry),
    ("POST", "/api/{domain}/conversations/{conversation_id}/cancel", conversation.post_cancel),
    ("GET", "/api/models", model.get_search),
    ("GET", "/api/skills", skill.get_search),
    ("GET", "/api/trash", trash.get_search),
    ("POST", "/api/trash/restore", trash.post_restore),
]


# #
# helper

async def account(session, *, email="me@example.com"):
    return await AccountRepository.add(session=session, entity=make_account(email=email))


async def call(usecase, session, account_id, **fields):
    return await usecase.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=usecase.Input(**fields),
        account_id=account_id,
    )


async def collected(session, *, path="document/t/a.md"):
    return await CollectedRepository.add(
        session=session,
        entity=Collected.new(url=Url.from_str(f"https://t/{path}"), path=Path.from_str(path), meta=Meta.from_dict({})),
    )


async def reactions(session, name: str) -> int:
    return (await session.execute(text("SELECT count(*) FROM reactions WHERE name = :name"), {"name": name})).scalar()


@contextlib.contextmanager
def patched(target, **attributes):
    original = {name: getattr(target, name) for name in attributes}
    for name, value in attributes.items():
        setattr(target, name, value)
    try:
        yield
    finally:
        for name, value in original.items():
            setattr(target, name, value)


async def stopped(*, id: str) -> None:
    return None


def available(*, runner: str) -> bool:
    return True


# #
# space

async def space_material_trash_flow(session):
    me = await account(session)
    other = await account(session, email="other@example.com")
    created = (await call(space_create, session, me.id, title=" S ", purpose="goal")).data
    assert set(created) == {"id", "title", "created_at"} and created["title"] == "S"
    space_id = uuid.UUID(created["id"])

    note = (await call(material_create, session, me.id, space_id=space_id, title="n", content="body")).data
    lesson = (await call(material_create, session, me.id, space_id=space_id, kind="lesson", title="l", content={"title": "t", "blocks": []})).data
    assert note["kind"] == "note" and lesson["content"] == {"title": "t", "blocks": []}
    await expect_raises(MaterialKindDeniedError, call(material_create, session, me.id, space_id=space_id, kind="plan", title="p", content="x"))
    await expect_raises(MaterialTextMissingError, call(material_create, session, me.id, space_id=space_id, title=" ", content="x"))

    found = (await call(space_get, session, me.id, id=space_id)).data
    assert found["purpose"] == "goal" and [m["id"] for m in found["materials"]] == [lesson["id"], note["id"]]
    assert set(found["materials"][0]) == {"id", "kind", "title", "created_at", "updated_at"}
    updated = (await call(material_update, session, me.id, id=uuid.UUID(lesson["id"]), title="l2")).data
    assert updated["title"] == "l2" and updated["content"] == {"title": "t", "blocks": []}
    assert (await call(material_get, session, me.id, id=uuid.UUID(lesson["id"]))).data["title"] == "l2"

    talk = (await call(conversation_create, session, me.id, domain="space", space_id=space_id)).data
    listed = (await call(space_search, session, me.id)).data["items"]
    assert [(s["id"], s["purpose"], s["conversation_count"], s["collected_count"]) for s in listed] == [(created["id"], "goal", 1, 0)]
    await expect_raises(NotFoundError, call(space_get, session, other.id, id=space_id))
    await expect_raises(NotFoundError, call(material_get, session, other.id, id=uuid.UUID(note["id"])))
    await expect_raises(NotFoundError, call(conversation_create, session, me.id, domain="space", space_id=uuid.uuid4()))

    await call(space_delete, session, me.id, id=space_id)
    assert (await call(space_search, session, me.id)).data["items"] == []
    trashed = (await call(trash_search, session, me.id)).data
    assert [(s["id"], s["conversation_count"], s["material_count"]) for s in trashed["spaces"]] == [(created["id"], 1, 2)]
    assert trashed["conversations"] == []
    await expect_raises(SpaceDeletedError, call(trash_restore, session, me.id, kind="conversation", domain="space", id=uuid.UUID(talk["id"])))

    back = (await call(trash_restore, session, me.id, kind="space", id=space_id)).data
    assert back["purpose"] == "goal" and [c["id"] for c in back["conversations"]] == [talk["id"]] and len(back["materials"]) == 2
    await call(material_delete, session, me.id, id=uuid.UUID(note["id"]))
    await expect_raises(NotFoundError, call(material_delete, session, me.id, id=uuid.UUID(note["id"])))


# #
# conversation

async def conversation_ask_retry_cancel_trash(session):
    me = await account(session)
    with patched(agent, available=available, stop=stopped):
        opened = (await call(conversation_create, session, me.id, domain="agent", question=" first question ", client_id="c1")).data
        conversation_id = uuid.UUID(opened["id"])
        assert opened["question"]["status"] == "queued" and opened["question"]["content"] == "first question"
        assert "space_id" not in opened and await reactions(session, "conversation_answer") == 1

        again = (await call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content="again", client_id="c1")).data
        assert again["id"] == opened["question"]["id"] and await reactions(session, "conversation_answer") == 1
        second = (await call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content="second", context={"annotations": []})).data
        await expect_raises(QuestionInvalidError, call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content=" "))
        await expect_raises(ContextInvalidError, call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content="q", context=[]))
        await expect_raises(ContextInvalidError, call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content="q", context={"annotations": [{}] * 11}))
        await expect_raises(NotFoundError, call(conversation_get, session, me.id, domain="space", id=conversation_id))

        found = (await call(conversation_get, session, me.id, domain="agent", id=conversation_id)).data
        assert found["title"] == "first question" and found["domain"] == "agent" and found["deleted_at"] == "" and found["documents"] == []
        assert [m["content"] for m in found["messages"]] == ["first question", "second"] and found["codex_available"] is True

        await call(conversation_cancel, session, me.id, domain="agent", id=conversation_id, message_id=uuid.UUID(second["id"]))
        await call(conversation_retry, session, me.id, domain="agent", id=conversation_id, message_id=uuid.UUID(opened["question"]["id"]))
        statuses = {m["id"]: m["status"] for m in (await call(conversation_get, session, me.id, domain="agent", id=conversation_id)).data["messages"]}
        assert statuses == {opened["question"]["id"]: "queued", second["id"]: "cancelled"}
        await call(conversation_retry, session, me.id, domain="agent", id=conversation_id, message_id=uuid.UUID(second["id"]))
        assert await reactions(session, "conversation_answer") == 3

    renamed = (await call(conversation_update, session, me.id, domain="agent", id=conversation_id, title="renamed")).data
    assert renamed["title"] == "renamed" and "codex_available" not in renamed
    await call(conversation_delete, session, me.id, domain="agent", id=conversation_id)
    await expect_raises(NotFoundError, call(conversation_get, session, me.id, domain="agent", id=conversation_id))
    trashed = (await call(trash_search, session, me.id)).data["conversations"]
    assert [(c["id"], c["domain"], c["space_id"], c["space_title"]) for c in trashed] == [(opened["id"], "agent", "", "")]
    assert (await call(trash_restore, session, me.id, kind="conversation", domain="agent", id=conversation_id)).data["id"] == opened["id"]


async def conversation_collected_root_and_search(session):
    me = await account(session)
    card = await collected(session, path="repository/github/o/r")
    readme = await collected(session, path="repository/github/o/r/README.md")
    created = (await call(space_create, session, me.id, title="S")).data
    talk = (await call(conversation_create, session, me.id, domain="space", space_id=uuid.UUID(created["id"]), collected_id=str(readme.id))).data
    assert talk["collected_id"] == str(card.id)
    found = (await call(space_get, session, me.id, id=uuid.UUID(created["id"]))).data["collected"]
    assert [(c["id"], c["document_count"], c["conversation_count"]) for c in found] == [(str(card.id), 2, 1)]
    linked = (await call(conversation_search_by_collected, session, me.id, collected_id=str(readme.id))).data["items"]
    assert linked == [{"id": talk["id"], "space_id": created["id"], "title": "새 대화"}]


# #
# answer

async def answer_pipeline_with_stubbed_cli(session):
    me = await account(session)
    await collected(session)
    calls = []

    async def methods(*, session, account_id, provider):
        return ["plan_key"]

    async def answered(**kwargs):
        calls.append(kwargs)
        return 0, json.dumps({"session_id": "s1", "structured_output": ANSWER}), ""

    async def rejected(**kwargs):
        return 1, "", "Invalid API key"

    with patched(agent, available=available, stop=stopped):
        opened = (await call(conversation_create, session, me.id, domain="agent", question="q", client_id="c1")).data
        conversation_id = uuid.UUID(opened["id"])
        question_id = uuid.UUID(opened["question"]["id"])
        await session.execute(
            text("UPDATE messages SET context = CAST(:context AS json) WHERE id = :id"),
            {"context": json.dumps({"model": {"provider": "anthropic", "model": "claude-opus-5-5"}}), "id": question_id},
        )

        assert await conversation_answer_start.run(session=session, message_id=question_id) is True
        assert await conversation_answer_start.run(session=session, message_id=question_id) is False
        with patched(conversation_answer_run.setting_get_only_methods, run=methods), patched(conversation_answer_run.llm_call, run=answered):
            await conversation_answer_run.run(session=session, message_id=question_id)
        assert calls[0]["provider"] == "anthropic" and calls[0]["purpose"] == "agent_answer" and calls[0]["owner_id"] == str(question_id)
        assert "--mcp-config" in calls[0]["command"] and "claude-opus-5-5" in calls[0]["command"]

        found = (await call(conversation_get, session, me.id, domain="agent", id=conversation_id)).data
        question, answer = found["messages"]
        assert question["status"] == "completed" and answer["question_id"] == str(question_id) and answer["role"] == "assistant"
        assert answer["rich"]["via"] == "plan_key" and "sources" not in answer["rich"] and answer["content"] == "제목\n\n본문\n\n다음"
        assert [s["path"] for s in answer["sources"]] == ["document/t/a.md"]
        assert found["meta"] == {"claude": {"session_id": "s1", "model": "claude-opus-5-5"}}

        failing = (await call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content="again")).data
        await conversation_answer_start.run(session=session, message_id=uuid.UUID(failing["id"]))
        with patched(conversation_answer_run.setting_get_only_methods, run=methods), patched(conversation_answer_run.llm_call, run=rejected):
            await conversation_answer_run.run(session=session, message_id=uuid.UUID(failing["id"]))
        failed = (await call(conversation_get, session, me.id, domain="agent", id=conversation_id)).data["messages"][-1]
        assert failed["status"] == "failed" and failed["error"].startswith("Plan login: Codex 답변 실패")

        cancelled = (await call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content="third")).data
        cancelled_id = uuid.UUID(cancelled["id"])
        await conversation_answer_start.run(session=session, message_id=cancelled_id)

        async def interrupted(**kwargs):
            await call(conversation_cancel, session, me.id, domain="agent", id=conversation_id, message_id=cancelled_id)
            return -15, "", ""

        with patched(conversation_answer_run.setting_get_only_methods, run=methods), patched(conversation_answer_run.llm_call, run=interrupted):
            await conversation_answer_run.run(session=session, message_id=cancelled_id)
        messages = (await call(conversation_get, session, me.id, domain="agent", id=conversation_id)).data["messages"]
        assert messages[-1]["id"] == cancelled["id"] and messages[-1]["status"] == "cancelled" and len(messages) == 4


async def answer_recover_marks_stale(session):
    me = await account(session)
    with patched(agent, available=available, stop=stopped):
        opened = (await call(conversation_create, session, me.id, domain="agent", question="q")).data
        conversation_id = uuid.UUID(opened["id"])
        waiting = (await call(conversation_ask, session, me.id, domain="agent", id=conversation_id, content="w")).data
    await conversation_answer_start.run(session=session, message_id=uuid.UUID(opened["question"]["id"]))
    assert await conversation_answer_recover.run(session=session) == []
    await session.execute(text("UPDATE messages SET updated_at = now() - interval '1 hour'"))
    assert await conversation_answer_recover.run(session=session) == [uuid.UUID(waiting["id"])]
    stale = await ConversationRepository.find_message_by_id(session=session, id=uuid.UUID(opened["question"]["id"]))
    assert stale.status.to_str() == "interrupted" and stale.error.to_str() == "서버가 다시 시작되었습니다. 다시 시도할 수 있습니다."


# #
# collect

async def collect_reaction_writes_card_once(session):
    me = await account(session)
    document = await collected(session)
    conversation_id = str(uuid.uuid4())
    payload = {
        "id": str(uuid.uuid4()),
        "account_id": str(me.id),
        "conversation_id": conversation_id,
        "input": "https://t/document/t/a.md",
        "kind": "web",
        "state": "running",
        "steps": [{"type": "step", "key": "detect", "text": "web", "state": "done", "at": 1}],
        "path": "",
        "collected_id": "",
        "content": "",
        "sources": None,
    }
    await conversation_collect.run(session=session, input=conversation_collect.Input.from_event(payload))
    done = {**payload, "state": "done", "collected_id": str(document.id), "path": "document/t/a.md", "content": "`document/t/a.md`", "sources": [{"id": str(document.id), "path": "document/t/a.md"}]}
    await conversation_collect.run(session=session, input=conversation_collect.Input.from_event(done))
    await conversation_collect.run(session=session, input=conversation_collect.Input.from_event(done))

    found = (await call(conversation_get, session, me.id, domain="agent", id=uuid.UUID(conversation_id))).data
    question, card = found["messages"]
    assert found["collected_id"] == str(document.id) and found["title"] == "https://t/document/t/a.md"
    assert (question["kind"], question["status"], question["role"]) == ("collect", "completed", "user")
    assert (card["kind"], card["role"], card["question_id"], card["content"]) == ("collect", "assistant", question["id"], "`document/t/a.md`")
    assert card["context"] == {"steps": payload["steps"]} and card["sources"] == done["sources"]
    assert ("collect_job.updated", "conversation_collect", conversation_collect) in event_dispatch.EVENT_REACTIONS["collect_translate"]


# #
# http

async def http_contract(session):
    from personal_research.api.server import exception
    from personal_research.api.server.router import Router
    from personal_research.api.server.server import personal_research_api

    import httpx

    server = personal_research_api()
    for method, path, endpoint in ROUTES:
        server.router(Router(path=path, methods=[method], endpoint=endpoint))
    server.exception_handler(exception.client())
    server.exception_handler(exception.internal())

    with app_db(session), patched(agent, available=available, stop=stopped):
        async with committed() as seed:
            me = await AccountRepository.add(session=seed, entity=make_account())
            await AccountTokenRepository.add(session=seed, entity=make_token(account_id=me.id))
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app()), base_url="http://test", cookies={"session": "raw-token"}) as http:
            created = await http.post("/api/spaces", json={"title": "S", "purpose": "goal"})
            assert created.status_code == 200 and set(created.json()) == {"data", "event"}
            space_id = created.json()["data"]["id"]
            assert set((await http.get("/api/spaces")).json()["data"]["items"][0]) == {"id", "title", "purpose", "created_at", "updated_at", "conversation_count", "collected_count"}
            assert set((await http.get(f"/api/spaces/{space_id}")).json()["data"]) == {"id", "title", "created_at", "updated_at", "purpose", "materials", "conversations", "collected"}
            made = await http.post(f"/api/spaces/{space_id}/materials", json={"title": "n", "content": "c"})
            assert set(made.json()["data"]) == {"id", "space_id", "kind", "title", "content", "created_at", "updated_at"}

            opened = await http.post("/api/agent/conversations", json={"question": "q", "client_id": "c"})
            conversation_id = opened.json()["data"]["id"]
            found = (await http.get(f"/api/agent/conversations/{conversation_id}")).json()["data"]
            assert set(found) == {"id", "collected_id", "title", "meta", "created_at", "updated_at", "user_id", "deleted_at", "domain", "messages", "documents", "codex_available"}
            assert set(found["messages"][0]) == {"id", "conversation_id", "role", "kind", "content", "context", "rich", "sources", "question_id", "client_id", "status", "error", "created_at"}
            assert set((await http.get("/api/agent/conversations")).json()["data"]["items"][0]) == {"id", "title", "collected_id", "created_at", "updated_at", "message_count"}
            cancel = await http.post(f"/api/agent/conversations/{conversation_id}/cancel", json={"message_id": found["messages"][0]["id"]})
            assert cancel.json()["data"] == {"ok": True}

            models = (await http.get("/api/models")).json()["data"]
            assert models["default"]["provider"] == "openai" and [p["id"] for p in models["providers"]] == ["openai", "anthropic", "xai"]
            assert (await http.get("/api/trash")).json()["data"] == {"spaces": [], "conversations": []}

            missing = await http.get(f"/api/agent/conversations/{uuid.uuid4()}")
            assert missing.status_code == 404 and missing.json()["error"] == "NotFoundError"
            foreign = await http.post("/api/spaces", json={}, headers={"Origin": "http://evil.test"})
            assert foreign.status_code == 403
            asked = await http.post(f"/api/agent/conversations/{conversation_id}/messages", json={"content": ""})
            assert asked.status_code == 400 and asked.json()["message"] == "질문을 1~10,000자로 입력해 주세요"


TESTS = [
    space_material_trash_flow,
    conversation_ask_retry_cancel_trash,
    conversation_collected_root_and_search,
    answer_pipeline_with_stubbed_cli,
    answer_recover_marks_stale,
    collect_reaction_writes_card_once,
    http_contract,
]

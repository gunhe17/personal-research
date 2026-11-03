from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import text

from personal_research.api.config import get_agent_config

from personal_research.api.domain.common.exception import NotFoundError
from personal_research.api.domain.collected.collected import Collected
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.url import Url
from personal_research.api.domain.collected.path import Path
from personal_research.api.domain.collected.meta import Meta
from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.decoration import Decoration
from personal_research.api.domain.collected.content.body import Body
from personal_research.api.domain.collected.image.image import Image
from personal_research.api.domain.collected.image.reference import Reference
from personal_research.api.domain.collected.image.mime import Mime
from personal_research.api.domain.collected.image.data import Data
from personal_research.api.domain.collect_job.collect_job_repository import CollectJobRepository
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.event.event_group_repository import EventGroupRepository

from personal_research.api.usecase import collect_create
from personal_research.api.usecase import collected_capture
from personal_research.api.usecase import collected_check
from personal_research.api.usecase import collected_get
from personal_research.api.usecase import collected_get_only_tree
from personal_research.api.usecase import collected_put_content
from personal_research.api.usecase import event_dispatch

from personal_research.api.endpoint import collect_job
from personal_research.api.endpoint import collected
from personal_research.api.endpoint import opened
from personal_research.api.server.router import Router

from personal_research.api.infrastructure.source.arxiv.client import arxiv
from personal_research.api.infrastructure.source.github.client import github
from personal_research.api.infrastructure.source.image.client import image
from personal_research.api.infrastructure.source.web.client import web
from personal_research.api.infrastructure.source.x.client import x
from personal_research.api.infrastructure.source.youtube.client import youtube
from personal_research.api.infrastructure.source.common.exception import TranslationMismatchError

from factories import make_account
from harness import client, committed, expect_raises


# #
# seed

async def seed_document(session, *, path: str, url: str, body: str, korean: str | None = None, meta: dict | None = None) -> Collected:
    found = await CollectedRepository.put_by_path(
        session=session,
        entity=Collected.new(url=Url.from_str(url), path=Path.from_str(path), meta=Meta.from_dict(meta or {})),
    )
    found = await CollectedRepository.put_original(
        session=session,
        collected=found,
        decoration=Decoration.from_str(""),
        body=Body.from_str(body),
    )
    if korean is not None:
        found = await CollectedRepository.put_translation(
            session=session,
            collected=found,
            language=Language.kor(),
            body=Body.from_str(korean),
        )
    return found


async def drain(session):
    while True:
        reaction = await EventGroupRepository.claim_reaction(session=session, now=datetime.now(timezone.utc), lease_sec=60)
        if reaction is None:
            return
        event_group = await EventGroupRepository.find_by_id(session=session, id=reaction.event_group_id)
        await event_dispatch.run(session=session, reaction=reaction, event_group=event_group)


async def payloads(session, name: str) -> list[dict]:
    rows = await session.execute(
        text("SELECT e.payload FROM events e JOIN event_groups g ON g.id = e.event_group_id WHERE g.name = :name"),
        {"name": name},
    )
    return [
        row.payload for row in rows
    ]


def registered(app) -> None:
    present = {(route.path, method) for route in app.routes for method in getattr(route, "methods", [])}
    for path, method, endpoint in [
        ("/api/tree", "GET", collected.get_tree),
        ("/api/file", "GET", collected.get_file),
        ("/api/raw", "GET", collected.get_raw),
        ("/api/meta", "GET", collected.get_meta),
        ("/api/search", "GET", collected.get_search),
        ("/api/opened", "POST", opened.post_opened),
        ("/api/collect", "GET", collect_job.get_jobs),
        ("/api/collect/{id}", "GET", collect_job.get_job),
        ("/api/collect", "POST", collect_job.post_job),
    ]:
        if (path, method) not in present:
            Router(path=path, methods=[method], endpoint=endpoint).register(app)


# #
# source

async def source_pure_parts(session):
    written = '# T\n\n![a](https://h/a.png "t") and ![b](</img/b c.png>)\n<img alt="x" src=\'rel/c.svg\'> ![d](data:image/png;base64,AA) ![a2](https://h/a.png)\n'
    assert image.references(text=written) == ["https://h/a.png", "/img/b c.png", "rel/c.svg"]
    inlined = image.inline(text=written, images={"https://h/a.png": "data:A", "rel/c.svg": "data:C", "/img/b c.png": "data:B"})
    assert inlined == '# T\n\n![a](data:A "t") and ![b](data:B)\n<img alt="x" src=\'data:C\'> ![d](data:image/png;base64,AA) ![a2](data:A)\n'
    assert image.inline(text=written, images={}) == written

    decoration, body = web.split(text="> ## Documentation Index\n> Fetch x\n\n# T\n\nbody\n")
    assert body == "# T\n\nbody\n" and decoration.startswith("> ## Doc")
    page = '<html><head><title>Hello World</title></head><body><article><h1>Hello World</h1><p>See <a href="/x">link</a> <img src="/i.png" alt="pic"></p><pre><code class="python">print(1)</code></pre></article></body></html>'
    assert web.convert(page=page, url="https://site.org/blog/post") == ("# Hello World\n\nSee [link](https://site.org/x)\n\n![pic](https://site.org/i.png)\n\n```python\nprint(1)\n```\n", None)
    assert web.provider(url="https://www.anthropic.com/engineering/x") == "document/anthropic-engineering"
    assert web.provider(url="https://blog.example.co/post") == "document/blog-example"

    block = {"text": "😀 bold link", "inlineStyleRanges": [{"offset": 3, "length": 4, "style": "Bold"}], "entityRanges": [{"key": 0, "offset": 8, "length": 4}]}
    assert x.inline(block=block, entities={"0": {"type": "LINK", "data": {"url": "https://a"}}}) == "😀 **bold** [link](https://a)"
    x.verify(source="# T\n\na\n\n![x](u)", translated="# T\n\n가\n\n![엑스](u)")
    await expect_raises(TranslationMismatchError, _raise(lambda: x.verify(source="# T\n\na\n\nb", translated="# T\n\n가 나")))

    assert github.rewrite(text="![i](./x.png) [d](docs/) [e](a.md)", owner="o", repository="r", branch="main", path="sub/README.md") == (
        "![i](https://raw.githubusercontent.com/o/r/main/sub/x.png) [d](https://github.com/o/r/tree/main/sub/docs/) [e](https://github.com/o/r/blob/main/sub/a.md)"
    )
    html = '<html><body><div class="ltx_document"><p>Hello <a href="#">world</a> again.</p><p>12.3</p></div></body></html>'
    assert arxiv.extract(body=html) == [{"en": "Hello ⟦0⟧ again.", "ko": ""}]
    assert arxiv.inject(body=html, segments=[{"en": "Hello ⟦0⟧ again.", "ko": "안녕 ⟦0⟧ 다시."}]) == html.replace("Hello <a", "안녕 <a").replace("</a> again.", "</a> 다시.")
    transcript = {"segments": [{"speaker": "A", "start": 0, "text": " hi"}, {"speaker": "A", "start": 3, "text": "there"}, {"speaker": "B", "start": 65, "text": "yo"}]}
    assert youtube.to_markdown(result=transcript, title="T") == "# T\n\n**[0:00:00] A:** hi there\n\n**[0:01:05] B:** yo\n"


async def _raise(call):
    call()


# #
# repository

async def collected_versions_lookup_and_check(session):
    first = await seed_document(session, path="document/t/a.md", url="https://t/a/", body="# T\n\nbody\n")
    again = await seed_document(session, path="document/t/a.md", url="https://t/a/", body="# T\n\nbody\n")
    assert again.id == first.id and again.editions.to_dict() == {"eng": 1}

    for reference in (str(first.id), "document/t/a.md", " document/t/a.md ", "https://t/a", "https://t/a/"):
        found = await CollectedRepository.find_by_reference(session=session, reference=reference)
        assert found is not None and found.id == first.id, reference
    assert await CollectedRepository.find_by_reference(session=session, reference="nope") is None
    await expect_raises(NotFoundError, CollectedRepository.get_by_reference(session=session, reference="nope"))

    await seed_document(session, path="document/t/a.md", url="https://t/a/", body="# T\n\nbody\n", korean="# T\n\n본문\n")
    assert (await collected_check.run(session=session))[0] == []
    changed = await seed_document(session, path="document/t/a.md", url="https://t/a/", body="# T\n\nchanged\n")
    assert changed.editions.to_dict() == {"eng": 2, "kor": 1}
    problems, english, korean = await collected_check.run(session=session)
    assert problems == ["번역 낡음: document/t/a.md (번역 1판, 현재 2판)"] and (english, korean) == (1, 1)
    rows = await session.execute(text("SELECT count(*) FROM collected_contents WHERE language = 'eng'"))
    assert rows.scalar() == 2

    other = await seed_document(session, path="document/t/b.md", url="https://t/a/", body="# B\n")
    assert other.id != first.id
    found = await CollectedRepository.find_original_by_url(session=session, url="https://t/a")
    assert found.id == first.id


async def collected_put_content_verifies_x(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    await seed_document(session, path="document/x/u/article/t.md", url="https://x.com/u/article/1", body="# T\n\na\n\n![x](u)\n")
    await expect_raises(
        TranslationMismatchError,
        collected_put_content.run(
            session=session,
            event_group_id=uuid.uuid4(),
            input=collected_put_content.Input(reference="document/x/u/article/t.md", text="# 다른 제목\n\n가\n\n![엑스](u)\n"),
            account_id=account.id,
        ),
    )
    loaded = await collected_put_content.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=collected_put_content.Input(reference="document/x/u/article/t.md", text="# T\n\n가\n\n![엑스](u)\n"),
    )
    found = await CollectedRepository.get_by_id(session=session, id=uuid.UUID(loaded.data["id"]))
    assert found.editions.to_dict() == {"eng": 1, "kor": 1}


async def collected_tree_shape(session):
    empty = await collected_get_only_tree.run(session=session, input=collected_get_only_tree.Input())
    assert empty.data["root"] == "collected" and [n["name"] for n in empty.data["tree"]] == ["document", "paper", "repository", "video"]

    for path in ("document/t/b.md", "document/t/a.md", "document/t/inner/deep/c.md", "document/z.md"):
        await seed_document(session, path=path, url=f"https://t/{path}", body="# x\n")
    await CollectedRepository.put_by_path(
        session=session,
        entity=Collected.new(url=Url.from_str("https://github.com/o/r"), path=Path.from_str("repository/github/o/r"), meta=Meta.from_dict({"stars": 3})),
    )
    tree = (await collected_get_only_tree.run(session=session, input=collected_get_only_tree.Input())).data["tree"]
    top = {node["name"]: node for node in tree}
    assert all(top[k]["children"] == [] for k in ("paper", "repository", "video"))
    assert [(n["type"], n["name"]) for n in top["document"]["children"]] == [("dir", "t"), ("file", "z.md")]
    folder = top["document"]["children"][0]
    assert [(n["type"], n["name"]) for n in folder["children"]] == [("dir", "inner"), ("file", "a.md"), ("file", "b.md")]
    deep = folder["children"][0]["children"][0]
    assert deep["path"] == "document/t/inner/deep" and deep["children"][0]["path"] == "document/t/inner/deep/c.md"
    leaf = folder["children"][1]
    assert set(leaf) == {"type", "id", "name", "path", "ext", "languages", "published"}
    assert leaf["ext"] == ".md" and leaf["languages"] == ["eng"] and leaf["published"] is None


# #
# image

async def collected_images_capture_and_inline(session):
    body = "# T\n\n![a](/img/a.png)\n\n![b](https://cdn.test/b.svg)\n"
    found = await seed_document(session, path="document/t/img.md", url="https://site.test/docs/img", body=body)

    original = image._download
    image._download = lambda **kwargs: (b"<svg/>", "image/svg+xml") if kwargs["url"].endswith(".svg") else (b"\x89PNG", "image/png")
    try:
        stored, failed = await collected_capture.run(session=session, collected=found, text=body)
        assert (stored, failed) == (2, [])
        assert await collected_capture.run(session=session, collected=found, text=body) == (0, [])
    finally:
        image._download = original

    images = {i.reference.to_str(): i for i in await CollectedRepository.list_images(session=session, collected_id=found.id)}
    assert images["/img/a.png"].source.to_str() == "https://site.test/img/a.png"
    assert images["/img/a.png"].to_uri() == "data:image/png;base64,iVBORw=="

    inlined = await collected_get.run(session=session, event_group_id=uuid.uuid4(), input=collected_get.Input(id="document/t/img.md"))
    assert inlined.data == {
        "id": str(found.id),
        "path": "document/t/img.md",
        "name": "img.md",
        "language": "eng",
        "content": "# T\n\n![a](data:image/png;base64,iVBORw==)\n\n![b](data:image/svg+xml;base64,PHN2Zy8+)\n",
    }
    raw = await collected_get.run(session=session, event_group_id=uuid.uuid4(), input=collected_get.Input(id="document/t/img.md", inline=False))
    assert raw.data["content"] == body
    await expect_raises(NotFoundError, collected_get.run(session=session, event_group_id=uuid.uuid4(), input=collected_get.Input(id="document/t/img.md", language="kor")))


async def collected_put_images_updates_existing(session):
    found = await seed_document(session, path="document/t/up.md", url="https://t/up", body="![a](a.png)")
    made = lambda data: Image.new(
        collected_id=found.id,
        reference=Reference.from_str("a.png"),
        source=Url.from_str("https://t/a.png"),
        mime=Mime.from_str("image/png"),
        data=Data.from_str(data),
    )
    await CollectedRepository.put_images(session=session, collected_id=found.id, images=[made("AAAA")])
    await CollectedRepository.put_images(session=session, collected_id=found.id, images=[made("BBBB")])
    images = await CollectedRepository.list_images(session=session, collected_id=found.id)
    assert [i.data.to_str() for i in images] == ["BBBB"]


# #
# collect job

async def collect_job_runs_through_reactions(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    found = await seed_document(session, path="document/t/job.md", url="https://t/job", body="# Job\n", korean="# 잡\n")

    created = await collect_create.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=collect_create.Input(input="  document/t/job.md "),
        account_id=account.id,
    )
    assert created.data["state"] == "queued" and created.data["input"] == "document/t/job.md"
    assert [(e["key"], e["state"]) for e in created.data["events"]] == [("detect", "running"), ("detect", "done"), ("fetch", "running")]
    assert created.data["events"][1]["text"] == "Detected Already collected"
    assert (await payloads(session, "collect_create"))[0]["conversation_id"] == created.data["conversation_id"]

    await drain(session)

    job = await CollectJobRepository.get_by_id(session=session, id=uuid.UUID(created.data["id"]))
    finished = job.to_dict()
    assert finished["state"] == "done" and finished["collected_id"] == str(found.id) and finished["path"] == "document/t/job.md"
    assert finished["finished_at"] and finished["created_at"]
    steps = [(e["type"], e.get("key"), e.get("state")) for e in finished["events"]]
    assert steps[3:] == [
        ("step", "fetch", "done"),
        ("collected", None, None),
        ("step", "translate", "skip"),
        ("step", "check", "running"),
        ("step", "check", "done"),
        ("done", None, None),
    ]
    assert finished["events"][3]["text"] == "New document, 6 chars"
    assert finished["events"][5]["text"] == "Korean translation is already up to date"
    assert finished["events"][-1] == {"type": "done", "text": "`document/t/job.md`", "id": str(found.id), "at": finished["events"][-1]["at"]}

    payload = (await payloads(session, "collect_fetch"))[0]
    assert payload["state"] == "done" and payload["content"] == "`document/t/job.md`"
    assert payload["sources"] == [{"id": str(found.id), "path": "document/t/job.md"}] and payload["account_id"] == str(account.id)


async def collect_job_fails_on_unknown_input(session):
    account = await AccountRepository.add(session=session, entity=make_account())
    created = await collect_create.run(
        session=session,
        event_group_id=uuid.uuid4(),
        input=collect_create.Input(input="not a thing"),
        account_id=account.id,
    )
    assert created.data["state"] == "failed" and created.data["finished_at"]
    assert [(e["type"], e.get("state")) for e in created.data["events"]] == [("step", "running"), ("step", "error"), ("done", None)]
    payload = (await payloads(session, "collect_create"))[0]
    assert payload["content"] == "Nothing was collected." and payload["sources"] is None and payload["state"] == "failed"
    await drain(session)
    job = await CollectJobRepository.get_by_id(session=session, id=uuid.UUID(created.data["id"]))
    assert job.state.to_str() == "failed"


# #
# http

async def http_collected_routes(session):
    async with client(session) as http:
        from personal_research.api.bin.server import app

        registered(app)
        async with committed() as seed:
            await AccountRepository.add(session=seed, entity=make_account())
            document = await seed_document(seed, path="document/t/page.md", url="https://t/page", body="# Page\n\nhello world\n", meta={"published": "2026-01-02"})
            await seed_document(seed, path="paper/arxiv/p.html", url="https://arxiv.org/abs/1", body="<title>P</title><p>hello</p>")

        assert (await http.get("/api/tree")).status_code == 401
        bearer = {"Authorization": f"Bearer {get_agent_config().AGENT_TOKEN}"}
        tree = await http.get("/api/tree", headers=bearer)
        assert tree.status_code == 200 and tree.json()["data"]["root"] == "collected" and tree.json()["event"] == []

        file = await http.get("/api/file", params={"id": "document/t/page.md"}, headers=bearer)
        assert file.status_code == 200 and file.json()["data"]["content"] == "# Page\n\nhello world\n" and file.json()["data"]["name"] == "page.md"
        assert (await http.get("/api/file", params={"id": "nope"}, headers=bearer)).status_code == 404

        search = await http.get("/api/search", params={"q": "HELLO world"}, headers=bearer)
        items = search.json()["data"]["items"]
        assert [i["path"] for i in items] == ["document/t/page.md"] and items[0]["hits"] == 2 and items[0]["excerpt"] == "# Page hello world"
        assert (await http.get("/api/raw", params={"id": "document/t/page.md"}, headers=bearer)).status_code == 401

        logged_in = await http.post("/api/auth/login", json={"email": "me@example.com", "password": "correct horse"})
        assert logged_in.status_code == 200

        raw = await http.get("/api/raw", params={"id": "paper/arxiv/p.html"})
        assert raw.status_code == 200 and raw.text == "<title>P</title><p>hello</p>"
        assert raw.headers["content-security-policy"] == "sandbox allow-scripts allow-popups" and raw.headers["content-type"].startswith("text/html")

        meta = await http.get("/api/meta", params={"id": str(document.id)})
        assert meta.json()["data"] == {"url": "https://t/page", "path": "document/t/page.md", "published": "2026-01-02"}

        opened_now = await http.post("/api/opened", json={"id": str(document.id)})
        assert opened_now.status_code == 200 and opened_now.json()["data"] == {"id": str(document.id)}
        assert (await http.post("/api/opened", json={"id": str(document.id)})).status_code == 200
        assert (await http.post("/api/opened", json={"id": ""})).status_code == 400
        assert (await http.post("/api/opened", json={"id": str(document.id)}, headers={"Origin": "http://evil.test"})).status_code == 403

        assert (await http.post("/api/collect", json={"input": "  "})).status_code == 400
        started = await http.post("/api/collect", json={"input": "document/t/page.md"})
        job = started.json()["data"]
        assert started.status_code == 200 and set(job) == {"id", "input", "state", "events", "path", "collected_id", "conversation_id", "created_at", "finished_at"}
        listed = await http.get("/api/collect")
        assert [j["id"] for j in listed.json()["data"]["items"]] == [job["id"]]
        assert (await http.get(f"/api/collect/{job['id']}")).json()["data"]["id"] == job["id"]
        assert (await http.get("/api/collect/nope")).status_code == 404
        assert (await http.get(f"/api/collect/{uuid.uuid4()}")).status_code == 404


TESTS = [
    source_pure_parts,
    collected_versions_lookup_and_check,
    collected_put_content_verifies_x,
    collected_tree_shape,
    collected_images_capture_and_inline,
    collected_put_images_updates_existing,
    collect_job_runs_through_reactions,
    collect_job_fails_on_unknown_input,
    http_collected_routes,
]

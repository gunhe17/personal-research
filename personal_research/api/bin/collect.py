from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from uuid import uuid4

from personal_research.api.config import get_research_config
from personal_research.api.core.exception import ApplicationError as CoreApplicationError
from personal_research.api.domain.account.account_repository import AccountRepository
from personal_research.api.domain.account.email import Email
from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session
from personal_research.api.infrastructure.source.github.client import github
from personal_research.api.infrastructure.source.web.client import web
from personal_research.api.infrastructure.source.x.client import x
from personal_research.api.usecase import collect_create
from personal_research.api.usecase import collect_get
from personal_research.api.usecase import collected_backfill
from personal_research.api.usecase import collected_check
from personal_research.api.usecase import collected_collect
from personal_research.api.usecase import collected_detect
from personal_research.api.usecase import collected_export
from personal_research.api.usecase import collected_extract
from personal_research.api.usecase import collected_get
from personal_research.api.usecase import collected_get_only_catalog
from personal_research.api.usecase import collected_get_only_stamp
from personal_research.api.usecase import collected_ingest
from personal_research.api.usecase import collected_inject
from personal_research.api.usecase import collected_put_content
from personal_research.api.usecase import log_search


# #
# cli

def main(*, argv: list[str]) -> int:
    args = _parse(argv=argv)
    try:
        if args.command == "selftest":
            asyncio.run(_selftest())
            return 0
        if args.command == "job":
            return asyncio.run(_job(args=args))
        return asyncio.run(_run(args=args))

    except CoreApplicationError as error:
        print(f"error: {error.message}", file=sys.stderr)
    except (ValueError, KeyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)

    return 1


async def _run(*, args) -> int:
    async with transactional_session(db_client.SessionLocal) as session:
        if args.command == "check":
            problems, english, korean = await collected_check.run(session=session)
            for line in problems:
                print(line)
            print(f"원문 {english}건, 번역 {korean}건, 문제 {len(problems)}건", file=sys.stderr)
            return 1 if problems else 0
        if args.command == "detect":
            print(await collected_detect.run(session=session, input=args.input))
            return 0
        if args.command == "list":
            for line in (await collected_get_only_catalog.run(session=session, input=collected_get_only_catalog.Input())).data:
                print(line)
            return 0
        if args.command == "log":
            for line in await log_search.run(session=session, limit=args.limit, level=args.level):
                print(line)
            return 0
        print(await _route(session=session, args=args))
        return 0


async def _job(*, args) -> int:
    # create
    async with transactional_session(db_client.SessionLocal) as session:
        account = await AccountRepository.get_by_email(
            session=session,
            email=Email.from_str(args.email),
        )
        created = await collect_create.run(
            session=session,
            event_group_id=uuid4(),
            input=collect_create.Input(input=args.input),
            account_id=account.id,
        )

    # wait
    while True:
        await asyncio.sleep(3)
        async with transactional_session(db_client.SessionLocal) as session:
            found = await collect_get.run(
                session=session,
                event_group_id=uuid4(),
                input=collect_get.Input(id=created.data["id"]),
                account_id=account.id,
            )
        if found.data["state"] in ("done", "failed"):
            break

    # report
    for event in found.data["events"]:
        print(event.get("text") or event.get("error") or "", file=sys.stderr)
    print(found.data["collected_id"] or "")
    return 0 if found.data["state"] == "done" else 1


async def _route(*, session, args) -> str:
    if args.command in ("auto", "paper", "x", "repo", "repo-doc", "video", "web"):
        collected = await collected_collect.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_collect.Input(
                input=getattr(args, "input", None) or getattr(args, "id", None) or args.url,
                kind=(
                    None if args.command == "auto" else args.command
                ),
                tweet_id=getattr(args, "tweet_id", None),
                path=getattr(args, "path", None),
                relative=getattr(args, "rel", None),
            ),
        )
        return collected.data["id"]
    if args.command == "ingest":
        ingested = await collected_ingest.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_ingest.Input(url=args.url, path=args.path, text=Path(args.file).read_text(encoding="utf-8")),
        )
        return ingested.data["id"]
    if args.command == "dump":
        found = await collected_get.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_get.Input(id=args.reference, language=args.language, inline=False),
        )
        _write(path=Path(args.file), text=found.data["content"])
        return args.file
    if args.command == "load":
        loaded = await collected_put_content.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_put_content.Input(reference=args.reference, language=args.language, text=Path(args.file).read_text(encoding="utf-8")),
        )
        return loaded.data["id"]
    if args.command == "extract":
        extracted = await collected_extract.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_extract.Input(reference=args.reference),
        )
        _write(path=Path(args.segments), text=json.dumps(extracted.data["segments"], ensure_ascii=False, indent=1))
        return args.segments
    if args.command == "inject":
        injected = await collected_inject.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_inject.Input(
                reference=args.reference,
                segments=json.loads(Path(args.segments).read_text(encoding="utf-8")),
                language=args.language,
            ),
        )
        return injected.data["id"]
    if args.command == "images":
        captured = await collected_backfill.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_backfill.Input(reference=args.reference),
        )
        for line in captured.data["failed"]:
            print(f"  이미지 실패 {line}", file=sys.stderr)
        return f"{captured.data['documents']} documents, {captured.data['images']} images stored, {len(captured.data['failed'])} failed"
    if args.command == "stamp":
        return (await collected_get_only_stamp.run(session=session, input=collected_get_only_stamp.Input())).data
    exported = await collected_export.run(
        session=session,
        input=collected_export.Input(folder=args.folder),
    )
    return exported.data


def _write(*, path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _parse(*, argv: list[str]):
    parser = argparse.ArgumentParser(prog="collect.py", description="외부 문서를 수집해 DB 에 넣고 번역을 관리한다.")
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("job", help="화면의 collect 처럼 worker 가 원문, 이미지, 번역을 처리하는 작업을 만든다")
    command.add_argument("input")
    command.add_argument("--email", required=True)
    command = commands.add_parser("auto", help="입력 유형을 판별해 수집한다")
    command.add_argument("input")
    command = commands.add_parser("detect", help="입력 유형만 출력한다")
    command.add_argument("input")
    command = commands.add_parser("paper", help="arXiv 논문을 자족적 html 로 받는다")
    command.add_argument("id")
    command = commands.add_parser("x", help="X 아티클을 받는다")
    command.add_argument("url")
    command.add_argument("--tweet-id")
    command = commands.add_parser("repo", help="GitHub 저장소 URL 카드를 남긴다")
    command.add_argument("url")
    command = commands.add_parser("repo-doc", help="GitHub 저장소의 문서 파일을 받는다")
    command.add_argument("url")
    command.add_argument("--path")
    command = commands.add_parser("video", help="YouTube 영상을 전사한다")
    command.add_argument("url")
    command = commands.add_parser("web", help="웹 문서를 받는다")
    command.add_argument("url")
    command.add_argument("--rel", help="보관 경로. 주면 sync 소유 여부를 따지지 않는다")
    command = commands.add_parser("ingest", help="내려받은 markdown 파일에서 상류 장식을 떼어 적재한다")
    command.add_argument("url")
    command.add_argument("path")
    command.add_argument("file")
    command = commands.add_parser("dump", help="문서 본문을 파일로 꺼낸다")
    command.add_argument("reference", help="id, 보관 경로, 원문 주소 중 아무것이나")
    command.add_argument("file")
    command.add_argument("--language", default="eng", choices=("eng", "kor"))
    command = commands.add_parser("load", help="파일을 문서 본문으로 넣는다")
    command.add_argument("reference", help="id, 보관 경로, 원문 주소 중 아무것이나")
    command.add_argument("file")
    command.add_argument("--language", default="kor", choices=("eng", "kor"))
    command = commands.add_parser("extract", help="논문 html 에서 번역할 세그먼트를 뽑는다")
    command.add_argument("reference")
    command.add_argument("segments")
    command = commands.add_parser("inject", help="번역한 세그먼트를 논문 html 에 되꽂는다")
    command.add_argument("reference")
    command.add_argument("segments")
    command.add_argument("--language", default="kor", choices=("eng", "kor"))
    command = commands.add_parser("images", help="이미 받은 문서가 가리키는 이미지를 받아 둔다")
    command.add_argument("reference", nargs="?", help="없으면 전부")
    command = commands.add_parser("export", help="DB 를 collected 파일 트리로 내보낸다")
    command.add_argument("folder", nargs="?", default=str(Path(get_research_config().DATA_PATH) / "collected"))
    commands.add_parser("check", help="원문, 번역, 메타의 정합을 검사한다")
    commands.add_parser("list", help="수집된 문서를 표준 출력에 나열한다")
    commands.add_parser("stamp", help="DB 의 문서 수, 판 수, 마지막 판 시각을 출력한다")
    command = commands.add_parser("log", help="서버 로그를 최근 것부터 보여 준다")
    command.add_argument("--limit", type=int, default=50)
    command.add_argument("--level", choices=("info", "error"))
    commands.add_parser("selftest", help="자체 검사를 돌린다")

    return parser.parse_args(argv)


# #
# selftest

async def _selftest() -> None:
    decoration, body = web.split(text="> ## Documentation Index\n> Fetch x\n\n# T\n\nbody\n")
    assert body == "# T\n\nbody\n" and decoration.startswith("> ## Doc"), (decoration, body)
    assert web.split(text="# plain\n") == ("", "# plain\n")
    block = {
        "text": "😀 bold link",
        "inlineStyleRanges": [{"offset": 3, "length": 4, "style": "Bold"}],
        "entityRanges": [{"key": 0, "offset": 8, "length": 4}],
    }
    assert x.inline(block=block, entities={"0": {"type": "LINK", "data": {"url": "https://a"}}}) == "😀 **bold** [link](https://a)"
    assert x.mismatch(source="a\n\n![x](u)", translated="가\n\n![엑스](u)") is None
    assert x.mismatch(source="a\n\nb", translated="가 나") is not None
    cases = {
        "2305.10601": "paper",
        "https://arxiv.org/abs/2305.10601v2": "paper",
        "https://x.com/rishigb/article/123": "x",
        "https://github.com/microsoft/Orchard": "repo",
        "https://github.com/o/r/blob/main/docs/a.md": "repo-doc",
        "https://www.youtube.com/watch?v=Uzoe1RYVjiA": "video",
        "https://youtu.be/Uzoe1RYVjiA": "video",
        "https://earendil.com/posts/compaction-in-pi/": "web",
    }
    for given, want in cases.items():
        got = await collected_detect.run(session=None, input=given)
        assert got == want, (given, got)
    assert web.provider(url="https://openai.com/index/an-alien-mind/") == "document/openai"
    assert web.synced(url="https://code.claude.com/docs/en/overview")
    assert github.parse(url="https://github.com/o/r/blob/dev/a/b.md") == ("o", "r", "dev", "a/b.md")
    print("ok")


if __name__ == "__main__":
    sys.exit(main(argv=sys.argv[1:]))

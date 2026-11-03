from __future__ import annotations

from pathlib import Path as FilePath
from uuid import UUID

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import TranslationCredentialMissingError
from personal_research.api.domain.common.exception import TranslationMissingError
from personal_research.api.domain.collected.collected import Collected
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.body import Body
from personal_research.api.domain.collect_job.collect_job_repository import CollectJobRepository

from personal_research.api.usecase import collect_finish
from personal_research.api.usecase import llm_call
from personal_research.api.usecase import setting_get_only_methods

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.source.x.client import x


# #
# input

class Input(CoreIn):
    id: str
    state: str


# #
# usecase

@typecheck
async def run(*, session, input: Input) -> None:
    # find
    if input.state != "running":
        return
    job = await CollectJobRepository.get_by_id(
        session=session,
        id=UUID(input.id),
    )
    if job.state.to_str() != "running" or job.collected_id is None:
        return
    collected = await CollectedRepository.get_by_id(
        session=session,
        id=job.collected_id,
    )

    # translate
    try:
        translated = await _korean(session=session, collected=collected, account_id=job.account_id)
        job = job.report({"type": "step", "key": "translate", "text": f"Korean {len(translated):,} chars", "state": "done"})

    except Exception as error:
        job = job.report({"type": "step", "key": "translate", "text": f"Translation failed: {getattr(error, 'message', None) or error}", "state": "error"})

    # finish
    await collect_finish.run(
        session=session,
        collect_job=job,
        name="collect_translate",
        check=True,
    )


# #
# internal

async def _korean(*, session, collected: Collected, account_id: UUID) -> str:
    original = await CollectedRepository.find_content(
        session=session,
        collected_id=collected.id,
        language=Language.eng(),
    )
    body = original.body.to_str()
    methods = await setting_get_only_methods.run(session=session, account_id=account_id, provider="anthropic")
    if not methods:
        raise TranslationCredentialMissingError()

    # run
    with agent.workspace(prefix="translate-") as folder:
        work = FilePath(folder)
        (work / "doc.md").write_text(body, encoding="utf-8")
        request = f"{_rules()}\n\n번역: {work / 'doc.md'} → {work / 'doc.ko.md'}"
        _, stdout, stderr = await llm_call.run(
            session=session,
            account_id=account_id,
            provider="anthropic",
            model="",
            purpose="translate",
            owner_id=str(collected.id),
            method=methods[0],
            command=[
                agent.binary(runner="claude"),
                "-p", request,
                "--allowed-tools", "Read,Write",
                "--permission-mode", "acceptEdits",
                "--disallowedTools", "Bash", "WebFetch", "WebSearch",
            ],
            request=request,
            cwd=folder,
            stdin="",
            timeout=1800,
        )
        target = work / "doc.ko.md"
        if not target.is_file():
            raise TranslationMissingError(reason=stderr.strip()[-300:] or stdout.strip()[-300:])
        translated = target.read_text(encoding="utf-8")

    # verify
    if collected.path.to_str().startswith("document/x/"):
        x.verify(source=body, translated=translated)

    # persist
    await CollectedRepository.put_translation(
        session=session,
        collected=collected,
        language=Language.kor(),
        body=Body.from_str(translated),
    )

    return translated


def _rules() -> str:
    rules = FilePath(__file__).resolve().parents[3] / ".claude" / "agents" / "translator.md"
    if not rules.is_file():
        return "영어 문서를 한국어로 옮긴다. 블록 구조를 원문과 그대로 맞춘다."

    return rules.read_text(encoding="utf-8").split("---", 2)[-1].strip()

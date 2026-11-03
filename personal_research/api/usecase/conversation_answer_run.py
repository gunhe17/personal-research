from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from uuid import UUID, uuid4

from personal_research.api.config import get_agent_config
from personal_research.api.config import get_research_config
from personal_research.api.core.exception import ApplicationError as CoreApplicationError
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.conversation import Conversation
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_event import MessageEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.conversation.message.message import Message
from personal_research.api.domain.conversation.message.rich import Rich
from personal_research.api.domain.conversation.message.sources import Sources
from personal_research.api.domain.conversation.message.status import Status
from personal_research.api.domain.conversation.message.error import Error
from personal_research.api.domain.space.space_repository import SpaceRepository
from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.setting.provider import Provider
from personal_research.api.domain.setting.method import Method

from personal_research.api.usecase import collected_export
from personal_research.api.usecase import collected_get_only_stamp
from personal_research.api.usecase import event_record
from personal_research.api.usecase import llm_call
from personal_research.api.usecase import log_create
from personal_research.api.usecase import model_search
from personal_research.api.usecase import setting_get_only_methods

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.agent.common.exception import RunTimeoutError
from personal_research.api.infrastructure.model.claude.client import claude
from personal_research.api.infrastructure.model.codex.client import codex
from personal_research.api.infrastructure.model.grok.client import grok
from personal_research.api.infrastructure.model.common.answer import Answer
from personal_research.api.infrastructure.model.common.answer import prompt
from personal_research.api.infrastructure.model.common.client import research
from personal_research.api.infrastructure.model.common.exception import UnavailableError


# #
# usecase

@typecheck
async def run(*, session, message_id: UUID) -> None:
    # find
    question = await ConversationRepository.find_message_by_id(
        session=session,
        id=message_id,
    )
    if question is None or question.status != Status.running():
        return
    conversation = await ConversationRepository.find_by_id(
        session=session,
        id=question.conversation_id,
    )
    if conversation is None:
        return

    # generate
    picked = _chosen(context=question.context.to_dict() if question.context else {})
    provider = Provider.from_str(picked["provider"])
    model = {"codex": codex, "claude": claude, "grok": grok}[provider.runner()]
    via, answer, error = "", None, ""
    try:
        request = prompt(
            context=await _context(
                session=session,
                conversation=conversation,
                question=question,
            ),
        )
        # ponytail: 전체 예산 하나로 끊는다, 하트비트가 필요해지면 recover 의 기준과 함께 바꾼다
        async with asyncio.timeout(1800):
            via, answer, error = await _generate(
                session=session,
                conversation=conversation,
                question=question,
                provider=provider,
                model=model,
                model_id=picked["model"],
                request=request,
            )

    except (RunTimeoutError, TimeoutError):
        await agent.stop(id=str(question.id))
        error = "응답 시간이 길어 중단했습니다. 다시 시도해 주세요."

    except CoreApplicationError as exc:
        error = exc.message

    # persist
    sources = []
    if answer is not None and answer.session:
        sources.append(
            ConversationEvent.updated(
                conversation=await ConversationRepository.update(
                    session=session,
                    entity=conversation.with_meta(
                        conversation.meta.with_session(runner=model.runner, values=answer.session),
                    ),
                ),
            )[0]
        )
    if answer is not None:
        completed = await ConversationRepository.update_message(
            session=session,
            entity=question.with_status(Status.completed()),
            status_was=Status.running(),
        )
        if completed is not None:
            sources.append(MessageEvent.updated(message=completed)[0])
            sources.append(
                MessageEvent.created(
                    message=await ConversationRepository.add_message(
                        session=session,
                        entity=Message.answer(
                            question=completed,
                            rich=Rich.from_dict({**answer.rich, "via": via}),
                            sources=Sources.from_json(
                                await _cited(
                                    session=session,
                                    paths=answer.sources,
                                )
                            ),
                        ),
                    ),
                )[0]
            )
    else:
        await log_create.run(
            session=session,
            level="error",
            message=f"{conversation.domain.to_str()} {question.id} {error}",
        )
        failed = await ConversationRepository.update_message(
            session=session,
            entity=question.with_status(Status.failed(), Error.from_str(error[:600])),
            status_was=Status.running(),
        )
        if failed is not None:
            sources.append(MessageEvent.updated(message=failed)[0])

    # record
    await event_record.run(
        session=session,
        id=uuid4(),
        name="conversation_answer_run",
        sources=sources,
        actor_account_id=conversation.account_id,
    )


# #
# generate

async def _generate(
    *,
    session,
    conversation: Conversation,
    question: Message,
    provider: Provider,
    model,
    model_id: str,
    request: str,
) -> tuple[str, Answer | None, str]:
    methods = await setting_get_only_methods.run(
        session=session,
        account_id=conversation.account_id,
        provider=provider.to_str(),
    )
    corpus = await _refresh(
        session=session,
        corpus=Path(__file__).resolve().parents[1] / "data" / "corpus",
    )
    failures = []
    with agent.workspace(prefix="conversation-") as folder:
        for method in methods:
            async def call(*, command: list[str], request: str) -> tuple[int, str, str]:
                return await llm_call.run(
                    session=session,
                    account_id=conversation.account_id,
                    provider=provider.to_str(),
                    model=model_id,
                    purpose=f"{conversation.domain.to_str()}_answer",
                    owner_id=str(question.id),
                    method=method,
                    command=command,
                    request=request,
                    cwd=str(corpus),
                    stdin=request,
                    timeout=600,
                )

            try:
                answered = await model.answer(
                    request=request,
                    model=model_id,
                    session=conversation.meta.session(runner=model.runner),
                    workspace=Path(folder),
                    corpus=corpus,
                    research=research(
                        api_url=get_research_config().API_URL,
                        token=get_agent_config().AGENT_TOKEN,
                    ),
                    call=call,
                )

            except UnavailableError as exc:
                failures.append(f"{Method.from_str(method).label()}: {exc.message}")
                if exc.stopped:
                    break
                continue

            return method, answered, ""

    if failures:
        return "", None, " / ".join(failures)[-600:]

    return "", None, f"{provider.label()} 에 쓸 수 있는 인증이 없습니다. 설정에서 로그인하거나 API 키를 넣어 주세요."


async def _refresh(*, session, corpus: Path) -> Path:
    stamp = (
        await collected_get_only_stamp.run(
            session=session,
            input=collected_get_only_stamp.Input(),
        )
    ).data
    marker = corpus / ".stamp"
    if marker.is_file() and marker.read_text(encoding="utf-8") == stamp:
        return corpus

    # ponytail: worker 끼리 잠그지 않는다, 동시에 내보내다 깨지면 다음 질문의 stamp 비교가 다시 내보낸다
    corpus.mkdir(parents=True, exist_ok=True)
    for child in corpus.iterdir():
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    await collected_export.run(
        session=session,
        input=collected_export.Input(folder=str(corpus)),
    )
    marker.write_text(stamp, encoding="utf-8")

    return corpus


# #
# context

def _chosen(*, context: dict) -> dict:
    picked = context.get("model") if isinstance(context.get("model"), dict) else {}
    known = next((p.models() for p in Provider.all() if p.to_str() == picked.get("provider")), [])
    if any(m["id"] == picked.get("model") for m in known):
        return {"provider": picked["provider"], "model": picked["model"]}

    return model_search.run(input=model_search.Input()).data["default"]


async def _context(*, session, conversation: Conversation, question: Message) -> dict:
    messages = await ConversationRepository.search_messages(
        session=session,
        conversation_id=conversation.id,
    )
    before = messages[:[m.id for m in messages].index(question.id)]
    documents = (
        await CollectedRepository.list_under(
            session=session,
            collected_id=conversation.collected_id,
        )
        if conversation.collected_id
        else []
    )
    found = question.to_dict()
    context = {
        "collected": [d.path.to_str() for d in documents][:200],
        "conversation": [
            {"role": m.role.to_str(), "content": m.content.to_str()[:4_000]} for m in before[-16:]
        ],
        "message": {k: found[k] for k in ("kind", "content", "context")},
    }
    if not conversation.domain.is_space():
        return context

    materials = await SpaceRepository.search_materials(
        session=session,
        space_id=conversation.space_id,
    )
    notes = await ConversationRepository.search_notes(
        session=session,
        space_id=conversation.space_id,
        account_id=conversation.account_id,
    )
    text = lambda kind, limit: [
        {"title": m.title.to_str(), "content": m.content.to_str()[:limit]} for m in materials if m.kind.to_str() == kind
    ]
    return {
        "purpose": text("plan", 20_000),
        "log": [
            {"title": m.title.to_str(), "content": m.content.to_str()[-12_000:]} for m in materials if m.kind.to_str() == "log"
        ],
        "lessons": text("lesson", 8_000),
        "notes": text("note", 4_000),
        "learning_notes": [
            n.rich.to_dict().get("learning_note") for n in notes if n.rich and n.rich.to_dict().get("learning_note")
        ],
        **context,
    }


async def _cited(*, session, paths: list[str]) -> list[dict]:
    cited = {}
    for path in paths:
        found = await CollectedRepository.find_by_reference(
            session=session,
            reference=path,
        )
        if found is not None:
            cited[found.id] = {"id": str(found.id), "path": found.path.to_str()}

    return list(cited.values())

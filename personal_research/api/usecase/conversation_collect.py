from __future__ import annotations

from typing import Any
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.conversation import Conversation
from personal_research.api.domain.conversation.domain import Domain
from personal_research.api.domain.conversation.title import Title
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_event import MessageEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.conversation.message.message import Message
from personal_research.api.domain.conversation.message.content import Content
from personal_research.api.domain.conversation.message.context import Context
from personal_research.api.domain.conversation.message.sources import Sources

from personal_research.api.usecase import event_record
from personal_research.api.usecase import conversation_get_only_root
from personal_research.api.usecase import conversation_queue


# #
# input

class Input(CoreIn):
    account_id: str
    conversation_id: str
    input: str = ""
    state: str = ""
    steps: list = []
    collected_id: str = ""
    content: str = ""
    sources: Any = None


# #
# usecase

@typecheck
async def run(*, session, input: Input) -> None:
    account_id = UUID(input.account_id)
    sources = []

    # create
    created = await ConversationRepository.add_unless_exists(
        session=session,
        entity=Conversation.new(
            id=UUID(input.conversation_id),
            account_id=account_id,
            domain=Domain.from_str("agent"),
            space_id=None,
            collected_id=None,
            title=Title.from_str("새 대화"),
        ),
    )
    if created is not None:
        sources.append(ConversationEvent.created(conversation=created)[0])

    # find
    conversation = await ConversationRepository.find_by_id(
        session=session,
        id=UUID(input.conversation_id),
    )
    if conversation is None:
        return
    messages = await ConversationRepository.search_messages(
        session=session,
        conversation_id=conversation.id,
    )
    # ponytail: 한 job 의 이벤트는 차례로 오므로 확인 후 쓰기로 멱등을 지킨다, 동시에 오게 되면 결정적 id 로
    question = next((m for m in messages if m.role.to_str() == "user"), None)

    # question
    if question is None:
        question, queued = await conversation_queue.run(
            session=session,
            conversation=conversation,
            content=input.input,
            kind="collect",
            status="completed",
        )
        sources += queued

    # card
    finished = input.state in ("done", "failed")
    carded = any(m.role.to_str() == "assistant" and m.kind is not None and m.kind.to_str() == "collect" for m in messages)
    if finished and not carded:
        if input.collected_id:
            conversation = await ConversationRepository.find_by_id(
                session=session,
                id=conversation.id,
            )
            sources.append(
                ConversationEvent.updated(
                    conversation=await ConversationRepository.update(
                        session=session,
                        entity=conversation.with_collected_id(
                            await conversation_get_only_root.run(
                                session=session,
                                collected_id=input.collected_id,
                            )
                        ),
                    ),
                )[0]
            )
        sources.append(
            MessageEvent.created(
                message=await ConversationRepository.add_message(
                    session=session,
                    entity=Message.card(
                        question=question,
                        content=Content.from_str(input.content or "수집을 마치지 못했습니다."),
                        context=Context.from_dict({"steps": input.steps}),
                        sources=(
                            Sources.from_json(input.sources) if isinstance(input.sources, list) else None
                        ),
                    ),
                ),
            )[0]
        )

    # record
    await event_record.run(
        session=session,
        id=uuid4(),
        name="conversation_collect",
        sources=sources,
        actor_account_id=account_id,
    )

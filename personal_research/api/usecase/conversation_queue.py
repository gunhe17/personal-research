from __future__ import annotations

from uuid import uuid4

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import ContextInvalidError
from personal_research.api.domain.conversation.conversation import Conversation
from personal_research.api.domain.conversation.title import Title
from personal_research.api.domain.conversation.conversation_event import ConversationEvent
from personal_research.api.domain.conversation.conversation_event import MessageEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.conversation.message.message import Message
from personal_research.api.domain.conversation.message.kind import Kind
from personal_research.api.domain.conversation.message.content import Content
from personal_research.api.domain.conversation.message.context import Context
from personal_research.api.domain.conversation.message.client_key import ClientKey
from personal_research.api.domain.conversation.message.status import Status


# #
# usecase

@typecheck
async def run(
    *,
    session,
    conversation: Conversation,
    content: object,
    kind: object = None,
    context: object = None,
    client_id: object = None,
    status: str = "queued",
) -> tuple[Message, list[CoreEvent]]:
    # validate
    if context is not None and not isinstance(context, dict):
        raise ContextInvalidError()
    question = Message.question(
        conversation_id=conversation.id,
        account_id=conversation.account_id,
        kind=Kind.from_str(kind if kind in Kind._allowed_list else "question"),
        content=Content.from_str(content if isinstance(content, str) else ""),
        context=Context.from_dict(context or {}),
        client_key=ClientKey.from_str(str(client_id or uuid4())),
        status=Status.from_str(status),
    )

    # repeat
    repeated = await ConversationRepository.find_message_by_client_key(
        session=session,
        conversation_id=conversation.id,
        client_key=question.client_key,
    )
    if repeated is not None:
        return repeated, []

    # queue
    first = await ConversationRepository.count_messages(
        session=session,
        conversation_id=conversation.id,
    ) == 0
    event, queued = MessageEvent.created(
        message=await ConversationRepository.add_message(
            session=session,
            entity=question,
        ),
    )
    sources = [event]

    # title
    if first and conversation.title.to_str() == "새 대화":
        sources.append(
            ConversationEvent.updated(
                conversation=await ConversationRepository.update(
                    session=session,
                    entity=conversation.with_title(Title.from_str(queued.content.to_str()[:48])),
                ),
            )[0]
        )

    # return
    return queued, sources

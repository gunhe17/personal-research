from __future__ import annotations

from uuid import UUID, uuid4

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.conversation_event import MessageEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.conversation.message.status import Status

from personal_research.api.usecase import event_record


# #
# usecase

@typecheck
async def run(*, session, message_id: UUID) -> bool:
    # find
    question = await ConversationRepository.find_message_by_id(
        session=session,
        id=message_id,
    )
    if question is None or question.status != Status.queued():
        return False

    # start
    started = await ConversationRepository.update_message(
        session=session,
        entity=question.with_status(Status.running()),
        status_was=Status.queued(),
    )
    if started is None:
        return False

    # record
    await event_record.run(
        session=session,
        id=uuid4(),
        name="conversation_answer_start",
        sources=[MessageEvent.updated(message=started)[0]],
        actor_account_id=started.account_id,
    )
    return True

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.conversation_event import MessageEvent
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.conversation.message.status import Status
from personal_research.api.domain.conversation.message.error import Error

from personal_research.api.usecase import event_record


# #
# usecase

@typecheck
async def run(*, session) -> list[UUID]:
    now = datetime.now(timezone.utc)

    # interrupt
    sources = []
    # 실행 예산 30분을 넘긴 running 은 그 worker 가 죽은 것이다
    for message in await ConversationRepository.search_messages_by_status(
        session=session,
        status=Status.running(),
        updated_before=now - timedelta(minutes=40),
    ):
        interrupted = await ConversationRepository.update_message(
            session=session,
            entity=message.with_status(Status.interrupted(), Error.from_str("서버가 다시 시작되었습니다. 다시 시도할 수 있습니다.")),
            status_was=Status.running(),
        )
        if interrupted is not None:
            sources.append(MessageEvent.updated(message=interrupted)[0])
    if sources:
        await event_record.run(
            session=session,
            id=uuid4(),
            name="conversation_answer_recover",
            sources=sources,
        )

    # return
    return [
        message.id
        for message in await ConversationRepository.search_messages_by_status(
            session=session,
            status=Status.queued(),
            updated_before=now - timedelta(seconds=10),
        )
    ]

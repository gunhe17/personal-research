from __future__ import annotations

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.conversation.conversation import Conversation
from personal_research.api.domain.conversation.conversation_repository import ConversationRepository
from personal_research.api.domain.collected.collected_repository import CollectedRepository


# #
# usecase

@typecheck
async def run(*, session, conversation: Conversation) -> dict:
    # find
    messages = await ConversationRepository.search_messages(
        session=session,
        conversation_id=conversation.id,
    )
    documents = (
        await CollectedRepository.list_under(
            session=session,
            collected_id=conversation.collected_id,
        )
        if conversation.collected_id
        else []
    )

    # return
    return conversation.to_detail(
        messages=[m.to_dict() for m in messages],
        documents=[
            {"id": str(d.id), "path": d.path.to_str(), "url": d.url.to_str()}
            for d in documents
        ],
    )

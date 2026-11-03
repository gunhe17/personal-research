from __future__ import annotations

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.event.event_group import EventGroup
from personal_research.api.domain.event.event_group_repository import EventGroupRepository
from personal_research.api.domain.event.reaction.reaction import Reaction

# collected
from personal_research.api.usecase import collect_fetch
from personal_research.api.usecase import collect_translate

# conversation
from personal_research.api.usecase import conversation_answer
from personal_research.api.usecase import conversation_collect

# account


# #
# dispatch

@typecheck
async def run(*, session, reaction: Reaction, event_group: EventGroup) -> None:
    # module
    module = _module(event_group_name=event_group.name.to_str(), name=reaction.name.to_str())
    if module is None:
        await EventGroupRepository.succeed_reaction(session=session, id=reaction.id)
        return

    # payload
    events = await EventGroupRepository.filter_by_event_group_id(session=session, event_group_id=reaction.event_group_id)
    event = next((e for e in events if e.id == reaction.event_id), None)
    payload = event.payload.to_dict() if event is not None else {}

    # run
    await module.run(
        session=session,
        input=module.Input.from_event(payload),
    )
    await EventGroupRepository.succeed_reaction(session=session, id=reaction.id)


# #
# internal

def _module(*, event_group_name: str, name: str):
    for _, reaction_name, module in EVENT_REACTIONS.get(event_group_name, []):
        if reaction_name == name:
            return module
    return None


# #
# reaction

EVENT_REACTIONS = {
    # collected
    "collect_create": [
        ("collect_job.created", "collect_fetch", collect_fetch),
        ("collect_job.created", "conversation_collect", conversation_collect),
    ],
    "collect_fetch": [
        ("collect_job.updated", "collect_translate", collect_translate),
        ("collect_job.updated", "conversation_collect", conversation_collect),
    ],

    # conversation
    "conversation_create": [
        ("message.created", "conversation_answer", conversation_answer),
    ],
    "conversation_ask": [
        ("message.created", "conversation_answer", conversation_answer),
    ],
    "conversation_retry": [
        ("message.updated", "conversation_answer", conversation_answer),
    ],
    "collect_translate": [
        ("collect_job.updated", "conversation_collect", conversation_collect),
    ],

    # account
}

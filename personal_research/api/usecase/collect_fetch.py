from __future__ import annotations

from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.collected_repository import CollectedRepository
from personal_research.api.domain.collected.path import Path
from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collect_job.collect_job_event import CollectJobEvent
from personal_research.api.domain.collect_job.collect_job_repository import CollectJobRepository

from personal_research.api.usecase import collect_finish
from personal_research.api.usecase import collected_collect
from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.agent.cli.client import agent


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
    if input.state != "queued":
        return
    job = await CollectJobRepository.get_by_id(
        session=session,
        id=UUID(input.id),
    )
    if job.state.to_str() != "queued":
        return
    job = job.start()

    # fetch
    try:
        collected = await collected_collect.run(
            session=session,
            event_group_id=uuid4(),
            input=collected_collect.Input(input=job.reference.to_str(), kind=job.kind.to_str()),
            account_id=job.account_id,
        )

    except Exception as error:
        await collect_finish.run(
            session=session,
            collect_job=(
                job.report({"type": "step", "key": "fetch", "text": f"Fetch failed: {getattr(error, 'message', None) or error}", "state": "error"})
                .report({"type": "done", "text": "Nothing was collected."})
            ),
            name="collect_fetch",
            check=False,
        )
        return

    data = collected.data
    job = (
        job.report({"type": "step", "key": "fetch", "text": _fetched(data=data), "state": "done", "path": data["path"], "id": data["id"]})
        .report({"type": "collected", "id": data["id"], "path": data["path"], "kind": data["kind"]})
        .collect(collected_id=UUID(data["id"]), path=Path.from_str(data["path"]))
    )

    # translate
    skipped = await _skipped(session=session, data=data)
    if skipped:
        await collect_finish.run(
            session=session,
            collect_job=job.report({"type": "step", "key": "translate", "text": skipped, "state": "skip"}),
            name="collect_fetch",
            check=True,
        )
        return

    # persist
    event, collect_job = CollectJobEvent.updated(
        collect_job=await CollectJobRepository.update(
            session=session,
            entity=job.report({"type": "step", "key": "translate", "text": "Translating to Korean", "state": "running"}),
        ),
    )
    await event_record.run(
        session=session,
        id=uuid4(),
        name="collect_fetch",
        sources=[event],
        actor_account_id=collect_job.account_id,
    )


# #
# internal

def _fetched(*, data: dict) -> str:
    if data["kind"] == "repo":
        return "Saved the repository card"
    if data["edition"] == 1:
        return f"New document, {data['size']:,} chars"

    return f"Upstream changed, now v{data['edition']}. {data['size']:,} chars"


async def _skipped(*, session, data: dict) -> str | None:
    if data["kind"] == "repo":
        return "Repository cards are not translated"
    if data["path"].endswith(".html"):
        return "Paper HTML needs segmented translation, continue with /collect"
    collected = await CollectedRepository.get_by_id(
        session=session,
        id=UUID(data["id"]),
    )
    if collected.editions.version(language=Language.kor()) == data["edition"]:
        return "Korean translation is already up to date"
    if not agent.available(runner="claude"):
        return "Skipped, claude CLI not found"

    return None

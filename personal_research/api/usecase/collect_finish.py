from __future__ import annotations

from uuid import uuid4

from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collect_job.collect_job import CollectJob
from personal_research.api.domain.collect_job.collect_job_event import CollectJobEvent
from personal_research.api.domain.collect_job.collect_job_repository import CollectJobRepository

from personal_research.api.usecase import collected_check
from personal_research.api.usecase import event_record


# #
# usecase

@typecheck
async def run(*, session, collect_job: CollectJob, name: str, check: bool) -> CollectJob:
    job = collect_job

    # check
    if check:
        job = job.report({"type": "step", "key": "check", "text": "Checking consistency", "state": "running"})
        problems, english, korean = await collected_check.run(session=session)
        job = (
            job.report(
                {
                    "type": "step",
                    "key": "check",
                    "text": f"{english:,} originals, {korean:,} translations, {len(problems)} problems",
                    "state": "error" if problems else "done",
                }
            )
            .report({"type": "done", "text": f"`{job.path.to_str()}`", "id": str(job.collected_id)})
        )

    # persist
    event, finished = CollectJobEvent.updated(
        collect_job=await CollectJobRepository.update(
            session=session,
            entity=job.finish(),
        ),
    )

    # emit
    await event_record.run(
        session=session,
        id=uuid4(),
        name=name,
        sources=[event],
        actor_account_id=finished.account_id,
    )

    return finished

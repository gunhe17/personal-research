from __future__ import annotations

import argparse
import asyncio
from uuid import UUID, uuid4

from personal_research.api.core.usecase import In as CoreIn
from personal_research.api.core.usecase import Out as CoreOut
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.common.exception import InvalidFormatError
from personal_research.api.domain.collect_job.collect_job import CollectJob
from personal_research.api.domain.collect_job.collect_job_event import CollectJobEvent
from personal_research.api.domain.collect_job.collect_job_repository import CollectJobRepository
from personal_research.api.domain.collect_job.reference import Reference
from personal_research.api.domain.collect_job.kind import Kind
from personal_research.api.domain.collect_job.progress import Progress

from personal_research.api.usecase import collected_detect
from personal_research.api.usecase import event_record

from personal_research.api.infrastructure.database.postgresql.client import db_client
from personal_research.api.infrastructure.database.common.session import transactional_session


# #
# input

class Input(CoreIn):
    input: str = ""


# #
# output

class Output(CoreOut):
    pass


# #
# usecase

@typecheck
async def run(*, session, event_group_id: UUID, input: Input, account_id: UUID) -> Output:
    reference = Reference.from_str(input.input)

    # detect
    job = CollectJob.new(
        account_id=account_id,
        conversation_id=uuid4(),
        reference=reference,
        kind=None,
        progress=Progress.from_list([]),
    ).report({"type": "step", "key": "detect", "text": "Reading the input", "state": "running"})
    try:
        kind = Kind.from_str(await collected_detect.run(session=session, input=reference.to_str()))
        job = (
            job.with_kind(kind)
            .report({"type": "step", "key": "detect", "text": f"Detected {kind.label()}", "state": "done"})
            .report({"type": "step", "key": "fetch", "text": "Fetching the original", "state": "running"})
        )

    except InvalidFormatError as error:
        job = (
            job.report({"type": "step", "key": "detect", "text": error.message, "state": "error"})
            .report({"type": "done", "text": "Nothing was collected."})
            .finish()
        )

    # persist
    event, collect_job = CollectJobEvent.created(
        collect_job=await CollectJobRepository.add(
            session=session,
            entity=job,
        ),
    )

    # return
    return Output(
        data=collect_job.to_dict(),
        event=[
            event.to_dict()
            for event in (
                await event_record.run(
                    session=session,
                    id=event_group_id,
                    name="collect_create",
                    sources=[event],
                    actor_account_id=account_id,
                )
            )
        ],
    )


# #
# cli

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--account-id", required=True)
    return parser.parse_args()

async def _main():
    args = _parse_args()
    async with transactional_session(db_client.SessionLocal) as session:
        print(
            await run(
                session=session,
                event_group_id=uuid4(),
                input=Input(input=args.input),
                account_id=UUID(args.account_id),
            )
        )

if __name__ == "__main__":
    asyncio.run(_main())

from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.collect_job.collect_job import CollectJob


@dataclass(frozen=True, kw_only=True)
class CollectJobEvent(CoreEvent[CollectJob]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, collect_job: CollectJob) -> tuple["CollectJobEvent", CollectJob]:
        return cls(act=CoreAct.created(), entity=collect_job, payload=cls._payload(collect_job), by_factory=True), collect_job

    @classmethod
    @typecheck
    def read(cls, *, collect_job: CollectJob) -> tuple["CollectJobEvent", CollectJob]:
        return cls(act=CoreAct.read(), entity=collect_job, payload=cls._payload(collect_job), by_factory=True), collect_job

    @classmethod
    @typecheck
    def updated(cls, *, collect_job: CollectJob) -> tuple["CollectJobEvent", CollectJob]:
        return cls(act=CoreAct.updated(), entity=collect_job, payload=cls._payload(collect_job), by_factory=True), collect_job

    # #
    # payload

    @staticmethod
    def _payload(collect_job: CollectJob) -> dict:
        content, done_id = collect_job.progress.outcome()
        path = collect_job.path.to_str() if collect_job.path else ""
        return {
            "id": str(collect_job.id),
            "account_id": str(collect_job.account_id),
            "conversation_id": str(collect_job.conversation_id),
            "input": collect_job.reference.to_str(),
            "kind": (
                collect_job.kind.to_str() if collect_job.kind else ""
            ),
            "state": collect_job.state.to_str(),
            "steps": collect_job.progress.to_list(),
            "path": path,
            "collected_id": (
                str(collect_job.collected_id) if collect_job.collected_id else ""
            ),
            "content": content,
            "sources": (
                [{"id": done_id, "path": path}] if done_id else None
            ),
        }

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from uuid import UUID

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.path import Path

from personal_research.api.domain.collect_job.reference import Reference
from personal_research.api.domain.collect_job.kind import Kind
from personal_research.api.domain.collect_job.state import State
from personal_research.api.domain.collect_job.progress import Progress
from personal_research.api.domain.collect_job.finished_at import FinishedAt


@dataclass(frozen=True, kw_only=True)
class CollectJob(CoreEntity):
    account_id: UUID
    conversation_id: UUID
    reference: Reference
    kind: Kind | None
    state: State
    progress: Progress
    collected_id: UUID | None = None
    path: Path | None = None
    finished_at: FinishedAt | None = None

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        account_id: UUID,
        conversation_id: UUID,
        reference: Reference,
        kind: Kind | None,
        progress: Progress,
    ) -> "CollectJob":
        job = cls(
            account_id=account_id,
            conversation_id=conversation_id,
            reference=reference,
            kind=kind,
            state=State.queued(),
            progress=progress,
            by_factory=True,
        )
        return job

    # #
    # evolve

    def with_kind(self, kind: Kind) -> "CollectJob":
        return replace(
            self,
            kind=kind,
            by_factory=True,
        )

    def report(self, item: dict) -> "CollectJob":
        return replace(
            self,
            progress=self.progress.with_item(item),
            by_factory=True,
        )

    def start(self) -> "CollectJob":
        return replace(
            self,
            state=State.running(),
            by_factory=True,
        )

    def collect(self, *, collected_id: UUID, path: Path) -> "CollectJob":
        return replace(
            self,
            collected_id=collected_id,
            path=path,
            by_factory=True,
        )

    def finish(self) -> "CollectJob":
        return replace(
            self,
            state=(
                State.done() if self.collected_id is not None else State.failed()
            ),
            finished_at=FinishedAt.from_datetime(datetime.now(timezone.utc)),
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "input": self.reference.to_str(),
            "state": self.state.to_str(),
            "events": self.progress.to_list(),
            "path": (
                self.path.to_str() if self.path else ""
            ),
            "collected_id": (
                str(self.collected_id) if self.collected_id else ""
            ),
            "conversation_id": str(self.conversation_id),
            "created_at": (
                self.created_at.astimezone(timezone.utc).replace(microsecond=0).isoformat() if self.created_at else ""
            ),
            "finished_at": (
                self.finished_at.to_str() if self.finished_at else ""
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "conversation_id": self.conversation_id,
            "collected_id": self.collected_id,
            "input": self.reference.to_str(),
            "kind": (
                self.kind.to_str() if self.kind else None
            ),
            "state": self.state.to_str(),
            "progress": self.progress.to_list(),
            "path": (
                self.path.to_str() if self.path else None
            ),
            "finished_at": (
                self.finished_at.to_datetime() if self.finished_at else None
            ),
        }

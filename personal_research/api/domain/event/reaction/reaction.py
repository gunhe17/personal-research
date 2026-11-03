from __future__ import annotations

from uuid import UUID
from datetime import datetime, timedelta
from dataclasses import dataclass, replace

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.event.reaction.name import Name
from personal_research.api.domain.event.reaction.status import Status
from personal_research.api.domain.event.reaction.attempts import Attempts
from personal_research.api.domain.event.reaction.next_attempt_at import NextAttemptAt
from personal_research.api.domain.event.reaction.claimed_at import ClaimedAt
from personal_research.api.domain.event.reaction.error import Error


@dataclass(frozen=True, kw_only=True)
class Reaction(CoreEntity):
    event_group_id: UUID
    event_id: UUID
    name: Name
    status: Status
    attempts: Attempts
    next_attempt_at: NextAttemptAt | None = None
    claimed_at: ClaimedAt | None = None
    error: Error | None = None

    # #
    # factory

    @classmethod
    @typecheck
    def new(
        cls,
        *,
        event_group_id: UUID,
        event_id: UUID,
        name: Name,
    ) -> "Reaction":
        return cls(
            event_group_id=event_group_id,
            event_id=event_id,
            name=name,
            status=Status.pending(),
            attempts=Attempts.zero(),
            by_factory=True,
        )

    # #
    # transition

    def claim(self, *, at: datetime) -> "Reaction":
        return replace(
            self,
            status=Status.claimed(),
            claimed_at=ClaimedAt.from_datetime(at),
            by_factory=True,
        )

    def succeed(self) -> "Reaction":
        return replace(
            self,
            status=Status.succeeded(),
            by_factory=True,
        )

    def fail(
        self,
        *,
        at: datetime,
        error: Error,
        retryable: bool,
        max_attempts: int,
        backoff_base_sec: int,
        backoff_cap_sec: int,
    ) -> "Reaction":
        attempted = self.attempts.increment()

        # cap
        if not retryable or attempted.to_int() >= max_attempts:
            return replace(
                self,
                status=Status.failed(),
                attempts=attempted,
                next_attempt_at=None,
                error=error,
                by_factory=True,
            )

        # backoff retry
        delay = min(backoff_cap_sec, backoff_base_sec * 2 ** (attempted.to_int() - 1))
        return replace(
            self,
            status=Status.pending(),
            attempts=attempted,
            next_attempt_at=NextAttemptAt.from_datetime(at + timedelta(seconds=delay)),
            error=error,
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "event_group_id": str(self.event_group_id),
            "event_id": str(self.event_id),
            "name": self.name.to_str(),
            "status": self.status.to_str(),
            "attempts": self.attempts.to_int(),
            "next_attempt_at": (
                self.next_attempt_at.to_str() if self.next_attempt_at else None
            ),
            "claimed_at": (
                self.claimed_at.to_str() if self.claimed_at else None
            ),
            "error": (
                self.error.to_str() if self.error else None
            ),
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "event_group_id": self.event_group_id,
            "event_id": self.event_id,
            "name": self.name.to_str(),
            "status": self.status.to_str(),
            "attempts": self.attempts.to_int(),
            "next_attempt_at": (
                self.next_attempt_at.to_datetime() if self.next_attempt_at else None
            ),
            "claimed_at": (
                self.claimed_at.to_datetime() if self.claimed_at else None
            ),
            "error": (
                self.error.to_str() if self.error else None
            ),
        }

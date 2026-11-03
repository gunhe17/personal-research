from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.opened.opened import Opened


@dataclass(frozen=True, kw_only=True)
class OpenedEvent(CoreEvent[Opened]):

    # #
    # factory

    @classmethod
    @typecheck
    def updated(cls, *, opened: Opened) -> tuple["OpenedEvent", Opened]:
        return cls(act=CoreAct.updated(), entity=opened, payload=cls._payload(opened), by_factory=True), opened

    # #
    # payload

    @staticmethod
    def _payload(opened: Opened) -> dict:
        return {"collected_id": str(opened.collected_id)}

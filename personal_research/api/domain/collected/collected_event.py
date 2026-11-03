from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.collected.collected import Collected


@dataclass(frozen=True, kw_only=True)
class CollectedEvent(CoreEvent[Collected]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, collected: Collected) -> tuple["CollectedEvent", Collected]:
        return cls(act=CoreAct.created(), entity=collected, payload=cls._payload(collected), by_factory=True), collected

    @classmethod
    @typecheck
    def read(cls, *, collected: Collected) -> tuple["CollectedEvent", Collected]:
        return cls(act=CoreAct.read(), entity=collected, payload=cls._payload(collected), by_factory=True), collected

    @classmethod
    @typecheck
    def updated(cls, *, collected: Collected) -> tuple["CollectedEvent", Collected]:
        return cls(act=CoreAct.updated(), entity=collected, payload=cls._payload(collected), by_factory=True), collected

    # #
    # payload

    @staticmethod
    def _payload(collected: Collected) -> dict:
        return {"path": collected.path.to_str(), "url": collected.url.to_str(), "editions": collected.editions.to_dict()}

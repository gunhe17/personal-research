from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.event import Event as CoreEvent
from personal_research.api.core.validate import typecheck
from personal_research.api.core.value_object import Act as CoreAct

from personal_research.api.domain.space.space import Space
from personal_research.api.domain.space.material.material import Material


@dataclass(frozen=True, kw_only=True)
class SpaceEvent(CoreEvent[Space]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, space: Space) -> tuple["SpaceEvent", Space]:
        return cls(act=CoreAct.created(), entity=space, payload=cls._payload(space), by_factory=True), space

    @classmethod
    @typecheck
    def read(cls, *, space: Space) -> tuple["SpaceEvent", Space]:
        return cls(act=CoreAct.read(), entity=space, payload=cls._payload(space), by_factory=True), space

    @classmethod
    @typecheck
    def updated(cls, *, space: Space) -> tuple["SpaceEvent", Space]:
        return cls(act=CoreAct.updated(), entity=space, payload=cls._payload(space), by_factory=True), space

    @classmethod
    @typecheck
    def deleted(cls, *, space: Space) -> tuple["SpaceEvent", Space]:
        return cls(act=CoreAct.deleted(), entity=space, payload=cls._payload(space), by_factory=True), space

    # #
    # payload

    @staticmethod
    def _payload(space: Space) -> dict:
        return {"id": str(space.id), "title": space.title.to_str()}


@dataclass(frozen=True, kw_only=True)
class MaterialEvent(CoreEvent[Material]):

    # #
    # factory

    @classmethod
    @typecheck
    def created(cls, *, material: Material) -> tuple["MaterialEvent", Material]:
        return cls(act=CoreAct.created(), entity=material, payload=cls._payload(material), by_factory=True), material

    @classmethod
    @typecheck
    def read(cls, *, material: Material) -> tuple["MaterialEvent", Material]:
        return cls(act=CoreAct.read(), entity=material, payload=cls._payload(material), by_factory=True), material

    @classmethod
    @typecheck
    def updated(cls, *, material: Material) -> tuple["MaterialEvent", Material]:
        return cls(act=CoreAct.updated(), entity=material, payload=cls._payload(material), by_factory=True), material

    @classmethod
    @typecheck
    def deleted(cls, *, material: Material) -> tuple["MaterialEvent", Material]:
        return cls(act=CoreAct.deleted(), entity=material, payload=cls._payload(material), by_factory=True), material

    # #
    # payload

    @staticmethod
    def _payload(material: Material) -> dict:
        return {"id": str(material.id), "space_id": str(material.space_id), "kind": material.kind.to_str()}

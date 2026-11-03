from __future__ import annotations

from dataclasses import dataclass, replace

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.collected.url import Url
from personal_research.api.domain.collected.path import Path
from personal_research.api.domain.collected.meta import Meta
from personal_research.api.domain.collected.editions import Editions

from personal_research.api.domain.collected.content.language import Language
from personal_research.api.domain.collected.content.version import Version


@dataclass(frozen=True, kw_only=True)
class Collected(CoreEntity):
    url: Url
    path: Path
    meta: Meta
    editions: Editions

    # #
    # factory

    @classmethod
    @typecheck
    def new(cls, *, url: Url, path: Path, meta: Meta) -> "Collected":
        collected = cls(
            url=url,
            path=path,
            meta=meta,
            editions=Editions.from_dict({}),
            by_factory=True,
        )
        return collected

    # #
    # evolve

    def with_source(self, *, url: Url, meta: Meta) -> "Collected":
        return replace(
            self,
            url=url,
            meta=meta,
            by_factory=True,
        )

    def with_edition(self, *, language: Language, version: Version) -> "Collected":
        return replace(
            self,
            editions=self.editions.with_version(language=language, version=version),
            by_factory=True,
        )

    # #
    # query

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "url": self.url.to_str(),
            "path": self.path.to_str(),
            "meta": self.meta.to_dict(),
            "editions": self.editions.to_dict(),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "url": self.url.to_str(),
            "path": self.path.to_str(),
            "meta": self.meta.to_dict(),
            "editions": self.editions.to_dict(),
        }

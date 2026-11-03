from __future__ import annotations

from dataclasses import dataclass

from personal_research.api.core.entity import Entity as CoreEntity
from personal_research.api.core.validate import typecheck

from personal_research.api.domain.log.level import Level
from personal_research.api.domain.log.message import Message


@dataclass(frozen=True, kw_only=True)
class Log(CoreEntity):
    level: Level
    message: Message

    # #
    # factory

    @classmethod
    @typecheck
    def new(cls, *, level: Level, message: Message) -> "Log":
        log = cls(level=level, message=message, by_factory=True)
        return log

    # #
    # query

    def to_line(self) -> str:
        return f"{self.created_at.replace(microsecond=0).isoformat()}  {self.level.to_str():5}  {self.message.to_str()}"

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "level": self.level.to_str(),
            "message": self.message.to_str(),
            "created_at": (
                self.created_at.isoformat() if self.created_at else None
            ),
        }

    def to_model(self) -> dict:
        return {
            "id": self.id,
            "level": self.level.to_str(),
            "message": self.message.to_str(),
        }

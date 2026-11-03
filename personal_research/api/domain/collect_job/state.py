from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class State(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("queued", "running", "done", "failed")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "State":
        # type
        if not isinstance(value, str):
            raise InvalidError("State")

        # value
        if value not in cls._allowed_list:
            raise InvalidFormatError("State")

        return cls(_value=value, by_factory=True)

    @classmethod
    def queued(cls) -> "State":
        return cls.from_str("queued")

    @classmethod
    def running(cls) -> "State":
        return cls.from_str("running")

    @classmethod
    def done(cls) -> "State":
        return cls.from_str("done")

    @classmethod
    def failed(cls) -> "State":
        return cls.from_str("failed")

    # #
    # query

    def to_str(self) -> str:
        return self._value

    def is_finished(self) -> bool:
        return self._value in ("done", "failed")

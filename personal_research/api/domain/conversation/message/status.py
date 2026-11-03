from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class Status(CoreValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("queued", "running", "completed", "failed", "cancelled", "interrupted")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Status":
        # type
        if not isinstance(value, str):
            raise InvalidError("Status")

        # format
        if value not in cls._allowed_list:
            raise InvalidFormatError("Status")

        return cls(_value=value, by_factory=True)

    @classmethod
    def queued(cls) -> "Status":
        return cls.from_str("queued")

    @classmethod
    def running(cls) -> "Status":
        return cls.from_str("running")

    @classmethod
    def completed(cls) -> "Status":
        return cls.from_str("completed")

    @classmethod
    def failed(cls) -> "Status":
        return cls.from_str("failed")

    @classmethod
    def cancelled(cls) -> "Status":
        return cls.from_str("cancelled")

    @classmethod
    def interrupted(cls) -> "Status":
        return cls.from_str("interrupted")

    # #
    # query

    def is_retryable(self) -> bool:
        return self._value in ("failed", "cancelled", "interrupted")

    def to_str(self) -> str:
        return self._value

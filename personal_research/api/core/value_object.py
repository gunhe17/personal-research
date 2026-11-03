from __future__ import annotations

from uuid import UUID
from dataclasses import InitVar, dataclass
from typing import ClassVar

from personal_research.api.core.exception import DevelopError as CoreDevelopError


@dataclass(frozen=True, kw_only=True)
class ValueObject:
    by_factory: InitVar[bool] = False

    def __post_init__(self, by_factory: bool):
        if not by_factory:
            raise CoreDevelopError(
                message=f"{type(self).__name__} 팩토리로만 생성 가능 (허용: from_*)",
                code=500,
            )


# #
# act

@dataclass(frozen=True, kw_only=True)
class Act(ValueObject):
    _value: str

    # hint
    _allowed_list: ClassVar[tuple[str, ...]] = ("created", "read", "updated", "deleted")

    # #
    # factory

    @classmethod
    def from_str(cls, value) -> "Act":
        # value
        if not isinstance(value, str) or value not in cls._allowed_list:
            raise CoreDevelopError(
                message=f"Act 허용값 아님: {value!r}",
                code=500,
            )

        return cls(_value=value, by_factory=True)

    @classmethod
    def created(cls) -> "Act":
        return cls.from_str("created")

    @classmethod
    def read(cls) -> "Act":
        return cls.from_str("read")

    @classmethod
    def updated(cls) -> "Act":
        return cls.from_str("updated")

    @classmethod
    def deleted(cls) -> "Act":
        return cls.from_str("deleted")

    # #
    # query

    def to_str(self) -> str:
        return self._value


# #
# id

@dataclass(frozen=True, kw_only=True)
class Id(ValueObject):
    _value: UUID

    # #
    # factory

    @classmethod
    def from_uuid(cls, value) -> "Id":
        # type
        if not isinstance(value, UUID):
            raise CoreDevelopError(
                message=f"{cls.__name__} UUID 필요 (실제: {type(value).__name__})",
                code=500,
            )

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_uuid(self) -> UUID:
        return self._value

    def to_str(self) -> str:
        return str(self._value)

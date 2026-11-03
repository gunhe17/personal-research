from __future__ import annotations

import re
from dataclasses import dataclass

from personal_research.api.core.value_object import ValueObject as CoreValueObject
from personal_research.api.domain.common.exception import InvalidError, InvalidFormatError


@dataclass(frozen=True, kw_only=True)
class EntityName(CoreValueObject):
    _value: str

    # #
    # factory

    @classmethod
    def from_entity(cls, entity_cls) -> "EntityName":
        return cls.from_str(cls._snake(entity_cls.__name__))

    @classmethod
    def from_str(cls, value) -> "EntityName":
        # type
        if not isinstance(value, str):
            raise InvalidError("EntityName")

        # format
        if not value.strip():
            raise InvalidFormatError("EntityName")

        return cls(_value=value, by_factory=True)

    # #
    # query

    def to_str(self) -> str:
        return self._value

    @staticmethod
    def _snake(name: str) -> str:
        return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()

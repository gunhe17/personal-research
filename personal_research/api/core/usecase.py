from __future__ import annotations

from dataclasses import dataclass
from typing import Self

from pydantic import BaseModel, ValidationError

from personal_research.api.core.exception import DevelopError as CoreDevelopError


# #
# input

class In(BaseModel):

    @classmethod
    def from_event(cls, payload: dict) -> Self:
        try:
            return cls(**{
                name: payload[name] for name in cls.model_fields if name in payload
            })
        except ValidationError as error:
            raise CoreDevelopError(message=str(error), code=500)


# #
# output

@dataclass(frozen=True, kw_only=True)
class Out:
    data: dict | list
    event: list

    def to_dict(self) -> dict:
        return {
            "data": self.data,
            "event": self.event,
        }

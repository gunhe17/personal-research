from __future__ import annotations

from functools import wraps
from types import UnionType
from typing import Union, get_args, get_origin, get_type_hints

from personal_research.api.core.exception import DevelopError as CoreDevelopError


def typecheck(func):
    hints: dict | None = None

    @wraps(func)
    def wrapper(*args, **kwargs):
        nonlocal hints
        if hints is None:
            hints = get_type_hints(func)
        for name, value in kwargs.items():
            expected = hints.get(name)
            if expected is None:
                continue
            if not _matches(value=value, expected=expected):
                raise CoreDevelopError(
                    message=f"{name} {expected} 필요 (실제: {type(value).__name__})",
                    code=500,
                )
        return func(*args, **kwargs)

    return wrapper


# #
# match

def _matches(*, value, expected) -> bool:
    try:
        return isinstance(value, expected)
    except TypeError:
        # isinstance 는 list[X] 같은 제네릭을 못 받으므로 Union 은 갈래별로, 갈래는 origin 만 검사한다
        arms = get_args(expected) if get_origin(expected) in (Union, UnionType) else (expected,)
        return any(
            isinstance(value, get_origin(arm) or arm) for arm in arms
        )

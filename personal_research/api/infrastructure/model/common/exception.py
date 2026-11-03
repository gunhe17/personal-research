from __future__ import annotations

import re

from personal_research.api.infrastructure.common.exception import InfrastructureDevelopError


# #
# base

class ModelError(InfrastructureDevelopError):
    ...


# #
# develop

class UnavailableError(ModelError):
    def __init__(self, runner: str, operation: str, exit_code: int, detail: str):
        super().__init__(
            key="model_unavailable",
            params={"runner": runner, "operation": operation, "exit_code": exit_code, "detail": detail},
            code=500,
        )

    @property
    def stopped(self) -> bool:
        return self.params["exit_code"] < 0

    @property
    def session_missing(self) -> bool:
        return bool(
            re.search(
                r"no conversation found|session not found|thread not found|no session|not found.*session|unknown (session|thread)",
                self.message,
                re.IGNORECASE,
            )
        )


class AnswerInvalidError(ModelError):
    def __init__(self, reason: str):
        super().__init__(key="model_answer_invalid", params={"reason": reason}, code=500)

from __future__ import annotations

from personal_research.api.infrastructure.common.exception import InfrastructureClientError
from personal_research.api.infrastructure.common.exception import InfrastructureDevelopError


# #
# base

class LoginError(InfrastructureClientError):
    ...


class LoginDevelopError(InfrastructureDevelopError):
    ...


# #
# client

class UrlMissingError(LoginError):
    def __init__(self, output: str):
        super().__init__(key="login_url_missing", params={"output": output}, code=400)


class PendingMissingError(LoginError):
    def __init__(self):
        super().__init__(key="login_pending_missing", params={}, code=400)


class CodeEmptyError(LoginError):
    def __init__(self):
        super().__init__(key="login_code_empty", params={}, code=400)


# #
# develop

class StartError(LoginDevelopError):
    def __init__(self, reason: str):
        super().__init__(key="login_start_failed", params={"reason": reason}, code=500)

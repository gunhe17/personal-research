from __future__ import annotations

from personal_research.api.infrastructure.common.exception import InfrastructureDevelopError


# #
# base

class AgentError(InfrastructureDevelopError):
    ...


# #
# develop

class StartError(AgentError):
    def __init__(self, reason: str):
        super().__init__(key="agent_start_failed", params={"reason": reason}, code=500)


class RunTimeoutError(AgentError):
    def __init__(self, timeout: int):
        super().__init__(key="agent_timeout", params={"timeout": timeout}, code=500)


class ConnectError(AgentError):
    retryable: bool = True

    def __init__(self, reason: str):
        super().__init__(key="agent_unreachable", params={"reason": reason}, code=500)


class RejectedError(AgentError):
    def __init__(self, reason: str):
        super().__init__(key="agent_rejected", params={"reason": reason}, code=500)

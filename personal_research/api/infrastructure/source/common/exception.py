from __future__ import annotations

from personal_research.api.infrastructure.common.exception import InfrastructureClientError
from personal_research.api.infrastructure.common.exception import InfrastructureDevelopError


# #
# client

class SourceNotFoundError(InfrastructureClientError):
    def __init__(self, target: str, identifier: str):
        super().__init__(key="not_found", params={"target": target, "identifier": identifier}, code=404)


class SourceInvalidError(InfrastructureClientError):
    def __init__(self, target: str):
        super().__init__(key="invalid_format", params={"target": target}, code=400)


class TranslationMismatchError(InfrastructureClientError):
    def __init__(self, reason: str):
        super().__init__(key="source_translation_mismatch", params={"reason": reason}, code=400)


# #
# develop

class FetchError(InfrastructureDevelopError):
    def __init__(self, url: str, reason: str, status: int | None = None):
        self.status = status
        super().__init__(
            key="source_fetch_failed",
            params={"url": url, "reason": reason},
            code=500,
            retryable=(
                status is None or status >= 500
            ),
        )


class ToolError(InfrastructureDevelopError):
    def __init__(self, tool: str, reason: str):
        super().__init__(key="source_tool_failed", params={"tool": tool, "reason": reason}, code=500)

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from tempfile import TemporaryDirectory


# #
# agent

class Agent(ABC):
    @property
    @abstractmethod
    def remote(self) -> bool: ...

    # #
    # run

    @abstractmethod
    async def run(
        self,
        *,
        id: str,
        command: list[str],
        cwd: str,
        env: dict[str, str],
        stdin: str,
        timeout: int,
    ) -> tuple[int, str, str]: ...

    @abstractmethod
    async def stop(self, *, id: str) -> None: ...

    @abstractmethod
    async def skills(self) -> list[dict]: ...

    # #
    # local

    @abstractmethod
    def binary(self, *, runner: str) -> str: ...

    @abstractmethod
    def available(self, *, runner: str) -> bool: ...

    @abstractmethod
    def environment(self, *, env: dict[str, str]) -> dict[str, str]: ...

    @abstractmethod
    def workspace(self, *, prefix: str) -> TemporaryDirectory: ...

    # #
    # home

    @abstractmethod
    def home(self, *, runner: str, account_id: str, method: str) -> dict[str, str]: ...

    @abstractmethod
    def read_auth(self, *, runner: str, account_id: str, method: str) -> tuple[str, datetime | None]: ...

    @abstractmethod
    def write_auth(self, *, runner: str, account_id: str, method: str, content: str) -> None: ...

    @abstractmethod
    def remove_home(self, *, runner: str, account_id: str, method: str) -> None: ...

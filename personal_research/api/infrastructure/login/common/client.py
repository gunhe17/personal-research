from __future__ import annotations

from abc import ABC, abstractmethod


# #
# login

class Login(ABC):
    @abstractmethod
    async def start(self, *, account_id: str, runner: str, method: str, env: dict[str, str]) -> None: ...

    @abstractmethod
    def pending(self, *, account_id: str, runner: str, method: str) -> dict | None: ...

    @abstractmethod
    async def submit(self, *, account_id: str, runner: str, method: str, code: str) -> str: ...

    @abstractmethod
    def cancel(self, *, account_id: str, runner: str, method: str) -> None: ...

    @abstractmethod
    async def signed(self, *, runner: str, env: dict[str, str]) -> dict: ...

    @abstractmethod
    async def logout(self, *, runner: str, env: dict[str, str]) -> None: ...

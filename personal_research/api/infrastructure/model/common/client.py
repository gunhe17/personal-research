from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Awaitable, Callable, ClassVar

from personal_research.api.infrastructure.model.common.answer import Answer
from personal_research.api.infrastructure.model.common.exception import UnavailableError

Call = Callable[..., Awaitable[tuple[int, str, str]]]  # await call(command=[...], request="...") -> (exit_code, stdout, stderr)


# #
# model

class Model(ABC):
    runner: ClassVar[str]

    async def answer(
        self,
        *,
        request: str,
        model: str,
        session: dict,
        workspace: Path,
        corpus: Path,
        research: list[str],
        call: Call,
    ) -> Answer:
        try:
            return await self._answer(
                request=request,
                model=model,
                session=session,
                workspace=workspace,
                corpus=corpus,
                research=research,
                call=call,
            )

        except UnavailableError as exc:
            if not exc.session_missing:
                raise

        return await self._answer(
            request=request,
            model=model,
            session={},
            workspace=workspace,
            corpus=corpus,
            research=research,
            call=call,
        )

    @abstractmethod
    async def _answer(
        self,
        *,
        request: str,
        model: str,
        session: dict,
        workspace: Path,
        corpus: Path,
        research: list[str],
        call: Call,
    ) -> Answer: ...

    @staticmethod
    def _json(*, text: str) -> dict:
        try:
            found = json.loads(text)

        except json.JSONDecodeError:
            return {}

        return found if isinstance(found, dict) else {}


# #
# research

def research(*, api_url: str, token: str) -> list[str]:
    return [
        str(
            Path(
                __file__
            )
            .resolve()
            .parents[4] / "agent" / "bin" / "mcp.py"
        ),
        api_url,
        token,
    ]

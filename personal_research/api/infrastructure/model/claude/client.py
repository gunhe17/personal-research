from __future__ import annotations

import json
from pathlib import Path
from typing import ClassVar

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.model.common.answer import Answer
from personal_research.api.infrastructure.model.common.answer import parse
from personal_research.api.infrastructure.model.common.answer import schema
from personal_research.api.infrastructure.model.common.client import Call
from personal_research.api.infrastructure.model.common.client import Model
from personal_research.api.infrastructure.model.common.exception import UnavailableError


# #
# claude

class Claude(Model):
    # hint
    runner: ClassVar[str] = "claude"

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
    ) -> Answer:
        session_id = session.get("session_id")

        # run
        exit_code, stdout, stderr = await call(
            command=[
                agent.binary(runner=self.runner), "-p",
                "--output-format", "json",
                "--json-schema", json.dumps(schema()),
                "--model", model,
                "--strict-mcp-config",
                "--mcp-config", json.dumps({"mcpServers": {"research": {"command": "python3", "args": research}}}),
                "--allowedTools", "Read", "Grep", "Glob",
                "mcp__research__search_collected", "mcp__research__read_document", "mcp__research__list_collected",
                "--disallowedTools", "Bash", "Edit", "Write", "WebFetch", "WebSearch",
                *(["--resume", session_id] if session_id else []),
            ],
            request=request,
        )

        # parse
        result = self._json(text=stdout)
        if exit_code != 0 or result.get("is_error") or not isinstance(result.get("structured_output"), dict):
            failed = str(result.get("result") or stderr or stdout)
            raise UnavailableError(runner="Claude", operation="답변", exit_code=exit_code, detail=failed.strip()[-300:])
        answered = parse(
            answer=result["structured_output"],
            session=(
                {"session_id": result["session_id"], "model": model} if result.get("session_id") and not session_id else None
            ),
        )

        return answered


# #
# client

claude = Claude()

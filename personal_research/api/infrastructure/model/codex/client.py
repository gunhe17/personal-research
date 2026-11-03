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
# codex

class Codex(Model):
    # hint
    runner: ClassVar[str] = "codex"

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
        thread_id = session.get("thread_id")
        output = workspace / "answer.json"
        output.unlink(missing_ok=True)
        (workspace / "schema.json").write_text(json.dumps(schema()), encoding="utf-8")

        # run
        exit_code, stdout, stderr = await call(
            command=[
                agent.binary(runner=self.runner), "-a", "never", "exec", "-s", "read-only",
                "--json", "--skip-git-repo-check",
                "--output-schema", str(workspace / "schema.json"),
                "-o", str(output),
                "-C", str(corpus),
                "-m", model,
                "-c", "features.shell_tool=false",
                "-c", "features.unified_exec=false",
                "-c", 'mcp_servers.research.command="python3"',
                "-c", f"mcp_servers.research.args={json.dumps(research)}",
                *(["resume", thread_id] if thread_id else []),
                "-",
            ],
            request=request,
        )

        # parse
        events = [self._json(text=line) for line in stdout.splitlines()]
        if exit_code != 0 or not output.is_file():
            failed = next((str(e.get("message") or "") for e in reversed(events) if e.get("type") == "error"), stderr)
            raise UnavailableError(runner="Codex", operation="답변", exit_code=exit_code, detail=failed.strip()[-300:])
        started = next((e.get("thread_id") for e in events if e.get("type") == "thread.started"), None)
        answered = parse(
            answer=self._json(
                text=output.read_text(encoding="utf-8"),
            ),
            session=(
                {"thread_id": started, "model": model} if started and not thread_id else None
            ),
        )

        return answered


# #
# client

codex = Codex()

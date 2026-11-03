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
# grok

class Grok(Model):
    # hint
    runner: ClassVar[str] = "grok"
    _research_prompt: ClassVar[str] = "지금은 답하지 말고 조사만 하세요. search_collected 도구로 관련 문서를 찾고 read_document 도구로 읽어, 답에 쓸 내용과 근거 path 를 짧게 정리해 두세요. 답변 JSON 은 다음 요청에서 만듭니다."
    _answer_prompt: ClassVar[str] = "앞에서 조사한 내용으로 처음 요청에 대한 최종 답변을 요청된 JSON 하나로 만드세요. 근거로 쓴 문서의 path 를 sources 에 적으세요."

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
        base = [
            agent.binary(runner=self.runner),
            "--output-format", "json",
            "-m", model,
            "--tools", "read_file,grep,list_dir",
            "--always-approve",
            "--disallowed-tools", "Agent",
            "--disable-web-search",
            *(["--trust"] if agent.remote else []),
        ]

        # configure
        (corpus / ".grok").mkdir(exist_ok=True)
        (corpus / ".grok" / "config.toml").write_text(
            f"[mcp_servers.research]\ncommand = \"python3\"\nargs = {json.dumps(research)}\nenabled = true\n",
            encoding="utf-8",
        )

        # research
        (workspace / "research.txt").write_text(request + "\n\n" + self._research_prompt, encoding="utf-8")
        exit_code, stdout, stderr = await call(
            command=[
                *base,
                "--prompt-file", str(workspace / "research.txt"),
                *(["-r", session_id] if session_id else []),
            ],
            request=request,
        )
        studied = self._json(text=stdout)
        session_id = session_id or studied.get("sessionId")
        if exit_code != 0 or not session_id:
            failed = str(studied.get("text") or stderr or stdout)
            raise UnavailableError(runner="Grok", operation="조사", exit_code=exit_code, detail=failed.strip()[-300:])

        # answer
        (workspace / "answer.txt").write_text(self._answer_prompt, encoding="utf-8")
        exit_code, stdout, stderr = await call(
            command=[
                *base,
                "--prompt-file", str(workspace / "answer.txt"),
                "--json-schema", json.dumps(schema()),
                "-r", session_id,
            ],
            request=self._answer_prompt,
        )
        result = self._json(text=stdout)
        if exit_code != 0 or not isinstance(result.get("structuredOutput"), dict):
            failed = str(result.get("text") or stderr or stdout)
            raise UnavailableError(runner="Grok", operation="답변", exit_code=exit_code, detail=failed.strip()[-300:])
        answered = parse(
            answer=result["structuredOutput"],
            session={"session_id": session_id, "model": model},
        )

        return answered


# #
# client

grok = Grok()

from __future__ import annotations

import asyncio
import importlib.util
import os
import re
import shutil
import signal
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar

import httpx

from personal_research.api.config import get_agent_config
from personal_research.api.config import get_research_config
from personal_research.api.config import get_model_config
from personal_research.api.infrastructure.agent.common.client import Agent
from personal_research.api.infrastructure.agent.common.exception import ConnectError
from personal_research.api.infrastructure.agent.common.exception import RejectedError
from personal_research.api.infrastructure.agent.common.exception import RunTimeoutError
from personal_research.api.infrastructure.agent.common.exception import StartError


# #
# cli

class Cli(Agent):
    # hint
    _hidden: ClassVar[re.Pattern] = re.compile(r"ENCRYPTION_KEY|PASSWORD|AGENT_TOKEN|_API_KEY$")
    _homes: ClassVar[dict[str, str]] = {"codex": "CODEX_HOME", "grok": "GROK_HOME"}

    def __init__(self, *, url: str, data: str):
        self._url = url.rstrip("/")
        self._root = Path(__file__).resolve().parents[4]
        self._data = Path(data)

    @property
    def remote(self) -> bool:
        return bool(self._url)

    # #
    # run

    async def run(
        self,
        *,
        id: str,
        command: list[str],
        cwd: str,
        env: dict[str, str],
        stdin: str,
        timeout: int,
    ) -> tuple[int, str, str]:
        if self._url:
            return await self._run_remote(id=id, command=command, cwd=cwd, env=env, stdin=stdin, timeout=timeout)

        return await self._run_local(id=id, command=command, cwd=cwd, env=env, stdin=stdin, timeout=timeout)

    async def stop(self, *, id: str) -> None:
        if self._url:
            await self._post(path="/stop", payload={"id": id}, timeout=10)
            return

        # 실행은 worker 프로세스, 취소는 api 프로세스라 메모리 대신 pid 파일로 찾는다
        running = self._running(id=id)
        if running.is_file():
            self._halt(pid=int(running.read_text()))

    async def skills(self) -> list[dict]:
        if self._url:
            try:
                async with httpx.AsyncClient(timeout=10) as client:
                    response = await client.get(self._url + "/tools")
                    response.raise_for_status()

            except httpx.HTTPError as exc:
                raise ConnectError(reason=str(exc))

            return response.json()["items"]

        spec = importlib.util.spec_from_file_location("research_mcp", self._root / "agent" / "bin" / "mcp.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        return [
            {"name": name, "description": tool["spec"]["description"]} for name, tool in module.TOOLS.items()
        ]

    # #
    # local

    def binary(self, *, runner: str) -> str:
        found = {
            "codex": get_model_config().CODEX_BIN or shutil.which("codex") or "codex",
            "claude": shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude"),
            "grok": shutil.which("grok") or str(Path.home() / ".grok" / "bin" / "grok"),
        }[runner]

        return found if Path(found).exists() else runner

    def available(self, *, runner: str) -> bool:
        found = self.binary(runner=runner)

        return Path(found).is_file() or bool(shutil.which(found))

    def environment(self, *, env: dict[str, str]) -> dict[str, str]:
        inherited = {
            key: value for key, value in os.environ.items() if not self._hidden.search(key)
        }

        return {
            **inherited,
            **env,
        }

    def workspace(self, *, prefix: str) -> TemporaryDirectory:
        work = self._data / "work"
        work.mkdir(parents=True, exist_ok=True)

        return TemporaryDirectory(prefix=prefix, dir=work)

    # #
    # home

    def home(self, *, runner: str, account_id: str, method: str) -> dict[str, str]:
        if runner not in self._homes:
            return {}
        folder = self._folder(runner=runner, account_id=account_id, method=method)
        folder.mkdir(parents=True, exist_ok=True)
        folder.chmod(0o700)

        return {
            self._homes[runner]: str(folder),
        }

    def read_auth(self, *, runner: str, account_id: str, method: str) -> tuple[str, datetime | None]:
        if runner not in self._homes:
            return "", None
        path = self._folder(runner=runner, account_id=account_id, method=method) / "auth.json"
        if not path.is_file():
            return "", None

        return (
            path.read_text(encoding="utf-8"),
            datetime.fromtimestamp(path.stat().st_mtime, timezone.utc),
        )

    def write_auth(self, *, runner: str, account_id: str, method: str, content: str) -> None:
        if runner not in self._homes:
            return
        folder = self._folder(runner=runner, account_id=account_id, method=method)
        path = folder / "auth.json"
        if not content:
            path.unlink(missing_ok=True)
            return
        folder.mkdir(parents=True, exist_ok=True)
        folder.chmod(0o700)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(content)

    def remove_home(self, *, runner: str, account_id: str, method: str) -> None:
        if runner not in self._homes:
            return
        shutil.rmtree(self._folder(runner=runner, account_id=account_id, method=method), ignore_errors=True)

    # #
    # internal

    async def _run_local(
        self,
        *,
        id: str,
        command: list[str],
        cwd: str,
        env: dict[str, str],
        stdin: str,
        timeout: int,
    ) -> tuple[int, str, str]:
        # spawn
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=cwd,
                env=self.environment(env=env),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
            )

        except OSError as exc:
            raise StartError(reason=str(exc))

        running = self._running(id=id)
        running.parent.mkdir(parents=True, exist_ok=True)
        running.write_text(str(process.pid))

        # wait
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(stdin.encode("utf-8")), timeout)

        except TimeoutError:
            raise RunTimeoutError(timeout=timeout)

        finally:
            if process.returncode is None:
                self._halt(pid=process.pid)
                await process.wait()
            running.unlink(missing_ok=True)

        return (
            process.returncode,
            stdout.decode("utf-8", errors="replace"),
            stderr.decode("utf-8", errors="replace"),
        )

    async def _run_remote(
        self,
        *,
        id: str,
        command: list[str],
        cwd: str,
        env: dict[str, str],
        stdin: str,
        timeout: int,
    ) -> tuple[int, str, str]:
        done = await self._post(
            path="/run",
            payload={"id": id, "command": command, "cwd": cwd, "env": env, "stdin": stdin, "timeout": timeout},
            timeout=timeout + 60,
        )
        if done.get("error"):
            raise RejectedError(reason=str(done["error"]))
        if done.get("timeout"):
            raise RunTimeoutError(timeout=timeout)

        return done["code"], done["stdout"], done["stderr"]

    async def _post(self, *, path: str, payload: dict, timeout: int) -> dict:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(self._url + path, json=payload)

        except httpx.HTTPError as exc:
            raise ConnectError(reason=str(exc))

        try:
            found = response.json()

        except ValueError:
            found = {}

        return found or {"error": f"HTTP {response.status_code}"}

    def _running(self, *, id: str) -> Path:
        return self._data / "work" / ".running" / id.replace("/", "_")

    def _folder(self, *, runner: str, account_id: str, method: str) -> Path:
        return self._data / "cli" / runner / account_id / method

    @staticmethod
    def _halt(*, pid: int) -> None:
        try:
            os.killpg(pid, signal.SIGTERM)

        except ProcessLookupError:
            pass


# #
# client

agent = Cli(
    url=get_agent_config().AGENT_URL,
    data=get_research_config().DATA_PATH,
)

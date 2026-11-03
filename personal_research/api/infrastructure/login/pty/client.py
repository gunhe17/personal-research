from __future__ import annotations

import asyncio
import fcntl
import json
import os
import pty
import re
import signal
import struct
import subprocess
import termios
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.login.common.client import Login
from personal_research.api.infrastructure.login.common.exception import CodeEmptyError
from personal_research.api.infrastructure.login.common.exception import PendingMissingError
from personal_research.api.infrastructure.login.common.exception import StartError
from personal_research.api.infrastructure.login.common.exception import UrlMissingError


# #
# pending

@dataclass(kw_only=True)
class Pending:
    process: subprocess.Popen
    master: int
    needs_code: bool
    started: float
    output: str = ""
    url: str = ""
    code: str = ""
    error: str = ""


# #
# pty

class Pty(Login):
    # hint
    _starts: ClassVar[dict[str, list[str]]] = {
        "codex": ["login", "--device-auth"],
        "claude": ["setup-token"],
        "grok": ["login", "--device-auth"],
    }
    _statuses: ClassVar[dict[str, list[str]]] = {
        "codex": ["login", "status"],
        "claude": ["auth", "status"],
        "grok": ["models"],
    }
    _escape: ClassVar[re.Pattern] = re.compile(r"\x1b\[[0-9;?<>=]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-_]")
    _url: ClassVar[re.Pattern] = re.compile(r"https://\S+")
    _code: ClassVar[re.Pattern] = re.compile(r"\b[A-Z0-9]{4}-[A-Z0-9]{4,5}\b")
    _token: ClassVar[re.Pattern] = re.compile(r"sk-ant-oat\d+-[A-Za-z0-9_\-]+")
    _expires: ClassVar[int] = 900

    def __init__(self):
        self._pending: dict[tuple[str, str, str], Pending] = {}
        self._lock = threading.Lock()

    # #
    # command

    async def start(self, *, account_id: str, runner: str, method: str, env: dict[str, str]) -> None:
        key = (account_id, runner, method)
        self.cancel(account_id=account_id, runner=runner, method=method)

        # spawn
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 4000, 0, 0))
        try:
            process = subprocess.Popen(
                [agent.binary(runner=runner), *self._starts[runner]],
                stdin=slave,
                stdout=slave,
                stderr=slave,
                env={**agent.environment(env=env), "BROWSER": "true", "TERM": "xterm-256color", "COLUMNS": "4000"},
                start_new_session=True,
            )

        except OSError as exc:
            os.close(master)
            raise StartError(reason=str(exc))

        finally:
            os.close(slave)

        pending = Pending(process=process, master=master, needs_code=runner == "claude", started=time.time())
        with self._lock:
            self._pending[key] = pending
        threading.Thread(target=self._read, kwargs={"key": key, "pending": pending}, daemon=True).start()

        # url
        deadline = time.time() + 20
        while time.time() < deadline and not pending.url and process.poll() is None:
            await asyncio.sleep(0.2)
        if not pending.url:
            self.cancel(account_id=account_id, runner=runner, method=method)
            raise UrlMissingError(output=pending.output.strip()[-200:])

    async def submit(self, *, account_id: str, runner: str, method: str, code: str) -> str:
        with self._lock:
            pending = self._pending.get((account_id, runner, method))
        if not pending or not pending.needs_code:
            raise PendingMissingError()
        if not code.strip():
            raise CodeEmptyError()

        # type
        os.write(pending.master, code.strip().encode("utf-8"))
        await asyncio.sleep(0.3)
        os.write(pending.master, b"\r")

        # token
        deadline = time.time() + 60
        while time.time() < deadline and pending.process.poll() is None and not self._token.search(pending.output):
            await asyncio.sleep(0.3)
        found = self._token.search(pending.output)
        if not found:
            pending.error = "토큰을 받지 못했습니다. 코드를 다시 확인해 주세요."
            return ""
        self.cancel(account_id=account_id, runner=runner, method=method)

        return found.group(0)

    def cancel(self, *, account_id: str, runner: str, method: str) -> None:
        with self._lock:
            pending = self._pending.pop((account_id, runner, method), None)
        if not pending:
            return
        try:
            os.killpg(pending.process.pid, signal.SIGTERM)

        except ProcessLookupError:
            pass
        self._close(master=pending.master)

    async def logout(self, *, runner: str, env: dict[str, str]) -> None:
        try:
            await self._execute(command=[agent.binary(runner=runner), "logout"], env=env)

        except (OSError, TimeoutError):
            pass

    # #
    # query

    def pending(self, *, account_id: str, runner: str, method: str) -> dict | None:
        with self._lock:
            pending = self._pending.get((account_id, runner, method))
            if pending and pending.process.poll() is not None:
                self._pending.pop((account_id, runner, method))
                self._close(master=pending.master)
                pending = None
        if not pending:
            return None

        return {
            "url": pending.url,
            "code": pending.code,
            "needs_code": pending.needs_code,
            "error": pending.error,
        }

    async def signed(self, *, runner: str, env: dict[str, str]) -> dict:
        if runner == "claude" and "CLAUDE_CODE_OAUTH_TOKEN" not in agent.environment(env=env):
            return {"logged_in": False, "detail": ""}
        command = [agent.binary(runner=runner), *self._statuses[runner]]

        # status
        try:
            code, stdout, stderr = await self._execute(command=command, env=env)

        except (OSError, TimeoutError) as exc:
            return {"logged_in": False, "detail": f"{Path(command[0]).name} 를 실행하지 못했습니다. {exc}"[:200]}
        output = self._escape.sub("", stdout + stderr).strip()
        first = output.splitlines()[0] if output else ""

        # parse
        if runner == "claude":
            try:
                parsed = json.loads(stdout)

            except json.JSONDecodeError:
                parsed = {}
            parsed = parsed if isinstance(parsed, dict) else {}
            return {
                "logged_in": bool(parsed.get("loggedIn")),
                "detail": (
                    (parsed.get("email") or parsed.get("authMethod") or "") if parsed.get("loggedIn") else ""
                ),
            }
        if runner == "codex":
            return {
                "logged_in": code == 0 and "Logged in" in output,
                "detail": first.removeprefix("Logged in using ").strip(),
            }
        via = re.search(r"logged in with (\S+?)\.?$", first, re.IGNORECASE)

        return {
            "logged_in": "logged in" in first.lower(),
            "detail": via.group(1) if via else "",
        }

    # #
    # internal

    async def _execute(self, *, command: list[str], env: dict[str, str]) -> tuple[int, str, str]:
        process = await asyncio.create_subprocess_exec(
            *command,
            env=agent.environment(env=env),
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), 20)

        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()

        return (
            process.returncode,
            stdout.decode("utf-8", errors="replace"),
            stderr.decode("utf-8", errors="replace"),
        )

    def _read(self, *, key: tuple[str, str, str], pending: Pending) -> None:
        while True:
            try:
                chunk = os.read(pending.master, 4096)

            except OSError:
                return
            if not chunk:
                return
            pending.output += self._escape.sub("", chunk.decode("utf-8", errors="replace"))
            if not pending.url:
                urls = self._url.findall(pending.output)
                if urls:
                    pending.url = urls[-1].rstrip(".,)")
                found = self._code.search(pending.output)
                pending.code = found.group(0) if found else ""
            if time.time() - pending.started > self._expires:
                self.cancel(account_id=key[0], runner=key[1], method=key[2])
                return

    @staticmethod
    def _close(*, master: int) -> None:
        try:
            os.close(master)

        except OSError:
            pass


# #
# client

login = Pty()

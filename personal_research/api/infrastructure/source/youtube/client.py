from __future__ import annotations

import asyncio
import datetime
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import ClassVar

from personal_research.api.infrastructure.source.common.client import Document, Source
from personal_research.api.infrastructure.source.common.exception import ToolError


# #
# youtube

class Youtube(Source):
    # hint
    _model: ClassVar[str] = "large-v3-turbo"

    def match(self, *, input: str) -> bool:
        return re.match(r"^https?://(?:www\.|m\.)?(?:youtube\.com|youtu\.be)/", input.strip()) is not None

    async def get(self, *, url: str) -> Document:
        return await asyncio.to_thread(self._get, url)

    def _get(self, url: str) -> Document:
        token = self._token()
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)

            # audio
            self._run(
                tool="yt-dlp",
                command=[
                    "yt-dlp", "-f", "bestaudio", "-x", "--audio-format", "m4a",
                    "-o", str(work / "audio.%(ext)s"),
                    "--print-to-file", "%(title)s\n%(channel)s", str(work / "meta.txt"),
                    url,
                ],
            )
            title, channel = (work / "meta.txt").read_text().strip().split("\n")

            # transcript
            self._run(
                tool="whisperx",
                command=[
                    "whisperx", str(work / "audio.m4a"),
                    "--model", self._model, "--language", "en", "--compute_type", "int8",
                    "--diarize", "--hf_token", token,
                    "--output_format", "json", "--output_dir", str(work),
                ],
            )
            result = json.loads((work / "audio.json").read_text())

        document = Document(
            path=f"video/youtube/{self._slugify(title=title)}.md",
            content=self.to_markdown(result=result, title=title),
            url=url,
            meta={
                "channel": channel,
                "fetched": self._today(),
                "via": f"yt-dlp + whisperx {self._model} + pyannote diarization",
            },
        )

        return document

    @staticmethod
    def _run(*, tool: str, command: list[str]) -> None:
        try:
            subprocess.run(command, check=True)

        except (OSError, subprocess.CalledProcessError) as exc:
            raise ToolError(tool=tool, reason=str(exc))

    @staticmethod
    def _token() -> str:
        # ponytail: HuggingFace's own lookup order, not app config
        token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
        cached = Path.home() / ".cache" / "huggingface" / "token"
        if not token and cached.exists():
            token = cached.read_text().strip()
        if not token:
            raise ToolError(tool="whisperx", reason="HF 토큰 없음, HF_TOKEN 이나 ~/.cache/huggingface/token 에 둔다")

        return token

    # #
    # render

    def to_markdown(self, *, result: dict, title: str) -> str:
        lines = [f"# {title}", ""]
        speaker, start, texts = None, None, []
        for segment in result["segments"]:
            current = segment.get("speaker", "UNKNOWN")
            if current != speaker:
                if texts:
                    lines += [f"**[{self._clock(seconds=start)}] {speaker}:** {' '.join(texts)}", ""]
                speaker, start, texts = current, segment["start"], []
            texts.append(segment["text"].strip())
        if texts:
            lines += [f"**[{self._clock(seconds=start)}] {speaker}:** {' '.join(texts)}", ""]

        return "\n".join(lines)

    @staticmethod
    def _clock(*, seconds: float) -> str:
        return str(datetime.timedelta(seconds=int(seconds)))


# #
# client

youtube = Youtube()

from __future__ import annotations

import asyncio
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import ClassVar

from personal_research.api.infrastructure.source.common.client import Document, Source
from personal_research.api.infrastructure.source.common.exception import FetchError
from personal_research.api.infrastructure.source.common.exception import SourceInvalidError
from personal_research.api.infrastructure.source.common.exception import SourceNotFoundError
from personal_research.api.infrastructure.source.common.exception import ToolError
from personal_research.api.infrastructure.source.common.exception import TranslationMismatchError


# #
# x

class X(Source):
    # hint
    _url: ClassVar[re.Pattern] = re.compile(r"^https?://(?:www\.)?(?:x|twitter)\.com/(\w+)/(?:article|status)/(\d+)/?(?:\?.*)?$")
    _prefix: ClassVar[dict[str, str]] = {
        "header-one": "## ",
        "header-two": "### ",
        "header-three": "#### ",
        "blockquote": "> ",
        "unordered-list-item": "- ",
        "ordered-list-item": "1. ",
    }
    _mark: ClassVar[dict[str, str]] = {"Bold": "**", "Italic": "*"}

    def match(self, *, input: str) -> bool:
        return self._url.match(input.strip()) is not None

    async def get(self, *, url: str, tweet_id: str | None = None) -> Document:
        return await asyncio.to_thread(self._get, url, tweet_id)

    def _get(self, url: str, tweet_id: str | None) -> Document:
        matched = self._url.match(url.strip())
        if not matched:
            raise SourceInvalidError(target="X 아티클이나 트윗 URL")
        user, given = matched.groups()
        tweet_id = tweet_id or given

        # status
        try:
            status = self._status(user=user, tweet_id=tweet_id)

        except FetchError as exc:
            if exc.status != 404:
                raise
            status = {}
        article = status.get("article") or {}
        if not article:
            tweet_id = self._find_tweet(user=user, article_id=given)
            status = self._status(user=user, tweet_id=tweet_id)
            article = status.get("article") or {}
        if not article:
            raise SourceNotFoundError(target="트윗에 달린 X 아티클", identifier=tweet_id)

        document = Document(
            path=f"document/x/{user}/article/{self._slugify(title=article['title'])}.md",
            content=f"# {article['title']}\n\n" + self.render(article=article),
            url=f"https://x.com/{user}/article/{article['id']}",
            meta={
                "author": f"@{status['author']['screen_name']}",
                "published": article["created_at"][:10],
                "fetched": self._today(),
                "via": f"https://api.fxtwitter.com/{user}/status/{tweet_id}",
            },
        )

        return document

    def _status(self, *, user: str, tweet_id: str) -> dict:
        text = self._read(
            url=f"https://api.fxtwitter.com/{user}/status/{tweet_id}",
            headers={"User-Agent": "personal-lab document mirror"},
            timeout=30,
        )
        return json.loads(text)["tweet"]

    def _find_tweet(self, *, user: str, article_id: str) -> str:
        out = self._grok(
            prompt=(
                f"Using X search, find the tweet (status) id of the post by @{user} that "
                f"links the X Article https://x.com/{user}/article/{article_id} "
                f"(it may appear as https://x.com/i/article/{article_id}). Answer with that tweet id."
            ),
            args=[
                "--json-schema",
                json.dumps({"type": "object", "properties": {"tweet_id": {"type": "string"}}, "required": ["tweet_id"]}),
            ],
        )
        found = (out.get("structuredOutput") or {}).get("tweet_id") or "".join(re.findall(r"\b\d{15,20}\b", out.get("text") or "")[:1])
        if not found:
            raise SourceNotFoundError(target="아티클을 단 트윗", identifier=f"@{user}/{article_id}")

        return found

    @staticmethod
    def _grok(*, prompt: str, args: list[str]) -> dict:
        with tempfile.TemporaryDirectory() as folder:
            prompt_path = Path(folder) / "prompt.md"
            prompt_path.write_text(prompt, encoding="utf-8")
            try:
                done = subprocess.run(
                    ["grok", "--prompt-file", str(prompt_path), "--output-format", "json", "--no-subagents", *args],
                    cwd=folder,
                    capture_output=True,
                    text=True,
                    timeout=1800,
                )

            except (OSError, subprocess.TimeoutExpired) as exc:
                raise ToolError(tool="grok", reason=str(exc))
        if done.returncode != 0:
            raise ToolError(tool="grok", reason=done.stderr.strip()[-500:])

        return json.loads(done.stdout)

    # #
    # render

    def render(self, *, article: dict) -> str:
        content = article["content"]
        entities = {e["key"]: e["value"] for e in content["entityMap"]}
        media = {
            m["media_id"]: m["media_info"].get("original_img_url", "")
            for m in article.get("media_entities") or []
        }
        out, previous = [], None
        for block in content["blocks"]:
            if block["type"] == "atomic":
                text = self._atomic(block=block, entities=entities, media=media)
            elif block["text"].strip():
                text = self._prefix.get(block["type"], "") + self.inline(block=block, entities=entities)
            else:
                continue
            tight = previous == block["type"] and block["type"].endswith("list-item")
            out.append(("\n" if tight else "\n\n") + text)
            previous = block["type"]

        return "".join(out).strip() + "\n"

    def inline(self, *, block: dict, entities: dict) -> str:
        units = block["text"].encode("utf-16-le")
        count = len(units) // 2
        opens, closes = [[] for _ in range(count + 1)], [[] for _ in range(count + 1)]
        for style in block["inlineStyleRanges"]:
            mark = self._mark.get(style["style"], "")
            opens[style["offset"]].append(mark)
            closes[style["offset"] + style["length"]].insert(0, mark)
        for span in block["entityRanges"]:
            entity = entities[str(span["key"])]
            if entity["type"] == "LINK":
                opens[span["offset"]].insert(0, "[")
                closes[span["offset"] + span["length"]].append(f"]({entity['data']['url']})")
        out = bytearray()
        for i in range(count + 1):
            out += "".join(closes[i] + opens[i]).encode("utf-16-le")
            if i < count:
                out += units[2 * i:2 * i + 2]

        return out.decode("utf-16-le")

    @staticmethod
    def _atomic(*, block: dict, entities: dict, media: dict) -> str:
        parts = []
        for span in block["entityRanges"]:
            entity = entities[str(span["key"])]
            if entity["type"] == "MARKDOWN":
                parts.append(entity["data"]["markdown"])
            elif entity["type"] == "DIVIDER":
                parts.append("---")
            elif entity["type"] == "MEDIA":
                caption = entity["data"].get("caption", "")
                for item in entity["data"]["mediaItems"]:
                    parts.append(f"![{caption}]({media.get(item['mediaId'], '')})")
            else:
                parts.append(f"<!-- unconverted block: {entity['type']} -->")

        return "\n\n".join(parts)

    # #
    # verify

    def verify(self, *, source: str, translated: str) -> None:
        original = source.split("\n\n", 1)
        parts = translated.split("\n\n", 1)
        if len(parts) < 2 or parts[0] != original[0]:
            raise TranslationMismatchError(reason="제목 줄이 원문과 다름")
        problem = self.mismatch(source=original[1], translated=parts[1])
        if problem:
            raise TranslationMismatchError(reason=f"블록 구조 {problem}")

    def mismatch(self, *, source: str, translated: str) -> str | None:
        a, b = self._blocks(text=source), self._blocks(text=translated)
        if len(a) != len(b):
            return f"block count {len(a)} != {len(b)}"
        for i, (left, right) in enumerate(zip(a, b)):
            if self._kind(block=left) != self._kind(block=right):
                return f"block {i} kind {self._kind(block=left)} != {self._kind(block=right)}"
        urls = lambda text: re.findall(r"\]\(([^)]*)\)", text)
        if urls(source) != urls(translated):
            return "link or image URLs changed"

        return None

    @staticmethod
    def _blocks(*, text: str) -> list[str]:
        return [
            block for block in re.split(r"\n\s*\n", text.strip()) if block.strip()
        ]

    @staticmethod
    def _kind(*, block: str) -> str:
        for name, prefix in [
            ("heading", "#"), ("quote", ">"), ("image", "!["), ("table", "|"),
            ("ordered", "1. "), ("bullet", "- "), ("comment", "<!--"), ("rule", "---"),
        ]:
            if block.lstrip().startswith(prefix):
                return name

        return "paragraph"


# #
# client

x = X()

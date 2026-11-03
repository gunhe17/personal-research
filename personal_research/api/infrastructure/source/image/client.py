from __future__ import annotations

import asyncio
import base64
import html
import re
from typing import ClassVar
from urllib.parse import urljoin

from personal_research.api.infrastructure.source.common.client import Image, Source
from personal_research.api.infrastructure.source.common.exception import FetchError


# #
# capture

class Capture(Source):
    # hint
    _markdown: ClassVar[re.Pattern] = re.compile(r"""!\[[^\]]*\]\(\s*(<[^>\n]*>|[^)\s]+)(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)""")
    _html: ClassVar[re.Pattern] = re.compile(r"""<img\b[^>]*?\bsrc\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)

    def references(self, *, text: str) -> list[str]:
        found = sorted(
            (start, reference) for start, _, reference in self._spans(text=text)
        )
        return [
            reference for reference in dict.fromkeys(reference for _, reference in found)
            if reference and not reference.startswith("data:")
        ]

    async def capture(self, *, references: list[str], url: str) -> tuple[list[Image], list[str]]:
        fetched = await asyncio.gather(
            *(asyncio.to_thread(self._fetch, reference, url) for reference in references)
        )
        images = [image for image in fetched if image is not None]
        failed = [reference for reference, image in zip(references, fetched) if image is None]

        return images, failed

    def inline(self, *, text: str, images: dict[str, str]) -> str:
        if not images:
            return text
        out, cursor = [], 0
        for start, end, reference in sorted(self._spans(text=text)):
            if reference in images and start >= cursor:
                out.append(text[cursor:start])
                out.append(images[reference])
                cursor = end

        return "".join(out) + text[cursor:]

    def _spans(self, *, text: str) -> list[tuple[int, int, str]]:
        spans = []
        for matched in self._markdown.finditer(text):
            written = matched.group(1)
            if written.startswith("<"):
                spans.append((matched.start(1), matched.end(1), written[1:-1]))
            else:
                spans.append((matched.start(1), matched.end(1), written))
        for matched in self._html.finditer(text):
            group = 1 if matched.group(1) is not None else 2
            spans.append((matched.start(group), matched.end(group), matched.group(group)))

        return spans

    def _fetch(self, reference: str, url: str) -> Image | None:
        source = urljoin(url, html.unescape(reference))
        if not source.startswith(("http://", "https://")):
            return None
        try:
            body, mime = self._download(url=source, timeout=30)

        except FetchError:
            return None
        if not mime.startswith("image/"):
            return None

        return Image(reference=reference, source=source, mime=mime, data=base64.b64encode(body).decode("ascii"))


# #
# client

image = Capture()

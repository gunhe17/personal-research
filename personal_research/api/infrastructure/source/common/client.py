from __future__ import annotations

import mimetypes
import re
import urllib.error
import urllib.request
from abc import ABC
from dataclasses import dataclass, field
from datetime import date

from personal_research.api.infrastructure.source.common.exception import FetchError


# #
# data

@dataclass(frozen=True, kw_only=True)
class Document:
    path: str
    content: str
    url: str
    decoration: str = ""
    meta: dict = field(default_factory=dict)
    language: str = "eng"


@dataclass(frozen=True, kw_only=True)
class Card:
    path: str
    url: str
    meta: dict


@dataclass(frozen=True, kw_only=True)
class Image:
    reference: str
    source: str
    mime: str
    data: str


# #
# source

class Source(ABC):
    def _read(self, *, url: str, headers: dict | None = None, timeout: int = 60) -> str:
        body, _ = self._download(url=url, headers=headers, timeout=timeout)
        return body.decode("utf-8", "replace")

    def _download(self, *, url: str, headers: dict | None = None, timeout: int = 60) -> tuple[bytes, str]:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (personal-research document mirror)",
                **(headers or {}),
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read()
                mime = response.headers.get_content_type() if response.headers.get("Content-Type") else ""

        except urllib.error.HTTPError as exc:
            raise FetchError(url=url, reason=f"HTTP {exc.code}", status=exc.code)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise FetchError(url=url, reason=str(exc))

        return body, mime or mimetypes.guess_type(url)[0] or "application/octet-stream"

    @staticmethod
    def _slugify(*, title: str) -> str:
        slug = re.sub(r"[^\w\s-]", "", title.lower())
        return re.sub(r"[\s_]+", "-", slug).strip("-")[:90]

    @staticmethod
    def _today() -> str:
        return date.today().isoformat()

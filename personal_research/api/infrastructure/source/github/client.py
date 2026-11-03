from __future__ import annotations

import asyncio
import json
import re
from typing import ClassVar

from personal_research.api.infrastructure.source.common.client import Card, Document, Source
from personal_research.api.infrastructure.source.common.exception import FetchError
from personal_research.api.infrastructure.source.common.exception import SourceInvalidError
from personal_research.api.infrastructure.source.common.exception import SourceNotFoundError


# #
# github

class Github(Source):
    # hint
    _url: ClassVar[re.Pattern] = re.compile(r"^https?://github\.com/([^/]+)/([^/#?]+?)(?:\.git)?(?:/(?:blob|tree)/([^/]+)/(.+?))?/?$")

    def match(self, *, input: str) -> bool:
        return self._url.match(input.strip()) is not None

    def document(self, *, input: str) -> bool:
        return bool(self.parse(url=input)[3])

    def parse(self, *, url: str) -> tuple[str, str, str | None, str | None]:
        matched = self._url.match(url.strip())
        if not matched:
            raise SourceInvalidError(target="GitHub 저장소 URL")

        return matched.group(1), matched.group(2), matched.group(3), matched.group(4)

    async def card(self, *, url: str) -> Card:
        return await asyncio.to_thread(self._card, url)

    async def get(self, *, url: str, path: str | None = None) -> Document:
        return await asyncio.to_thread(self._get, url, path)

    def _card(self, url: str) -> Card:
        owner, repository, _, _ = self.parse(url=url)
        details = self._details(owner=owner, repository=repository)
        fields = {
            "description": (details.get("description") or "").strip(),
            "default_branch": details.get("default_branch"),
            "language": details.get("language"),
            "stars": details.get("stargazers_count"),
            "status": "archived" if details.get("archived") else None,
            "updated_upstream": details.get("updated_at"),
            "fetched": self._today(),
            "api_error": details.get("_api_error"),
        }
        card = Card(
            path=f"repository/github/{owner}/{repository}",
            url=f"https://github.com/{owner}/{repository}",
            meta={
                key: value for key, value in fields.items() if value not in (None, "")
            },
        )

        return card

    def _get(self, url: str, path: str | None) -> Document:
        owner, repository, branch, given = self.parse(url=url)
        path = path or given or "README.md"
        branch = branch or self._details(owner=owner, repository=repository).get("default_branch") or "main"
        try:
            text = self._read(url=f"https://raw.githubusercontent.com/{owner}/{repository}/{branch}/{path}", timeout=30)

        except FetchError as exc:
            if exc.status is None:
                raise
            raise SourceNotFoundError(target="GitHub 문서", identifier=f"{owner}/{repository}@{branch}/{path} HTTP {exc.status}")

        document = Document(
            path=f"repository/github/{owner}/{repository}/{path}",
            content=self.rewrite(text=text, owner=owner, repository=repository, branch=branch, path=path),
            url=f"https://github.com/{owner}/{repository}/blob/{branch}/{path}",
            meta={"branch": branch, "fetched": self._today(), "via": "raw.githubusercontent.com"},
        )

        return document

    def _details(self, *, owner: str, repository: str) -> dict:
        try:
            return json.loads(
                self._read(
                    url=f"https://api.github.com/repos/{owner}/{repository}",
                    headers={"User-Agent": "personal-research document mirror", "Accept": "application/vnd.github+json"},
                    timeout=30,
                )
            )

        except FetchError as exc:
            if exc.status == 404:
                raise SourceNotFoundError(target="GitHub 저장소", identifier=f"{owner}/{repository}")
            return {"_api_error": exc.params["reason"]}
        except json.JSONDecodeError as exc:
            return {"_api_error": str(exc)}

    # #
    # rewrite

    def rewrite(self, *, text: str, owner: str, repository: str, branch: str, path: str) -> str:
        raw_base = f"https://raw.githubusercontent.com/{owner}/{repository}/{branch}/"
        blob_base = f"https://github.com/{owner}/{repository}/blob/{branch}/"
        tree_base = f"https://github.com/{owner}/{repository}/tree/{branch}/"
        folder = "/".join(path.split("/")[:-1])

        def relative(target: str) -> bool:
            return not target.startswith(("http://", "https://", "#", "mailto:"))

        def resolve(target: str) -> str:
            target = target[2:] if target.startswith("./") else target
            return f"{folder}/{target}" if folder and not target.startswith("/") else target.lstrip("/")

        def image(m: re.Match) -> str:
            target = raw_base + resolve(m.group(2)) if relative(m.group(2)) else m.group(2)
            return f"![{m.group(1)}]({target})"

        def html_image(m: re.Match) -> str:
            target = raw_base + resolve(m.group(2)) if relative(m.group(2)) else m.group(2)
            return f"{m.group(1)}{target}{m.group(3)}"

        def link(m: re.Match) -> str:
            bang, label, target = m.group(1), m.group(2), m.group(3)
            if bang == "!" or not relative(target):
                return m.group(0)
            base = tree_base if target.rstrip().endswith("/") else blob_base
            return f"{bang}[{label}]({base}{resolve(target)})"

        text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", image, text)
        text = re.sub(r'(<img\b[^>]*\bsrc=")([^"]+)("[^>]*>)', html_image, text)
        text = re.sub(r"(!?)\[([^\]]*)\]\(([^)]+)\)", link, text)

        return text


# #
# client

github = Github()

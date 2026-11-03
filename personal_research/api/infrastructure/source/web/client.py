from __future__ import annotations

import asyncio
import html
import re
from html.parser import HTMLParser
from typing import ClassVar
from urllib.parse import urljoin, urlparse

from personal_research.api.infrastructure.source.common.client import Document, Source
from personal_research.api.infrastructure.source.common.exception import FetchError
from personal_research.api.infrastructure.source.common.exception import SourceNotFoundError


# #
# web

class Web(Source):
    # hint
    _synced: ClassVar[tuple[str, ...]] = (
        "platform.claude.com/",
        "code.claude.com/",
        "ai.google.dev/",
        "docs.poolside.ai/",
        "llama.developer.meta.com/",
        "www.anthropic.com/engineering/",
    )
    _provider: ClassVar[dict[str, str]] = {
        "www.anthropic.com/engineering/": "document/anthropic-engineering",
        "earendil.com/posts/": "document/earendil",
        "openai.com/index/": "document/openai",
        "research.google/blog/": "document/research-google",
    }
    _archived: ClassVar[tuple[str, ...]] = ("openai.com",)
    _decoration: ClassVar[re.Pattern] = re.compile(r"\A(?:> ## Documentation Index\n(?:>.*\n)*|---\n(?s:.*?)\n---\n)\n*")

    def match(self, *, input: str) -> bool:
        return re.match(r"^https?://", input.strip()) is not None

    def synced(self, *, url: str) -> bool:
        return url.split("://", 1)[-1].startswith(self._synced)

    def provider(self, *, url: str) -> str:
        address = url.split("://", 1)[-1]
        for prefix, name in self._provider.items():
            if address.startswith(prefix):
                return name
        host = urlparse(url).netloc.removeprefix("www.")

        return "document/" + host.rsplit(".", 1)[0].replace(".", "-")

    def split(self, *, text: str) -> tuple[str, str]:
        matched = self._decoration.match(text)

        return (matched.group(0), text[matched.end():]) if matched else ("", text)

    async def get(self, *, url: str, relative: str | None = None) -> Document:
        return await asyncio.to_thread(self._get, url, relative)

    def _get(self, url: str, relative: str | None) -> Document:
        # markdown
        markdown = self._optional(url=url if url.endswith(".md") else url.rstrip("/") + ".md")
        if markdown and not markdown.lstrip().startswith("<"):
            decoration, content = self.split(text=markdown)
            name = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1].removesuffix(".md")
            return Document(
                path=relative or f"{self.provider(url=url)}/{name}.md",
                content=content,
                url=url,
                decoration=decoration,
                meta={"fetched": self._today(), "via": "markdown 원문"},
            )

        # html
        archived = urlparse(url).netloc.removeprefix("www.") in self._archived
        page = self._optional(url=f"https://web.archive.org/web/2/{url}" if archived else url)
        if not page:
            raise SourceNotFoundError(target="페이지", identifier=url)
        if archived:
            page = re.sub(r"(?:https?://web\.archive\.org)?/web/\d+[a-z_]*/", "", page)
        converted = self.convert(page=page, url=url)
        if converted is None:
            raise SourceNotFoundError(target="본문 <article> 이나 <main>", identifier=url)
        content, published = converted
        heading = content.splitlines()[0]
        name = (
            self._slugify(title=heading[2:]) if heading.startswith("# ") else "untitled"
        )
        document = Document(
            path=relative or f"{self.provider(url=url)}/{name}.md",
            content=content,
            url=url,
            meta={
                "published": published,
                "fetched": self._today(),
                "via": "web.archive.org 스냅샷 html 변환" if archived else "html 변환",
            },
        )

        return document

    def _optional(self, *, url: str) -> str:
        try:
            return self._read(url=url)

        except FetchError:
            return ""

    def convert(self, *, page: str, url: str) -> tuple[str, str | None] | None:
        matched = re.search(r"<article\b.*?</article>", page, re.S) or re.search(r"<main\b.*</main>", page, re.S)
        if not matched:
            return None

        # absolute
        body = re.sub(
            r'\b(href|src)="([^"]*)"',
            lambda m: f'{m.group(1)}="{m.group(2) if m.group(2).startswith("#") else urljoin(url, m.group(2))}"',
            matched.group(0),
        )
        body = re.sub(
            r'<a\b[^>]*?href="([^"]*)"[^>]*>(.*?)</a>',
            lambda m: f"<a>{m.group(2)}</a>__HREF__{html.escape(m.group(1))}__ENDHREF__",
            body,
            flags=re.S,
        )

        # markdown
        parser = _ArticleToMarkdown()
        parser.feed(body)
        text = parser.result()
        text = re.sub(r"\]\s*__HREF__(.*?)__ENDHREF__", lambda m: f"]({m.group(1)})", text)
        text = text.replace("__HREF__", "(").replace("__ENDHREF__", ")")
        text = re.sub(r"(?<!!)\[\]\([^)]*\)", "", text)

        # title
        title = re.search(r'<meta property="og:title" content="([^"]*)"', page) or re.search(r"<title>([^<]*)</title>", page)
        date = re.search(r'"datePublished":"([^"T"]*)', page)
        header = ""
        if title:
            name = html.unescape(title.group(1))
            header = f"# {name}\n\n"
            text = re.sub(r"(?m)^#\s+" + re.escape(name) + r"[ \t]*$\n+", "", text, count=1)

        return header + text, (date.group(1) if date else None)


# #
# convert

class _ArticleToMarkdown(HTMLParser):
    # hint
    _skip: ClassVar[set[str]] = {
        "button", "svg", "path", "template", "script", "style", "noscript",
        "nav", "header", "footer", "aside", "form", "audio", "video",
    }
    _hidden: ClassVar[re.Pattern] = re.compile(r"\b(sr-only|visually-hidden|screen-reader-text)\b")
    _heading: ClassVar[dict[str, str]] = {"h1": "#", "h2": "##", "h3": "###", "h4": "####", "h5": "#####", "h6": "######"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip_depth = 0
        self.code_lines = None
        self.code_lang = ""
        self.lists = []
        self.emphasis = []
        self.tables = []
        self.cell_start = None

    def result(self) -> str:
        text = "".join(self.out)
        text = re.sub(r"\[\s+", "[", text)
        text = re.sub(r"\s+\]", "]", text)
        text = re.sub(r"[ \t]+\n", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip() + "\n"

    def handle_starttag(self, tag, attrs):
        if self.skip_depth:
            self.skip_depth += 1
            return
        if tag in self._skip:
            self.skip_depth = 1
            return
        attr = dict(attrs)
        if self._hidden.search(attr.get("class") or ""):
            self.skip_depth = 1
            return

        if tag == "pre":
            self.code_lines = []
            self.code_lang = ""
        elif tag == "code":
            if self.code_lines is not None:
                lang = (attr.get("class") or "").strip()
                self.code_lang = "" if lang == "plaintext" else lang
            else:
                self._write("`")
        elif tag in self._heading:
            self._gap(2)
            self._write(self._heading[tag] + " ")
        elif tag == "p":
            self._gap(2)
        elif tag in ("ul", "ol"):
            self._gap(2)
            self.lists.append([0] if tag == "ol" else "ul")
        elif tag == "li":
            self._gap(1)
            depth = max(0, len(self.lists) - 1)
            marker = "- "
            if self.lists and self.lists[-1] != "ul":
                self.lists[-1][0] += 1
                marker = f"{self.lists[-1][0]}. "
            self._write("  " * depth + marker)
        elif tag in ("strong", "b", "em", "i"):
            self.emphasis.append((len(self.out), "**" if tag in ("strong", "b") else "*"))
        elif tag == "a":
            self._write("[")
        elif tag == "blockquote":
            self._gap(2)
            self._write("> ")
        elif tag == "hr":
            self._gap(2)
            self._write("---")
            self._gap(2)
        elif tag == "br":
            self._write("\n")
        elif tag == "img":
            alt = (attr.get("alt") or "").strip()
            src = attr.get("src") or ""
            if alt or src:
                self._gap(2)
                self._write(f"![{alt}]({src})")
        elif tag == "math":
            fence = "$$" if attr.get("display") == "block" else "$"
            latex = (attr.get("alttext") or "").strip()
            if latex:
                self._write(f"{fence}{latex}{fence}")
            self.skip_depth = 1
        elif tag == "figcaption":
            self._gap(2)
        elif tag == "table":
            self.tables.append([])
        elif tag == "tr":
            if self.tables:
                self.tables[-1].append((False, []))
        elif tag in ("th", "td"):
            if self.tables:
                if not self.tables[-1]:
                    self.tables[-1].append((False, []))
                if tag == "th":
                    _, cells = self.tables[-1][-1]
                    self.tables[-1][-1] = (True, cells)
                self.cell_start = len(self.out)

    def handle_endtag(self, tag):
        if self.skip_depth:
            self.skip_depth -= 1
            return

        if tag == "pre":
            body = "".join(self.code_lines or []).strip("\n")
            self.code_lines = None
            self._gap(2)
            self._write(f"```{self.code_lang}\n{body}\n```")
            self._gap(2)
        elif tag == "code":
            if self.code_lines is None:
                self._write("`")
        elif tag in self._heading or tag == "p":
            self._gap(2)
        elif tag in ("ul", "ol"):
            if self.lists:
                self.lists.pop()
            self._gap(2)
        elif tag in ("strong", "b", "em", "i"):
            self._close_emphasis()
        elif tag == "a":
            self._write("]")
        elif tag in ("blockquote", "figcaption"):
            self._gap(2)
        elif tag in ("th", "td"):
            if self.tables and self.cell_start is not None:
                cell = re.sub(r"\s+", " ", self._take(self.cell_start)).strip()
                self.tables[-1][-1][1].append(cell.replace("|", r"\|"))
                self.cell_start = None
        elif tag == "table":
            if self.tables:
                self._close_table()

    def handle_data(self, data):
        if self.skip_depth:
            return
        if self.code_lines is not None:
            self.code_lines.append(data)
            return
        text = re.sub(r"[ \t]*\n[ \t]*", " ", data.replace("\xa0", " "))
        if text.strip() in ("Loading…", "Loading..."):
            return
        if not text.strip():
            if self.out and not "".join(self.out[-1:]).endswith((" ", "\n", "[", "`")):
                self._write(" ")
            return
        self._write(text)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in ("br", "hr", "img"):
            self.handle_endtag(tag)

    def _write(self, text):
        self.out.append(text)

    def _gap(self, count):
        while self.out:
            trimmed = self.out[-1].rstrip("\n\t ")
            if trimmed:
                self.out[-1] = trimmed
                break
            self.out.pop()
        if self.out:
            self._write("\n" * count)

    def _take(self, start):
        text = "".join(self.out[start:])
        del self.out[start:]
        return text

    def _close_emphasis(self):
        if not self.emphasis:
            return
        start, marker = self.emphasis.pop()
        inner = self._take(start)
        core = inner.strip()
        if not core:
            self._write(inner)
            return
        lead = inner[: len(inner) - len(inner.lstrip())]
        trail = inner[len(inner.rstrip()):]
        self._write(f"{lead}{marker}{core}{marker}{trail}")

    def _close_table(self):
        rows = [row for row in self.tables.pop() if row[1]]
        if not rows:
            return
        width = max(len(cells) for _, cells in rows)
        if rows[0][0]:
            header, body = rows[0][1], [cells for _, cells in rows[1:]]
        else:
            header, body = [""] * width, [cells for _, cells in rows]
        pad = lambda cells: cells + [""] * (width - len(cells))
        lines = ["| " + " | ".join(pad(header)) + " |", "|" + "---|" * width]
        lines += ["| " + " | ".join(pad(cells)) + " |" for cells in body]
        self._gap(2)
        self._write("\n".join(lines))
        self._gap(2)


# #
# client

web = Web()

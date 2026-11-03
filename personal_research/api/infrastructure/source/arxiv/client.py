from __future__ import annotations

import asyncio
import base64
import re
import sys
import urllib.parse
from html.parser import HTMLParser
from typing import ClassVar

from personal_research.api.infrastructure.source.common.client import Document, Source
from personal_research.api.infrastructure.source.common.exception import FetchError
from personal_research.api.infrastructure.source.common.exception import SourceInvalidError
from personal_research.api.infrastructure.source.common.exception import TranslationMismatchError


# #
# arxiv

class Arxiv(Source):
    # hint
    _id: ClassVar[re.Pattern] = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?")
    _placeholder: ClassVar[re.Pattern] = re.compile(r"⟦(\d+)⟧")

    def match(self, *, input: str) -> bool:
        text = input.strip()
        return bool(self._id.fullmatch(text)) or "arxiv.org/" in text

    async def get(self, *, id: str) -> Document:
        return await asyncio.to_thread(self._get, id)

    def _get(self, id: str) -> Document:
        matched = self._id.search(id)
        if not matched:
            raise SourceInvalidError(target="arXiv id")
        arxiv = matched.group(1)
        page, title = self._build(page_url=f"https://arxiv.org/html/{arxiv}")
        document = Document(
            path=f"paper/arxiv/{self._slugify(title=title)}.html",
            content=page,
            url=f"https://arxiv.org/abs/{arxiv}",
            meta={"fetched": self._today(), "via": "arXiv html"},
        )

        return document

    def _build(self, *, page_url: str) -> tuple[str, str]:
        html = self._read(url=page_url)

        # style
        sheets = []
        for tag in re.findall(r"<link\b[^>]*>", html):
            if 'rel="stylesheet"' not in tag:
                continue
            href = re.search(r'href="([^"]+)"', tag)
            if not href:
                continue
            target = urllib.parse.urljoin(page_url, href.group(1))
            if "typekit" not in target and "fonts.googleapis" not in target:
                sheets.append(self._inline_css(url=target))
            html = html.replace(tag, "")
        if sheets:
            html = html.replace("</head>", "<style>\n" + "\n".join(sheets) + "\n</style>\n</head>", 1)
        html = re.sub(r"<script\b[^>]*\bsrc=[^>]*>\s*</script>", "", html)

        # image
        embedded = failed = 0
        for src in dict.fromkeys(re.findall(r'<img[^>]+src="([^"]+)"', html)):
            if src.startswith("data:"):
                continue
            try:
                body, mime = self._download(url=urllib.parse.urljoin(page_url, src))
                html = html.replace(f'src="{src}"', f'src="data:{mime};base64,{base64.b64encode(body).decode()}"')
                embedded += 1

            except FetchError as exc:
                failed += 1
                print(f"  이미지 실패 {src}: {exc.message}", file=sys.stderr)

        title = re.search(r"<title>([^<]*)</title>", html)
        print(f"  이미지 {embedded}개 embed, 실패 {failed}개, {len(html) // 1024}KB", file=sys.stderr)

        return html, (title.group(1).strip() if title else "untitled")

    def _inline_css(self, *, url: str, depth: int = 0) -> str:
        if depth > 3:
            return ""
        try:
            text = self._read(url=url)

        except FetchError as exc:
            print(f"  css 실패 {url}: {exc.message}", file=sys.stderr)
            return ""

        return re.sub(
            r'@import\s+"([^"]+)"[^;]*;',
            lambda m: self._inline_css(url=urllib.parse.urljoin(url, m.group(1)), depth=depth + 1),
            text,
        )

    # #
    # segment

    def extract(self, *, body: str) -> list[dict]:
        found = self._segments(body=body)
        words = sum(len(self._placeholder.sub("", s["en"]).split()) for s in found)
        print(f"  세그먼트 {len(found)}개, 약 {words} 단어", file=sys.stderr)

        return [
            {"en": s["en"], "ko": ""} for s in found
        ]

    def inject(self, *, body: str, segments: list[dict]) -> str:
        found = self._segments(body=body)
        if len(segments) != len(found):
            raise TranslationMismatchError(reason=f"세그먼트 수 번역 {len(segments)}개, 원문 {len(found)}개")
        source = body
        done = skipped = 0
        for index in reversed(range(len(found))):
            segment, translated = found[index], segments[index]
            korean = (translated.get("ko") or "").strip()
            if not korean:
                skipped += 1
                continue
            if translated.get("en", segment["en"]) != segment["en"]:
                print(f"  건너뜀 #{index}: 번역본의 en 이 원문과 다름", file=sys.stderr)
                skipped += 1
                continue
            want, got = set(self._placeholder.findall(segment["en"])), set(self._placeholder.findall(korean))
            if want != got:
                print(f"  건너뜀 #{index}: 자리표시자 {sorted(want)} vs {sorted(got)}", file=sys.stderr)
                skipped += 1
                continue
            original = source[segment["start"]:segment["end"]]
            restore = lambda text, parts=segment["parts"]: self._placeholder.sub(lambda m: parts[int(m.group(1))], text)
            if original.strip() != restore(segment["en"]):
                print(f"  건너뜀 #{index}: 원문이 어긋남", file=sys.stderr)
                skipped += 1
                continue
            lead = original[: len(original) - len(original.lstrip())]
            trail = original[len(original.rstrip()):]
            source = source[: segment["start"]] + lead + restore(korean) + trail + source[segment["end"]:]
            done += 1
        print(f"  번역 반영 {done}개, 미반영 {skipped}개, {len(source) // 1024}KB", file=sys.stderr)

        return source

    def _segments(self, *, body: str) -> list[dict]:
        parser = _BlockCollector(body)
        parser.feed(body)
        parser.flush()

        return parser.segments


# #
# collect

class _BlockCollector(HTMLParser):
    # hint
    _block: ClassVar[set[str]] = {
        "p", "div", "section", "article", "li", "ul", "ol", "table", "tr", "td", "th",
        "h1", "h2", "h3", "h4", "h5", "h6", "figure", "figcaption", "blockquote", "dt", "dd",
        "header", "footer", "nav", "br",
    }
    _opaque: ClassVar[set[str]] = {"cite", "math", "code", "pre", "a", "script", "style"}
    _skip_class: ClassVar[re.Pattern] = re.compile(r"ltx_bibliography|ltx_bibitem|ltx_tag|ltx_creator|ltx_personname")
    _body_class: ClassVar[str] = "ltx_document"
    _placeholder: ClassVar[re.Pattern] = re.compile(r"⟦(\d+)⟧")
    _letter: ClassVar[re.Pattern] = re.compile(r"[A-Za-z]")

    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.cursor = 0
        self.stack = []
        self.classes = []
        self.in_body = False
        self.opaque_depth = 0
        self.segments = []
        self._reset_block()

    def flush(self):
        text = self._placeholder.sub("", self.template).strip()
        skip = any(self._skip_class.search(c) for c in self.classes)
        if (
            self.in_body
            and not skip
            and self.start is not None
            and len(self._letter.findall(text)) >= 2
            and not re.fullmatch(r"[A-Za-z]?[\d.\s]+", text)
        ):
            self.segments.append(
                {
                    "id": len(self.segments),
                    "start": self.start,
                    "end": self.end,
                    "en": self.template.strip(),
                    "parts": self.parts,
                    "ko": "",
                }
            )
        self._reset_block()

    def handle_starttag(self, tag, attrs):
        raw = self.get_starttag_text()
        klass = dict(attrs).get("class") or ""
        if self._body_class in klass:
            self.in_body = True
        if tag in self._opaque:
            self.opaque_depth += 1
            self._add_part(raw) if self.opaque_depth == 1 else self._absorb(raw)
        elif tag in self._block and not self.opaque_depth:
            self.flush()
            self._consume(raw)
        else:
            self._add_part(raw)
        self.stack.append(tag)
        self.classes.append(klass)

    def handle_endtag(self, tag):
        raw = self._closing_raw(tag)
        if tag in self._opaque and self.opaque_depth:
            self.opaque_depth -= 1
            self._absorb(raw)
        elif tag in self._block and not self.opaque_depth:
            self.flush()
            self._consume(raw)
        else:
            self._add_part(raw)
        if tag in self.stack:
            while self.stack and self.stack.pop() != tag:
                self.classes.pop()
            if self.classes:
                self.classes.pop()

    def handle_startendtag(self, tag, attrs):
        self._add_part(self.get_starttag_text())

    def handle_data(self, data):
        self._add_text(data)

    def handle_entityref(self, name):
        self._add_text(f"&{name};")

    def handle_charref(self, name):
        self._add_text(f"&#{name};")

    def _reset_block(self):
        self.template = ""
        self.parts = []
        self.start = None
        self.end = None

    def _consume(self, raw):
        where = self.source.find(raw, self.cursor)
        if where < 0:
            return None
        self.cursor = where + len(raw)
        return where, self.cursor

    def _closing_raw(self, tag):
        where = self.source.find("</", self.cursor)
        if where < 0:
            return f"</{tag}>"
        return self.source[where: self.source.index(">", where) + 1]

    def _add_text(self, raw):
        span = self._consume(raw)
        if not span:
            return
        if self.opaque_depth and self.parts:
            self.parts[-1] += raw
        else:
            if self.start is None:
                self.start = span[0]
            self.template += raw
        self.end = span[1]

    def _add_part(self, raw):
        span = self._consume(raw)
        if not span:
            return
        if self.opaque_depth > 1 and self.parts:
            self.parts[-1] += raw
        elif self.start is None:
            return
        else:
            self.template += f"⟦{len(self.parts)}⟧"
            self.parts.append(raw)
        self.end = span[1]

    def _absorb(self, raw):
        span = self._consume(raw)
        if span and self.parts:
            self.parts[-1] += raw
            self.end = span[1]


# #
# client

arxiv = Arxiv()

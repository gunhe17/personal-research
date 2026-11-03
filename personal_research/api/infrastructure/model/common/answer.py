from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from personal_research.api.infrastructure.model.common.exception import AnswerInvalidError


# #
# answer

@dataclass(frozen=True, kw_only=True)
class Answer:
    rich: dict
    sources: list[str]
    session: dict | None


def parse(*, answer: dict, session: dict | None) -> Answer:
    # validate
    blocks = answer.get("blocks")
    if not isinstance(blocks, list) or not 0 < len(blocks) <= 120 or not all(isinstance(b, dict) for b in blocks):
        raise AnswerInvalidError(reason="설명 블록 수가 올바르지 않습니다")
    if sum(len(b.get("text") or "") for b in blocks) > 40_000:
        raise AnswerInvalidError(reason="답변이 너무 깁니다")
    for block in blocks:
        if block.get("kind") == "playground" and not _supported(config=block.get("playground")):
            raise AnswerInvalidError(reason="그래프 설정이 지원 범위를 벗어났습니다")
        if block.get("kind") == "visual" and not _drawable(visual=block.get("visual")):
            raise AnswerInvalidError(reason="그림 설정이 지원 범위를 벗어났습니다")

    # split
    sources = answer.get("sources") if isinstance(answer.get("sources"), list) else []
    parsed = Answer(
        rich={k: v for k, v in answer.items() if k != "sources"},
        sources=list(
            dict.fromkeys(p for p in sources if isinstance(p, str))
        ),
        session=session,
    )

    return parsed


def prompt(*, context: dict) -> str:
    return (
        instruction()
        + "\n학습 맥락과 현재 사용자 메시지:\n"
        + json.dumps(context, ensure_ascii=False)
    )


@cache
def schema() -> dict:
    return json.loads(
        Path(
            __file__
        )
        .with_name("schema.json")
        .read_text(encoding="utf-8")
    )


@cache
def instruction() -> str:
    return (
        Path(
            __file__
        )
        .with_name("instruction.txt")
        .read_text(encoding="utf-8")
    )


# #
# check

def _supported(*, config) -> bool:
    if not isinstance(config, dict):
        return False
    numbers = [config.get(k) for k in ("x", "y", "w", "h", "learning_rate")]
    if not all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) for n in numbers):
        return False
    x, y, w, h, rate = numbers

    return 0.1 <= abs(x) <= 10 and abs(y) <= 100 and abs(w) <= 10 and 0.001 <= abs(h) <= 1 and 0.001 <= rate <= 0.3


def _drawable(*, visual) -> bool:
    options = schema()["properties"]["blocks"]["items"]["properties"]["visual"]["anyOf"]
    if not _fits(value=visual, schema={"anyOf": options[1:]}) or len(json.dumps(visual, ensure_ascii=False)) > 20_000:
        return False
    sizes = {
        "heatmap": {"rows": 12, "columns": 12},
        "scatter": {"points": 60},
        "plot": {"functions": 6, "series": 6, "points": 30, "marks": 10},
        "bar": {"bars": 30},
        "vectors": {"vectors": 12},
        "table": {"columns": 8, "rows": 30},
        "graph": {"nodes": 30, "edges": 60},
        "tokens": {"items": 80},
    }
    kind = visual["type"]
    if any(len(visual[field]) > size for field, size in sizes[kind].items()):
        return False
    if kind == "heatmap":
        return 0 < len(visual["rows"]) == len(visual["values"]) and len(visual["columns"]) > 0 and all(len(row) == len(visual["columns"]) for row in visual["values"])
    if kind == "scatter":
        return 0 < len(visual["points"]) and len({p["group"] for p in visual["points"]}) <= 6
    if kind == "plot":
        ranges = [r for r in (visual["x_range"], visual["y_range"]) if r]
        return (
            0 < len(visual["functions"]) + len(visual["series"]) <= 6
            and all(r["min"] < r["max"] for r in ranges)
            and all(re.fullmatch(r"[0-9a-zA-Z_+\-*/^()., ]{1,160}", f["expression"]) for f in visual["functions"])
            and all(0 < len(line["points"]) <= 500 for line in visual["series"])
        )
    if kind == "table":
        return 0 < len(visual["columns"]) and 0 < len(visual["rows"]) and all(len(row) <= len(visual["columns"]) for row in visual["rows"])
    if kind == "graph":
        ids = [n["id"] for n in visual["nodes"]]
        return 0 < len(ids) == len(set(ids)) and len({n["group"] for n in visual["nodes"]}) <= 6 and all(e["from"] in ids and e["to"] in ids for e in visual["edges"])

    return all(len(visual[field]) > 0 for field in sizes[kind])


def _fits(*, value, schema: dict) -> bool:
    if "anyOf" in schema:
        return any(_fits(value=value, schema=option) for option in schema["anyOf"])
    kind = schema["type"]
    if kind == "null":
        return value is None
    if kind == "string":
        return isinstance(value, str) and value in schema.get("enum", [value])
    if kind == "boolean":
        return isinstance(value, bool)
    if kind in ("integer", "number"):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and (kind == "number" or isinstance(value, int))
    if kind == "array":
        return isinstance(value, list) and all(_fits(value=item, schema=schema["items"]) for item in value)

    return isinstance(value, dict) and set(value) == set(schema["required"]) and all(_fits(value=value[key], schema=schema["properties"][key]) for key in schema["required"])

from __future__ import annotations

import asyncio
import json

import pytest

from personal_research.api.infrastructure.agent.cli.client import agent
from personal_research.api.infrastructure.model.claude.client import claude
from personal_research.api.infrastructure.model.codex.client import codex
from personal_research.api.infrastructure.model.common.answer import parse
from personal_research.api.infrastructure.model.common.client import research
from personal_research.api.infrastructure.model.common.exception import AnswerInvalidError
from personal_research.api.infrastructure.model.common.exception import UnavailableError
from personal_research.api.infrastructure.model.grok.client import grok


GOOD = {"x": 2, "y": 6, "w": 2, "h": 0.1, "learning_rate": 0.05}
ANSWER = {
    "title": "t",
    "blocks": [{"kind": "paragraph", "text": "a", "playground": None, "visual": None}],
    "follow_up": "f",
    "learning_note": "n",
    "sources": ["eng/a.md", "eng/a.md", 3, "b.md"],
}
HEATMAP = {"type": "heatmap", "rows": ["a", "b"], "columns": ["a", "b"], "values": [[0.6, 0.4], [0.1, 0.9]]}
PLOT = {"type": "plot", "x_label": "", "y_label": "", "x_range": {"min": -4, "max": 4}, "y_range": None, "functions": [{"expression": "1/(1+exp(-x))", "label": "sigmoid"}], "series": [], "points": [], "marks": []}
GRAPH = {"type": "graph", "direction": "right", "nodes": [{"id": "a", "label": "입력", "group": ""}, {"id": "b", "label": "출력", "group": ""}], "edges": [{"from": "a", "to": "b", "label": ""}]}


@pytest.fixture(autouse=True)
def environment(monkeypatch):
    monkeypatch.setenv("APP_ENV", "develop")
    monkeypatch.setenv("DEVELOP_CODEX_BIN", "codex")


def visual(value: dict) -> dict:
    return {**ANSWER, "blocks": [{"kind": "visual", "text": "", "playground": None, "visual": value}]}


# #
# answer

def test_parse_splits_sources():
    parsed = parse(answer=dict(ANSWER), session=None)
    assert parsed.sources == ["eng/a.md", "b.md"] and "sources" not in parsed.rich and parsed.rich["title"] == "t"


def test_parse_accepts_drawable_visuals():
    for value in (
        HEATMAP,
        PLOT,
        GRAPH,
        {"type": "scatter", "x_label": "", "y_label": "", "points": [{"x": 1, "y": 2, "label": "사과", "group": "과일"}]},
        {"type": "tokens", "items": [{"text": "나는", "id": 41325, "highlight": False}, {"text": " 배", "id": None, "highlight": True}]},
        {"type": "bar", "x_label": "", "y_label": "", "bars": [{"label": "a", "value": 0.3, "highlight": True}]},
        {"type": "vectors", "vectors": [{"x": 1, "y": 2, "from_x": 0, "from_y": 0, "label": "v"}]},
        {"type": "table", "columns": ["a", "b"], "rows": [["$x^2$", "1"]]},
    ):
        parse(answer=visual(value), session=None)


def test_parse_rejects_broken_answers():
    for broken in (
        {**ANSWER, "blocks": []},
        {**ANSWER, "blocks": ["x"]},
        {**ANSWER, "blocks": [{"kind": "playground", "text": "", "playground": {**GOOD, "w": 11}}]},
        {**ANSWER, "blocks": [{"kind": "playground", "text": "", "playground": {**GOOD, "x": True}}]},
        visual({**HEATMAP, "rows": []}),
        visual({**HEATMAP, "values": [[0.6, 0.4], [0.1]]}),
        visual({"type": "html"}),
        visual({**PLOT, "functions": [{"expression": "alert('x')", "label": ""}]}),
        visual({**PLOT, "x_range": {"min": 2, "max": 1}}),
        visual({**GRAPH, "edges": [{"from": "a", "to": "z", "label": ""}]}),
    ):
        with pytest.raises(AnswerInvalidError):
            parse(answer=broken, session=None)


# #
# research

def test_research_points_at_agent_mcp():
    found = research(api_url="http://api:8765", token="t")
    assert found[0].endswith("personal_research/agent/bin/mcp.py") and found[1:] == ["http://api:8765", "t"]


def test_session_missing():
    assert UnavailableError(runner="Claude", operation="답변", exit_code=1, detail="No conversation found with session ID: x").session_missing
    assert not UnavailableError(runner="Claude", operation="답변", exit_code=1, detail="Invalid API key").session_missing


# #
# runners

class Recorder:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.commands = []

    async def __call__(self, *, command: list[str], request: str) -> tuple[int, str, str]:
        self.commands.append(command)
        reply = self.replies.pop(0)
        return reply(command) if callable(reply) else reply


def run(model, *, call, session: dict, tmp_path):
    return asyncio.run(
        model.answer(
            request="질문",
            model="m",
            session=session,
            workspace=tmp_path,
            corpus=tmp_path,
            research=["mcp.py", "http://api", "t"],
            call=call,
        )
    )


def test_codex_resumes_then_starts_fresh(tmp_path):
    def wrote(command):
        (tmp_path / "answer.json").write_text(json.dumps(ANSWER))
        return 0, '{"type":"thread.started","thread_id":"th2"}\nnoise\n', ""

    call = Recorder((1, '{"type":"error","message":"thread not found"}\n', ""), wrote)
    answered = run(codex, call=call, session={"thread_id": "th1"}, tmp_path=tmp_path)
    assert call.commands[0][-3:] == ["resume", "th1", "-"] and "resume" not in call.commands[1]
    assert answered.session == {"thread_id": "th2", "model": "m"} and answered.sources == ["eng/a.md", "b.md"]
    assert 'mcp_servers.research.args=["mcp.py", "http://api", "t"]' in call.commands[1]


def test_codex_failure_reports_last_error(tmp_path):
    call = Recorder((2, '{"type":"error","message":"boom"}\n', "stderr"))
    with pytest.raises(UnavailableError) as raised:
        run(codex, call=call, session={}, tmp_path=tmp_path)
    assert "boom" in raised.value.message and "exit: 2" in raised.value.message


def test_claude_resumes_and_remembers_new_session(tmp_path):
    reply = json.dumps({"session_id": "s1", "structured_output": ANSWER})
    call = Recorder((0, reply, ""))
    assert run(claude, call=call, session={}, tmp_path=tmp_path).session == {"session_id": "s1", "model": "m"}
    call = Recorder((1, json.dumps({"is_error": True, "result": "No conversation found with session ID: s0"}), ""), (0, reply, ""))
    answered = run(claude, call=call, session={"session_id": "s0"}, tmp_path=tmp_path)
    assert call.commands[0][-2:] == ["--resume", "s0"] and "--resume" not in call.commands[1] and answered.session["session_id"] == "s1"
    with pytest.raises(UnavailableError):
        run(claude, call=Recorder((1, "", "Invalid API key")), session={}, tmp_path=tmp_path)


def test_grok_researches_then_answers(tmp_path):
    call = Recorder((0, json.dumps({"sessionId": "g1", "text": "ok"}), ""), (0, json.dumps({"structuredOutput": ANSWER}), ""))
    answered = run(grok, call=call, session={}, tmp_path=tmp_path)
    assert "-r" not in call.commands[0] and call.commands[1][-2:] == ["-r", "g1"] and ("--trust" in call.commands[0]) == agent.remote
    assert answered.session == {"session_id": "g1", "model": "m"}
    assert (tmp_path / "research.txt").read_text().startswith("질문\n\n") and "mcp.py" in (tmp_path / ".grok" / "config.toml").read_text()
    with pytest.raises(UnavailableError) as raised:
        run(grok, call=Recorder((1, "", "denied")), session={}, tmp_path=tmp_path)
    assert "조사" in raised.value.message

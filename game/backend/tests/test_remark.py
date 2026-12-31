"""하루 끝의 형사 한마디 (app/remark.py): 하루에 한 번만 부르고, 아는 것만 넘기고, 안 되면 정해 둔 말로 잇는다. 진짜 AI 는 부르지 않는다"""
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from app import days, npc_agent, rules
from app.content import load_content
from app.lang import tr
from app.llm import DEFAULT_MODEL, ClaudeLLM, LLMError, MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from tests.test_api import finish_day
from app.state import Store

REAL = load_content()
SET = {k: tr(f"remark.{k}") for k in ("good", "stuck", "low")}


class Writer(MockLLM):
    """형사의 한마디를 쓰는 가짜 AI"""
    name = "claude"
    model = DEFAULT_MODEL

    def __init__(self, line="커피 두 잔을 비웠다. 말들이 겉돈다.", then=None):
        self.line, self.then, self.got = line, then, []

    def say(self, system, prompt, wait):
        self.got.append((system, prompt, wait))
        if self.then:
            self.then()
        if isinstance(self.line, Exception):
            raise self.line
        return self.line


@pytest.fixture
def night(tmp_path):
    """첫날 꼭 할 것을 하고, 대표를 심문한 밤"""
    def make(llm, lives=None, **kw):
        store = Store(tmp_path / "r.db")
        c = TestClient(create_app(store=store, memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=MockLLM()))
        sid = c.post("/api/new").json()["sid"]
        finish_day(c, sid)
        c.post("/api/interrogate", json={"sid": sid, "npc": "boss"})
        c.post("/api/talk", json={"sid": sid, "npc": "boss", "choice": "victim", "room": "interrogation"})
        c.post("/api/interrogate/end", json={"sid": sid})
        s = store.load(sid)
        s.lives = lives or s.lives
        s.flags |= kw
        store.save(s)
        c = TestClient(create_app(store=store, memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=llm), headers={})
        return NS(c=c, sid=sid, store=store, ask=lambda **h: c.post("/api/remark", json={"sid": sid}, headers=h).json()["text"])
    return make


def test_written_once_and_kept(night):
    ai = Writer()
    g = night(ai)
    assert g.ask() == g.ask() == ai.line and len(ai.got) == 1
    assert g.store.load(g.sid).flags["ai_calls"] == 1 and g.store.load(g.sid).flags["remark"] == {"1": ai.line}


def test_only_what_the_player_knows_is_handed_over(night):
    ai = Writer()
    g = night(ai)
    g.ask()
    system, brief, _ = ai.got[0]
    s = g.store.load(g.sid)
    now = days.at(REAL, s)
    for c in s.clues:
        assert now.clues[c]["name"] in brief
    assert all(t.text in brief for t in s.testimonies) and all(h["text"] in brief for h in s.npc["boss"].history) and "5칸" in brief
    for c in set(REAL.clues) - set(s.clues):
        assert REAL.clues[c]["text"] not in brief
    for n in now.characters:
        for f in rules.hidden_facts(now, s, n):
            assert f["text"] not in brief
    for word in ("boss_home", "lie_id", "culprit", "K12", "진범", *(m["hint"] for m in REAL.days["day1"]["must"])):
        assert word not in system + brief
    assert "그중 거짓말로 밝혀진 말\n-\n" in brief             # 거짓말인지 아닌지는 깨뜨린 것만 안다


@pytest.mark.parametrize("bad", [LLMError("network: x"), LLMError("refusal"), "", "가" * 200])
def test_a_set_line_when_the_ai_cannot(night, bad):
    ai = Writer(bad)
    g = night(ai)
    assert g.ask() == g.ask() == SET["stuck"] and len(ai.got) == 1      # 안 됐어도 다시 부르지 않는다


def test_a_leaked_secret_is_thrown_away(night):
    g = night(Writer())
    s = g.store.load(g.sid)
    word = next(k for n in REAL.characters for f in rules.hidden_facts(REAL, s, n) for k in f.get("keywords", []) if len(k) > 2)
    assert night(Writer(f"역시 {word}.")).ask() == SET["stuck"]


def test_off_or_used_up(night):
    assert night(MockLLM()).ask() == SET["stuck"]
    ai = Writer()
    assert night(ai, ai_calls=npc_agent.GAME_CALLS).ask() == SET["stuck"] and not ai.got


def test_set_lines_follow_the_day(night):
    assert night(MockLLM(), xbroken={"guard": ["guard_all"]}).ask() == SET["good"]
    assert night(MockLLM(), lives=1).ask() == SET["low"]
    assert night(MockLLM()).ask(**{"X-Lang": "en"}) == tr("remark.stuck", "en")


def test_moving_on_while_the_ai_is_slow(night):
    """답을 기다리는 동안 다음 날로 넘어가도 그 판을 옛것으로 덮지 않는다"""
    ai = Writer(then=lambda: g.c.post("/api/next", json={"sid": g.sid}))
    g = night(ai)
    g.ask()
    s = g.store.load(g.sid)
    assert s.beat == "d2_call" and s.day == 2 and s.flags["remark"]["1"] == ai.line


def test_only_at_night(night):
    g = night(Writer())
    sid = g.c.post("/api/new").json()["sid"]
    assert g.c.post("/api/remark", json={"sid": sid}).status_code == 409


def test_the_real_call_is_haiku_and_short(monkeypatch):
    """바깥으로 보내는 모양만 본다. 보내지는 않는다"""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    llm, got = ClaudeLLM("claude-opus-5-5"), {}
    llm.client = NS(beta=NS(messages=NS(create=lambda **kw: got.update(kw) or NS(stop_reason="end_turn", content=[NS(type="thinking"), NS(type="text", text=" 한마디. ")]))))
    assert llm.say("규칙", "기록", 6) == "한마디."
    assert got["model"] == "claude-haiku-5-5" and got["timeout"] == 3 and "fallbacks" not in got and got["messages"] == [{"role": "user", "content": "기록"}]


def test_a_late_line_is_not_a_lost_connection(night):
    """한마디가 늦었다고 AI 가 끊겼다고 알리지 않는다. 정말 닿지 못했을 때만 알린다"""
    from app.llm import Health, Slow
    from app.remark import written
    g = night(Writer())
    for bad, state in ((Slow("network: timed out"), "ready"), (LLMError("network: x"), "lost")):
        h = Health(Writer(bad))
        written(REAL, g.store.load(g.sid), Writer(bad), h)
        assert h.state == state

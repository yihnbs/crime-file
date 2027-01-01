"""공개 게임의 하루 AI 제한 (app/limit.py)"""
from collections import Counter

import pytest

from app import limit
from app.llm import ClaudeLLM, LLMError


@pytest.fixture
def game(monkeypatch):
    """me[0] 이 지금 노는 사람. sent 는 진짜로 나간 부름"""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setattr(limit, "ONE", 2)
    monkeypatch.setattr(limit, "ALL", 3)
    sent, n, me = [], Counter(), ["a"]
    monkeypatch.setattr(ClaudeLLM, "_call", lambda self, send, model=None, **kw: sent.append(me[0]))

    def spend(owner):
        n[owner] += 1
        return n[owner]
    return limit.LimitedLLM(spend, lambda: me[0]), me, sent


def test_one_person_and_everyone_have_a_daily_cap(game):
    llm, me, sent = game
    llm._call(None), llm._call(None)
    with pytest.raises(LLMError, match="limit"):
        llm._call(None)
    assert sent == ["a", "a"]
    me[0] = "b"                                  # a 의 막힌 부름은 모두의 수에 안 들어가서 세 번째까지 된다
    llm._call(None)
    with pytest.raises(LLMError, match="limit"):
        llm._call(None)
    assert sent == ["a", "a", "b"]


def test_it_does_not_call_when_it_cannot_count(game):
    llm, _, sent = game

    def broken(owner):
        raise OSError("db")
    llm.spend = broken
    with pytest.raises(LLMError, match="limit"):
        llm._call(None)
    assert not sent


def test_running_out_shows_only_to_that_person(game):
    llm, me, _ = game
    h = llm.health(llm)
    h.ok()
    me[0] = "b"
    h.lost(LLMError("limit"))
    assert h.public()["state"] == "lost" and h.public()["why"]
    me[0] = "a"
    assert h.on and h.public()["state"] == "on"

from dataclasses import replace

import pytest

from app import rules
from app.content import load_content
from app.state import new_state


@pytest.fixture
def c():
    return load_content()


@pytest.fixture
def s(c):
    st = new_state(c)
    st.phase = "day"
    return st


def test_action_rejected_when_no_ap(c, s):
    s.ap = 0
    before = s.model_dump()
    with pytest.raises(rules.NoAP):
        rules.investigate(s, c, "trophy")
    assert s.model_dump() == before


def test_investigate_costs_one_and_gives_clue(c, s):
    out = rules.investigate(s, c, "trophy")
    assert out["clue"] == "W1" and s.ap == 5 and "W1" in s.clues


def test_locked_phone_is_free_and_gives_nothing(c, s):
    out = rules.investigate(s, c, "phone")            # 1일차에는 잠금 화면만 보인다
    assert out["clue"] is None and out["cost"] == 0 and s.ap == 6 and s.clues == ["CALL"]


def test_clue_added_once(c, s):
    assert rules.add_clue(s, "K1") is True
    assert rules.add_clue(s, "K1") is False
    assert s.clues.count("K1") == 1


def test_present_parking_contradicts_boss_home(c):
    r = rules.check_present(c, "boss", "boss_home", "P1")
    assert r == {"contradiction": True, "lie_id": "boss_home", "reveals_fact": "boss_hangang"}


def test_present_wrong_evidence_is_not_contradiction(c):
    r = rules.check_present(c, "boss", "boss_home", "W1")
    assert r["contradiction"] is False
    r = rules.check_present(c, "boss", None, "P1")
    assert r["contradiction"] is False


def test_allowed_facts_respects_trust(c, s):
    ids = {f["id"] for f in rules.allowed_facts(c, s, "sunja")}
    assert "sunja_found" in ids and "sunja_heard" not in ids
    s.npc["sunja"].trust = 50
    ids = {f["id"] for f in rules.allowed_facts(c, s, "sunja")}
    assert "sunja_heard" in ids
    assert all(not f.get("secret") for f in rules.allowed_facts(c, s, "sua"))


def test_after_contradiction_fact_unlocks(c, s):
    assert "boss_hangang" not in {f["id"] for f in rules.allowed_facts(c, s, "boss")}
    s.npc["boss"].contradicted.append("boss_home")
    assert "boss_hangang" in {f["id"] for f in rules.allowed_facts(c, s, "boss")}


def test_lie_with_when_stays_hidden_until_its_time(c, s):
    assert rules.active_lie(c, s, "boss", "last_night")["id"] == "boss_home"
    only_second = replace(c, characters={**c.characters, "boss": {**c.characters["boss"], "lies": [c.lie("boss", "boss_out")]}})
    assert rules.active_lie(only_second, s, "boss", "last_night") is None
    r = rules.check_present(c, "boss", "boss_out", "T1", s)
    assert r["contradiction"] is False                 # ①이 안 깨졌으면 ②는 아직 없는 말이다
    s.npc["boss"].contradicted.append("boss_home")
    assert rules.active_lie(c, s, "boss", "last_night")["id"] == "boss_out"
    r = rules.check_present(c, "boss", "boss_out", "T1", s)
    assert r == {"contradiction": True, "lie_id": "boss_out", "reveals_fact": "boss_car"}
    s.npc["boss"].contradicted.append("boss_out")
    assert rules.active_lie(c, s, "boss", "last_night") is None


def test_autopsy_after_boss_contradiction(c, s):
    assert rules.maybe_end_day(s) is None
    s.flags["boss_contradicted"] = True
    ev = rules.maybe_end_day(s)
    assert ev == {"type": "autopsy"} and {"K2", "T1"} <= set(s.clues) and s.phase == "evening"
    assert rules.maybe_end_day(s) is None  # 한 번만


def test_autopsy_when_ap_runs_out(c, s):
    s.ap = 0
    assert rules.maybe_end_day(s) == {"type": "autopsy"}

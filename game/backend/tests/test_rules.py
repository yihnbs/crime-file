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


def test_looking_costs_nothing(c, s):
    for o in ("trophy", "diary", "l_trash", "g_pos"):
        rules.investigate(s, c, o)
    assert s.clues == ["CALL", "W1", "T4", "L1", "G1"] and s.lives == 5


def test_only_one_thing_when_it_says_once(c, s):
    s.flags["once"] = ""
    rules.investigate(s, c, "clock")                  # 증거가 안 나오는 소품은 세지 않는다
    assert rules.investigate(s, c, "trophy")["clue"] == "W1"
    before = s.model_dump()
    with pytest.raises(rules.Spent):
        rules.investigate(s, c, "diary")
    with pytest.raises(rules.Spent):
        rules.once(s, "t:sua")
    assert s.model_dump() == before
    rules.once(s, "o:trophy")                         # 하던 것은 이어서 해도 된다


def test_locked_phone_gives_nothing(c, s):
    out = rules.investigate(s, c, "phone")            # 1일차에는 잠금 화면만 보인다
    assert out["clue"] is None and s.clues == ["CALL"]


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


def test_day_one_can_end_after_the_boss_breaks(c, s):
    assert not rules.day1_ready(s)
    s.flags["boss_contradicted"] = True
    assert rules.day1_ready(s) and s.phase == "day"   # 끝내도 될 뿐, 저절로 끝나지 않는다
    rules.end_day(s)
    assert {"K2", "T1"} <= set(s.clues) and s.phase == "evening" and not rules.day1_ready(s)


def test_day_one_can_end_after_enough_things(c, s):
    for i in range(rules.ENOUGH):
        assert not rules.day1_ready(s)
        rules.do(s, f"o:{i}")
        rules.do(s, f"o:{i}")                         # 같은 일을 또 해도 하나다
    assert rules.day1_ready(s)


def test_old_saves_count_what_was_already_done(c, s):
    s.flags |= {"looked_day": {"body": 1, "phone": 1}, "asked": {"sua": ["victim"]}}
    assert len(rules.did(s)) == 3
    rules.do(s, "t:sua:victim")
    assert len(rules.did(s)) == 3

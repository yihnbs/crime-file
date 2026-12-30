from app.content import load_content
from app.state import GameState, Store, new_state


def test_new_state_defaults():
    s = new_state(load_content())
    assert s.lives == 5 and s.day == 1 and s.phase == "opening"
    assert s.searches_left == 10
    assert s.npc["sua"].trust == 55 and s.npc["boss"].trust == 40 and s.npc["sunja"].trust == 30
    assert not hasattr(s, "ap")
    assert "CALL" in s.clues  # 오프닝 통화는 처음부터 수첩에 있다


def test_state_roundtrip(tmp_path):
    store = Store(tmp_path / "g.db")
    s = new_state(load_content())
    s.clues.append("K1")
    s.npc["sua"].trust = 70
    store.save(s)
    back = store.load(s.sid)
    assert back.model_dump() == s.model_dump()
    assert store.load("nope") is None


def test_a_save_from_the_days_of_action_points_still_opens(tmp_path):
    """행동력이 있던 때의 저장: 모르는 칸은 버리고, 없는 칸은 처음 값으로 채운다"""
    old = {**new_state(load_content()).model_dump(mode="json"), "ap": 1, "phase": "day", "talk_session": {"npc": "sua", "left": 2}}
    for k in ("lives", "dawn", "check"):
        del old[k]
    s = GameState.model_validate(old)
    assert s.lives == 5 and s.dawn is None and s.talk_session["npc"] == "sua"

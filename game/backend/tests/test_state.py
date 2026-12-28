from app.content import load_content
from app.state import Store, new_state


def test_new_state_defaults():
    s = new_state(load_content())
    assert s.ap == 6 and s.day == 1 and s.phase == "opening"
    assert s.searches_left == 10
    assert s.npc["sua"].trust == 55 and s.npc["boss"].trust == 40 and s.npc["sunja"].trust == 30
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

"""시연용 「AI 생각 과정」 (app/mind.py)"""
import json

from fastapi.testclient import TestClient

from app.content import load_content
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store
from tests.test_suspect import Fake, look
from tests.test_village import ODD, reply


def web(tmp_path, *turns, **kw):
    return TestClient(create_app(content=load_content(), store=Store(tmp_path / "m.db"), memory=Memory(load_content(), FakeEmbedder()), llm=Fake(*turns), **kw))


def test_the_public_game_has_no_such_page(tmp_path):
    assert web(tmp_path, reply("응.")).get("/api/mind").status_code == 404


def test_a_turn_shows_what_was_searched_and_used(tmp_path):
    c = web(tmp_path, [look(query="국")], reply("국만 안 타면 살 만해.", sources=[{"claim": "c", "from": "c_town"}], reveals=["c_town"]), show_mind=True)
    assert c.get("/api/mind").json() == {"turns": [], "next": 0}
    sid = c.post("/api/new", json={"case": "village"}).json()["sid"]
    line = c.post("/api/extra", json={"sid": sid, "npc": "chunho", "text": ODD}).json()["lines"][0]
    got = c.get("/api/mind").json()
    t = got["turns"][0]
    assert t["name"] == "이장" and t["line"] == line and [s["tool"] for s in t["steps"]] == ["search_memory", "reply"]
    rows = [r for g in t["steps"][0]["groups"] for r in g["rows"]]
    assert all(0 <= r["score"] <= 1 for r in rows) and [r["id"] for r in rows if r["used"]] == ["c_town"]
    assert c.get(f"/api/mind?after={got['next']}").json() == {"turns": [], "next": 1}
    with next(tmp_path.glob("suspect_turns.jsonl")).open("a") as f:
        f.write(json.dumps({"at": "쓰다 만 줄"})[:9])
    assert c.get("/api/mind?after=1").json()["turns"] == []

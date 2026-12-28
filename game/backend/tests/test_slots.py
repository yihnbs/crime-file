"""저장 칸: 저장한 순간이 그대로 남고, 칸끼리도 지금 하는 판과도 섞이지 않는다."""
import pytest
from fastapi.testclient import TestClient

from app.content import load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store

SPOT = {"place": "office", "x": 100, "y": 90, "row": 0, "flip": False}


@pytest.fixture(scope="module")
def mem():
    return Memory(load_content(), FakeEmbedder())


@pytest.fixture
def c(tmp_path, mem):
    return TestClient(create_app(store=Store(tmp_path / "t.db"), memory=mem, llm=MockLLM()))


def put(c, n, sid, seen=()):
    r = c.put(f"/api/slots/{n}", json={"sid": sid, "spot": SPOT, "seen": list(seen)})
    assert r.status_code == 200, r.text


def slots(c):
    return {s["n"]: s for s in c.get("/api/slots").json()["slots"]}


def drop(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def test_slot_keeps_the_moment(c):
    sid = c.post("/api/new").json()["sid"]
    assert slots(c) == {}
    c.post("/api/investigate", json={"sid": sid, "object": "trophy"})
    put(c, 0, sid, ["trophy"])
    put(c, 2, sid, ["trophy"])
    before = slots(c)[2]
    assert before["case"] == "ipo" and before["spot"] == SPOT and before["seen"] == ["trophy"] and before["sid"] != sid
    c.post("/api/investigate", json={"sid": sid, "object": "diary"})         # 저장한 뒤에 더 한다
    assert slots(c)[2] == before
    assert slots(c)[0]["sid"] == sid and slots(c)[0]["state"]["ap"] < before["state"]["ap"]


def test_loading_leaves_slot_untouched(c):
    sid = c.post("/api/new").json()["sid"]
    put(c, 1, sid)
    before = slots(c)[1]
    got = c.post("/api/slots/1/load").json()
    assert got["sid"] not in (sid, before["sid"]) and drop(got["state"], "sid") == drop(before["state"], "sid")
    c.post("/api/investigate", json={"sid": got["sid"], "object": "trophy"})
    assert slots(c)[1] == before
    assert c.post("/api/slots/1/load").json()["state"]["ap"] == before["state"]["ap"]


def test_auto_loads_same_session(c):
    sid = c.post("/api/new").json()["sid"]
    put(c, 0, sid)
    assert c.post("/api/slots/0/load").json()["sid"] == sid


def test_kept_tells_if_auto_is_safe_to_lose(c):
    sid = c.post("/api/new").json()["sid"]
    put(c, 0, sid)
    assert slots(c)[0]["kept"] is False
    put(c, 3, sid)
    assert slots(c)[0]["kept"] is True
    c.post("/api/investigate", json={"sid": sid, "object": "trophy"})
    assert slots(c)[0]["kept"] is False


def test_cases_side_by_side_and_overwrite(c):
    a, w = c.post("/api/new").json()["sid"], c.post("/api/w/new").json()["sid"]
    put(c, 1, a)
    put(c, 2, w)
    assert [s["case"] for s in slots(c).values()] == ["ipo", "witness"]
    old = slots(c)[1]["sid"]
    put(c, 1, w)
    assert slots(c)[1]["case"] == "witness"
    assert c.get("/api/state", params={"sid": old}).status_code == 404       # 덮어쓴 판은 남기지 않는다
    assert c.get("/api/state", params={"sid": a}).status_code == 200         # 하던 판은 그대로


def test_npc_memories_follow_the_slot(c, mem):
    def said(sid):
        return mem._col("mem_sua").get(where={"sid": sid})["documents"]
    sid = c.post("/api/new").json()["sid"]
    mem.remember("sua", sid, "형사가 장부 이야기를 꺼냈다")
    put(c, 1, sid)
    mem.remember("sua", sid, "저장한 뒤에 한 이야기")
    kept = slots(c)[1]["sid"]
    assert said(kept) == ["형사가 장부 이야기를 꺼냈다"]
    assert said(c.post("/api/slots/1/load").json()["sid"]) == ["형사가 장부 이야기를 꺼냈다"]
    put(c, 1, sid)
    assert said(kept) == [] and len(said(slots(c)[1]["sid"])) == 2


def test_bad_requests(c):
    sid = c.post("/api/new").json()["sid"]
    assert c.put("/api/slots/6", json={"sid": sid}).status_code == 404
    assert c.put("/api/slots/1", json={"sid": "없는판"}).status_code == 404
    assert c.post("/api/slots/4/load").status_code == 404


def test_slot_without_session_is_hidden(tmp_path, mem):
    store = Store(tmp_path / "t.db")
    c = TestClient(create_app(store=store, memory=mem, llm=MockLLM()))
    sid = c.post("/api/new").json()["sid"]
    put(c, 0, sid)
    store.delete(sid)
    assert slots(c) == {} and c.post("/api/slots/0/load").status_code == 404


def test_delete_slot(c, mem):
    sid = c.post("/api/new").json()["sid"]
    mem.remember("sua", sid, "지워질 칸에 든 기억")
    put(c, 0, sid)
    put(c, 2, sid)
    kept = slots(c)[2]["sid"]
    assert c.delete("/api/slots/2").status_code == 200
    assert set(slots(c)) == {0} and c.get("/api/state", params={"sid": kept}).status_code == 404
    assert mem._col("mem_sua").get(where={"sid": kept})["documents"] == []
    assert c.delete("/api/slots/0").status_code == 200 and slots(c) == {}
    assert c.get("/api/state", params={"sid": sid}).status_code == 200       # 하던 판은 남는다
    assert c.delete("/api/slots/3").status_code == 200 and c.delete("/api/slots/9").status_code == 404

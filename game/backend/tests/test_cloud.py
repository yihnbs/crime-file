"""인터넷 서버용 저장(app/cloud.py). 시험용 Postgres 주소를 TEST_DATABASE_URL 로 줄 때만 돈다."""
import os

import pytest

URL = os.environ.get("TEST_DATABASE_URL")
if not URL:
    pytest.skip("TEST_DATABASE_URL 이 없다", allow_module_level=True)

from fastapi.testclient import TestClient

from app.cloud import CloudStore, Visitor
from app.content import load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory

SPOT = {"place": "office", "x": 100, "y": 90, "row": 0, "flip": False}


@pytest.fixture
def servers(monkeypatch):
    """같은 DB 를 보는 서버 두 대"""
    stores = [CloudStore(URL) for _ in range(2)]
    monkeypatch.setattr(Memory, "diary", stores[0])
    apps = []
    for st in stores:
        app = create_app(store=st, memory=Memory(load_content(), FakeEmbedder()), llm=MockLLM())
        app.add_middleware(Visitor)
        apps.append(app)
    yield apps
    for st in stores:
        st.pool.close()


def slots(c):
    return {s["n"]: s for s in c.get("/api/slots").json()["slots"]}


def test_visitors_do_not_share_slots(servers):
    a, b = TestClient(servers[0]), TestClient(servers[0])
    sid = a.post("/api/new").json()["sid"]
    assert a.put("/api/slots/1", json={"sid": sid, "spot": SPOT}).status_code == 200
    assert a.put("/api/slots/0", json={"sid": sid, "spot": SPOT}).status_code == 200
    assert set(slots(a)) == {1, -1} and slots(b) == {}
    assert b.post("/api/slots/1/load").status_code == 404
    b.delete("/api/slots/1")
    assert set(slots(a)) == {1, -1}


def test_play_goes_on_at_another_server(servers):
    a = TestClient(servers[0])
    sid = a.post("/api/new").json()["sid"]
    a.put("/api/slots/1", json={"sid": sid, "spot": SPOT, "seen": ["x"]})
    b = TestClient(servers[1], cookies=dict(a.cookies))
    got = b.post("/api/slots/1/load").json()
    assert got["seen"] == ["x"] and got["sid"] != sid
    assert b.get("/api/state", params={"sid": sid}).status_code == 200


def test_new_memories_follow_the_player(servers):
    one, two = Memory(load_content(), FakeEmbedder()), Memory(load_content(), FakeEmbedder())
    npc = next(iter(load_content().characters))
    said = "형사가 분홍 코끼리 이야기를 꺼냈다"
    knows = lambda m, sid: any(r["text"] == said for r in m.recall(npc, said, sid, 0.0))
    one.remember(npc, "cloudt_1", said)
    assert knows(two, "cloudt_1") and not knows(two, "cloudt_2")
    one.copy("cloudt_1", "cloudt_2")
    assert knows(two, "cloudt_2")
    one.forget("cloudt_1"); one.forget("cloudt_2")
    assert not one.diary.notes(npc, "cloudt_1") and not one.diary.notes(npc, "cloudt_2")
    assert not knows(one, "cloudt_1")


def test_ai_calls_are_counted_together_across_servers(servers):
    """하루 제한(app/limit.py)은 서버가 여럿이어도 하나로 센다"""
    import uuid
    from concurrent.futures import ThreadPoolExecutor
    stores, me = [CloudStore(URL) for _ in range(2)], uuid.uuid4().hex
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda i: stores[i % 2].spend(me), range(40)))
    assert sorted(got) == list(range(1, 41))
    assert stores[0].spend(uuid.uuid4().hex) == 1
    for st in stores:
        st.pool.close()

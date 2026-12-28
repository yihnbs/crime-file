"""「기억을 잃은 목격자」: 처음부터 세 결말까지 갈 수 있고, 답이 새지 않는다."""
import json

import pytest
from fastapi.testclient import TestClient

from app.content import load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store
from app.witness import MEMORY_IDS, Witness, _read


@pytest.fixture(scope="module")
def mem():
    return Memory(load_content(), FakeEmbedder())


@pytest.fixture
def play(tmp_path, mem):
    c = TestClient(create_app(store=Store(tmp_path / "t.db"), memory=mem, llm=MockLLM()))
    sid = c.post("/api/w/new").json()["sid"]

    def do(path, ok=True, **body):
        r = c.post(f"/api/w/{path}", json={"sid": sid, **body})
        assert (r.status_code == 200) == ok, r.text
        return r.json()
    do.client, do.sid = c, sid
    return do


def have(r):
    return {c["id"] for c in r["state"]["clues"]}


def to_ch4(do):
    do("look", spot="w_hand")
    assert do("recall", text="비")["event"] == {"type": "chapter", "n": 2}
    for n in ("doyun", "sera", "mansu"):
        do("talk", npc=n, topic="night")
    do("recall", text="싸웠다")
    r = do("recall", text="문자")
    assert r["event"]["n"] == 3 and {"BUTTON", "MSG", "GATE"} <= have(r)
    assert do("recall", text="손")["kind"] == "locked"          # 단추가 먼저다
    do("recall", text="단추")
    r = do("recall", text="손")
    assert r["id"] == "M3" and r["event"]["n"] == 4


def to_final(do):
    to_ch4(do)
    do("talk", npc="sunja", topic="sound")
    do("talk", npc="sunja", topic="where")
    for word, m in (("놔", "M6"), ("붙잡았다", "M7"), ("신발", "M8")):
        assert do("recall", text=word)["id"] == m
    r = do("talk", npc="det", topic="restore")
    assert r["state"]["final"]
    return r


RIGHT = {"gate": "inside", "button": "catch", "voice": "me", "msg": "cake", "hand": "step"}


def test_hold_ending(play):
    to_final(play)
    assert "say" in play("finish", answers=RIGHT, culprit="mansu", proof="KEY")
    play("look", spot="h_floor")
    assert "say" in play("finish", answers=RIGHT | {"msg": "sorry"}, culprit="mansu", proof="FOOT")
    r = play("finish", answers=RIGHT, culprit="mansu", proof="FOOT")
    assert r["ending"] == "hold" and r["state"]["ending"] == "hold"


@pytest.mark.parametrize("who", ["doyun", "sera"])
def test_visitor_ending(play, who):
    to_final(play)
    assert play("finish", answers=RIGHT, culprit=who)["ending"] == "visitor"


def test_confess_ending(play):
    to_ch4(play)
    play("finish", ok=False, answers=RIGHT, culprit="mansu", proof="FOOT")
    assert play("finish", confess=True)["ending"] == "confess"


def test_lies_break(play):
    to_ch4(play)
    r = play("talk", npc="doyun", present="GATE")
    assert r["contradiction"] and r["clue"]["id"] == "BREATH"
    assert not play("talk", npc="doyun", present="GATE")["contradiction"]       # 두 번째는 쾅 하지 않는다
    play("talk", npc="det", topic="restore")
    assert play("talk", npc="det", topic="rail")["clue"]["id"] == "RAIL"
    for n, c in (("sera", "RESTORE"), ("mansu", "RESTORE"), ("mansu", "BREATH")):
        assert play("talk", npc=n, present=c)["contradiction"]


def test_free_text_and_other_evidence_go_to_agent(play):
    to_ch4(play)
    r = play("talk", npc="mansu", text="오늘 날씨가 어때요")
    assert r["panel"]["npc"] == "강만수" and r["lines"][0]["text"]
    assert play("talk", npc="sera", present="CLOTHES", ok=False)
    play("look", spot="w_locker")
    assert play("talk", npc="sera", present="CLOTHES")["panel"]


def test_nothing_leaks(play):
    text = json.dumps(play("look", spot="w_window")["state"], ensure_ascii=False)
    for word in ("밟", "케이크", "보증금", "헤어", "culprit", "right"):
        assert word not in text
    q = play.client.get("/api/w/questions", params={"sid": play.sid}).json()
    assert "right" not in json.dumps(q) and "need" not in json.dumps(q)
    play("talk", npc="mansu", topic="roof", ok=False)              # 아직 안 온 사람
    play("talk", npc="det", topic="restore", ok=False)


def test_lead_never_empty_before_final(play):
    assert play("look", spot="w_window")["state"]["lead"]
    assert to_final(play)["state"]["lead"]


def test_content_refs():
    clues, mems, cast, final = _read("clues"), _read("memories"), _read("cast"), _read("final")
    known = set(clues) | set(mems) | {f"ch{n}" for n in range(1, 5)}
    assert set(mems) == set(MEMORY_IDS)
    for m in mems.values():
        assert set(m["need"]) <= known and (not m["need"] or m["hint"])
    given = {"BUTTON", "MSG", "GATE"} | {o["clue"] for o in _read("spots").values() if "clue" in o}
    for c in cast.values():
        lies = {l["id"] for l in c["lies"]}
        for t in c["topics"]:
            assert set(t.get("when", [])) <= known and t.get("lie") in lies | {None}
        for k, p in c["present"].items():
            assert k in known and p.get("breaks") in lies | {None}
        given |= {x["clue"] for x in [*c["topics"], *c["present"].values()] if "clue" in x}
        assert all(0 <= f <= 3 for x in [*c["topics"], *c["present"].values()] for f, _ in x["lines"])
    assert given == set(clues)                                     # 모든 증거를 실제로 얻을 수 있다
    for a in final["ask"]:
        assert sum(bool(o.get("right")) for o in a["options"]) == 1


def test_ipo_unaffected_by_witness_session(play):
    assert play.client.get("/api/w/state", params={"sid": play.client.post("/api/new").json()["sid"]}).status_code == 404

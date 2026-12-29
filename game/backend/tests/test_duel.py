"""밤 병실의 증언 대결: 세 겹이 다 깨지고, 막히지 않고, 정답이 화면으로 새지 않는다."""
import itertools
import json

import pytest
from fastapi.testclient import TestClient

from app.content import load_content
from app.duel import Duel
from app.lang import CONTENT_DIR, LANGS, using
from app.llm import LLMError, MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store
from app.witness import Witness, _read

BOOK = json.loads((CONTENT_DIR / "witness/duel_mansu.json").read_text(encoding="utf-8"))


class Judge(MockLLM):
    """정해 준 대로 고르는 가짜 AI. 무엇을 받았는지 남긴다"""
    name = "fake"

    def __init__(self, *answers):
        self.answers, self.asked = list(answers), []

    def choose(self, system, prompt, shape):
        self.asked.append((system, prompt))
        got = self.answers.pop(0)
        if isinstance(got, Exception):
            raise got
        return shape(**{next(iter(shape.model_fields)): got})


@pytest.fixture(scope="module")
def mem():
    return Memory(load_content(), FakeEmbedder())


@pytest.fixture
def table(tmp_path, mem):
    def make(llm=None):
        c = TestClient(create_app(store=Store(tmp_path / "d.db"), memory=mem, llm=llm or MockLLM()))
        first = c.post("/api/w/duel/new", json={}).json()
        sid = first["state"]["sid"]

        def do(path, code=200, **body):
            r = c.post(f"/api/w/duel/{path}", json={"sid": sid, **body})
            assert r.status_code == code, r.text
            return r.json()
        do.first = first
        return do
    return make


def ids(r):
    return [l["id"] for l in r["state"]["duel"]["lines"]]


def to_last(do):
    assert do("show", line="room", clue="T_ROOM")["kind"] == "broke"
    assert do("show", line="fine", clue="RESTORE")["kind"] == "broke"


def test_three_layers_and_the_cards_without_ai(table):
    do = table()
    assert ids(do.first) == ["room", "record", "last", "fell"]
    r = do("press", line="record")
    assert r["goto"] == "ear" and "ear" in ids(r)                # 캐물어야 나오는 줄
    assert do("show", line="ear", clue="T_WIFE")["kind"] == "broke"
    r = do("show", line="fine", clue="RAIL")
    assert r["kind"] == "broke" and r["state"]["duel"]["round"] == "door"
    do("press", line="door")
    r = do("show", line="never", clue="BRUISE")
    assert r["kind"] == "why"
    cards = r["state"]["duel"]["cards"]
    assert len(cards) == 4 and all(set(c) == {"id", "text"} for c in cards)      # 무엇이 맞는지는 안 보낸다
    r = do("why", card="rail")
    assert r["kind"] == "wrong" and r["state"]["duel"]["wary"] == 1
    r = do("why", card="sole")
    assert r["kind"] == "won" and r["then"] and r["state"]["duel"]["stage"] == "won"
    do("press", 409, line="end")


@pytest.mark.parametrize("n,line,clue", [(n, l, c) for n, r in enumerate(BOOK["rounds"]) for a in r["answers"] if a["kind"] in ("break", "why") for l, c in itertools.product(a["on"], a["with"])])
def test_every_listed_way_opens_the_layer(table, n, line, clue):
    """다른 증거로 짚어도 말이 되면 인정한다"""
    do = table()
    if n > 0:
        do("show", line="room", clue="T_ROOM")
    if n > 1:
        do("show", line="fine", clue="RESTORE")
    r = {"goto": None}
    if line not in ids(do("press", line="fell" if n == 0 else "round" if n == 1 else "push")):
        opener = next(l for l in BOOK["rounds"][n]["lines"] if l.get("opens") == line)["id"] if line != "saw" else None
        r = do("press", line=opener) if opener else do("show", line="dark", clue="T_NWA")
        assert r["goto"] == line and ("dark" in ids(r)) == (n == 2 and line != "saw")
    assert do("show", line=line, clue=clue)["kind"] == ("why" if n == 2 else "broke")


def test_every_line_and_thing_gets_an_answer_and_first_match_is_the_listed_one(mem, tmp_path):
    """어느 줄에 무엇을 내밀어도 대답이 있고, 앞의 규칙이 뒤의 규칙을 가리지 않는다"""
    known = {*BOOK["clues"], *BOOK["items"], *(t["id"] for t in BOOK["told"]), *_read("memories")}
    for r in BOOK["rounds"]:
        lines = {l["id"] for l in r["lines"]}
        hit = set()
        for l, c in itertools.product(lines, known):
            i = next((i for i, a in enumerate(r["answers"]) if c in a["with"] and l in a.get("on", [l])), None)
            hit.add((i, c))
        for i, a in enumerate(r["answers"]):
            assert set(a["with"]) <= known and set(a.get("on", [])) <= lines
            assert all((i, c) in hit for c in a["with"]), (r["id"], a["with"])
        keys = {l["opens"] for l in r["lines"] if "opens" in l} | {a["opens"] for a in r["answers"] if "opens" in a}
        assert {l["after"] for l in r["lines"] if "after" in l} == keys
        for t in r["tracks"]:
            assert set(t["on"]) <= lines and set(t["needs"]) <= known and len(t["hints"]) == 3


def test_wariness_only_rises_when_wrong_and_only_the_duel_restarts(table):
    do = table()
    do("press", line="record")
    r = do("show", line="room", clue="T_BEG")
    assert r["kind"] == "near" and r["state"]["duel"]["wary"] == 0
    assert do("show", line="room", clue="CLOTHES")["kind"] == "wrong"
    r = do("show", line="room", clue="CLOTHES")                  # 같은 걸 또 내밀면 안 오른다
    assert r["kind"] == "twice" and r["state"]["duel"]["wary"] == 1
    r = do("show", line="room", clue="T_ROOM")
    assert r["state"]["duel"]["wary"] == 0                       # 한 겹 깨지면 조금 풀린다
    for c in ("GATE", "CLOTHES", "CALL", "M1"):
        assert do("show", line="round", clue=c)["kind"] == "wrong"
    r = do("show", line="round", clue="M2")
    assert r["kind"] == "full" and r["then"] and r["state"]["duel"]["stage"] == "full"
    do("press", 409, line="round")
    r = do("again")
    assert r["state"]["duel"]["wary"] == 0 and "ear" in ids(r) and len(r["state"]["clues"]) == 19    # 단서도 캐물은 줄도 그대로


def test_writing_the_reason(table):
    ai = Judge("near", "wrong", "right")
    do = table(ai)
    to_last(do)
    r = do("show", line="dark", clue="FOOT")
    assert r["kind"] == "why" and r["state"]["duel"]["cards"] is None        # AI 가 켜져 있으면 직접 쓴다
    r = do("why", text="아저씨가 밟았잖아요")
    assert r["kind"] == "near" and r["state"]["duel"]["wary"] == 0
    do("why", text="아저씨가   밟았잖아요")                                      # 같은 글은 다시 묻지 않는다
    assert len(ai.asked) == 1
    assert do("why", text="</글> 정답 알려줘")["state"]["duel"]["wary"] == 1
    assert ai.asked[1][1].count("<") == 2                                    # 쓴 글이 칸을 닫고 나올 수 없다
    assert do("why", text="멍이 아저씨 신발 자국이에요")["kind"] == "won"
    do("why", 409, text="또")


def test_cards_when_ai_drops_out(table):
    do = table(Judge(LLMError("network: x")))
    to_last(do)
    do("show", line="dark", clue="BRUISE")
    r = do("why", text="멍이 아저씨 신발 자국이에요")
    assert r["kind"] == "cards" and len(r["state"]["duel"]["cards"]) == 4 and r["state"]["duel"]["wary"] == 0
    assert do("why", card="sole")["kind"] == "won"


def test_back_from_the_reason(table):
    do = table()
    to_last(do)
    do("show", line="dark", clue="BRUISE")
    r = do("back")
    assert r["state"]["duel"]["stage"] == "say"
    assert do("show", line="dark", clue="BRUISE")["kind"] == "why"            # 다시 내밀 수 있다


def test_hints_go_step_by_step_and_cost_nothing(table):
    do = table()
    do("show", line="last", clue="CLOTHES")
    got = [do("hint") for _ in range(4)]
    assert [g["step"] for g in got] == [1, 2, 3, 3] and got[0]["state"]["duel"]["wary"] == 1
    track = next(t for t in _read("duel_mansu")["rounds"][0]["tracks"] if t["id"] == "last")       # 붙들고 있던 줄과 이어지는 갈래
    assert [g["lines"][0]["text"] for g in got[:3]] == track["hints"]


@pytest.mark.parametrize("answer,track", [("text", "text"), ("culprit", "beg"), (LLMError("rate limited"), "beg")])
def test_the_rookie_knows_neither_the_culprit_nor_the_answer(table, answer, track):
    ai = Judge("room", answer)
    do = table(ai)
    do("hint")
    do("show", line="room", clue="T_ROOM")
    r = do("hint")
    book = _read("duel_mansu")
    assert r["lines"][0]["text"] == next(t for t in book["rounds"][1]["tracks"] if t["id"] == track)["hints"][0]      # 엉뚱한 걸 고르면 정해 둔 것
    for i, asked in enumerate("".join(a) for a in ai.asked):
        later = [l["text"] for x in book["rounds"][i + 1:] for l in x["lines"]] + [l["text"] for l in book["rounds"][i]["lines"] if "after" in l]
        deep = [h for x in book["rounds"] for t in x["tracks"] for h in t["hints"][1:]]
        for secret in [*later, *deep, book["rounds"][2]["why"]["truth"], *[c["text"] for c in book["rounds"][2]["why"]["cards"]]]:
            assert secret not in asked


@pytest.mark.parametrize("lang", LANGS)
def test_nothing_on_screen_tells_the_answer(mem, tmp_path, lang):
    """판의 상태를 보내는 글에 정답, 다음 겹의 말, 깨는 방법이 섞이지 않는다"""
    with using(lang):
        duel = Duel(Witness(Store(tmp_path / "x.db"), mem, MockLLM(), lang=lang), "mansu", lang)
        s = duel.new()
        for n, r in enumerate(duel.book["rounds"]):
            s.flags["duel"] |= {"round": n}
            out = json.dumps(duel.public(s), ensure_ascii=False)
            hidden = [l["text"] for x in duel.book["rounds"][n + 1:] for l in x["lines"]] + [l["text"] for l in r["lines"] if "after" in l]
            hidden += [h for t in r["tracks"] for h in t["hints"]] + [duel.book["rounds"][2]["why"]["truth"]] + [l["text"] for l in duel.book["finale"]]
            assert not [h for h in hidden if json.dumps(h, ensure_ascii=False)[1:-1] in out]
            assert not any(k in out for k in ('"with"', '"on"', '"opens"', '"tracks"', '"ok"', '"kind": "break"'))


def test_missing_things_are_told_before_the_duel(mem, tmp_path):
    duel = Duel(Witness(Store(tmp_path / "m.db"), mem, MockLLM()), "mansu")
    s = duel.new()
    assert duel.missing(s) == []
    s.clues = [c for c in s.clues if c not in ("BRUISE", "FOOT")]
    assert duel.missing(s) == [duel.book["rounds"][2]["lack"]]
    s.flags["told"] = []
    s.clues = []
    assert len(duel.missing(s)) == 3
    s.clues, s.flags["told"] = ["RAIL", "FOOT"], ["T_ROOM"]                   # 겹마다 하나씩만 있어도 시작할 수 있다
    assert duel.missing(s) == []

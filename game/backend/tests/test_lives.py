"""생명칸: 언제 줄고 언제 안 주는지, 0 이 되면 어디로 돌아가는지"""
import pytest
from fastapi.testclient import TestClient

from app import days, lives
from app.content import load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store
from tests.test_days import Play

REAL = load_content()


@pytest.fixture
def p(tmp_path):
    return Play(tmp_path, REAL)


def show(p, npc, clue, lie=None, code=200):
    return p.post("/api/extra" if npc in REAL.extras else "/api/talk", code, npc=npc, present={"clue": clue, "lie_id": lie})


def die(p):
    """대표의 거짓말에 안 맞는 증거를 칸이 다 꺼질 때까지 맞댄다"""
    p.post("/api/talk", npc="boss", choice="last_night")
    while p.s["lives"]:
        show(p, "boss", "CALL", "boss_home")


def load(p, n):
    got = p.http.post(f"/api/slots/{n}/load").json()
    p.sid, p.s = got["sid"], got["state"]
    return got


# ------------------------------------------------------------------ 언제 주나
def test_only_wrong_evidence_against_an_open_lie_costs_a_life(p):
    left = lambda: p.s["lives"]      # noqa: E731
    for o in ("trophy", "l_trash", "body"):
        p.post("/api/investigate", object=o)
    p.post("/api/open_doc", doc="d_parking")
    for npc in ("sua", "boss", "sunja"):
        p.post("/api/talk", npc=npc)
        p.post("/api/talk", npc=npc, choice="last_night")
        p.post("/api/talk", npc=npc, text="요즘 어떠세요?")
        p.post("/api/talk", npc=npc, share={"clue": "W1"})
    show(p, "boss", "W1")                                       # 보여 주기만 했다
    sure = next(t["id"] for t in p.s["testimonies"] if t["npc"] == "sua")
    show(p, "sua", "W1", sure)                                  # 거짓말이 아닌 말에 맞댔다
    assert left() == 5
    r = show(p, "boss", "W1", "boss_home")
    assert left() == 4 and not r["contradiction"] and r["line"]  # 그 사람의 반응은 나온다
    r = show(p, "boss", "P1", "boss_home")
    assert left() == 4 and r["contradiction"]
    show(p, "boss", "W1", "boss_home")                          # 이미 깨진 말이다
    assert left() == 4


def test_wrong_evidence_against_a_bystanders_lie(p):
    p.post("/api/investigate", object="l_trash")
    p.post("/api/investigate", object="trophy")
    p.post("/api/extra", npc="guard", topic="night")
    lie = p.s["testimonies"][0]["id"]
    show(p, "guard", "W1")
    assert p.s["lives"] == 5
    show(p, "guard", "W1", lie)
    assert p.s["lives"] == 4
    show(p, "guard", "CALL", lie)                               # 안 맞지만 새로 들은 말이 있다
    assert p.s["lives"] == 4 and any(t["id"] == "x_guard_p_CALL" for t in p.s["testimonies"])
    assert show(p, "guard", "L1", lie)["contradiction"] and p.s["lives"] == 4


def test_phone_questions_are_judged_by_the_server(p):
    lines = p.http.get("/api/scene/autopsy").json()["lines"]
    asks = [i for i, l in enumerate(lines) if "ask" in l]
    assert asks == [3, 15] and all(set(o) == {"text"} for i in asks for o in lines[i]["ask"])      # 무엇이 맞는지는 안 보낸다
    p.end_day1()
    r = p.post("/api/quiz", scene="autopsy", at=3, pick=0)
    assert not r["ok"] and r["lines"] and p.s["lives"] == 4
    r = p.post("/api/quiz", scene="autopsy", at=3, pick=2)
    assert r["ok"] and p.s["lives"] == 4
    p.post("/api/quiz", 404, scene="autopsy", at=4, pick=0)


def test_wrong_answers_in_a_duel(p):
    p.end_day1()
    p.until("d2_boss")
    assert p.s["lives"] == 5
    for _ in range(9):
        r = p.post("/api/beat")
        if r["ask"]:
            break
    before = p.s["lives"]
    bad = [c for c in p.clues if not p.post("/api/answer", at=r["ask"]["at"], pick=c)["ok"]][:1] if r["ask"]["pick"] else \
        [o["id"] for o in r["ask"]["options"] if not p.post("/api/answer", at=r["ask"]["at"], pick=o["id"])["ok"]]
    assert bad and p.s["lives"] < before


def test_a_wrong_name_is_not_punished(p):
    """이름을 잘못 쓴 결말과 칸에 안 맞는 증거는 생명칸과 상관없다"""
    p.end_day1()
    p.until("final_pick")
    p.edit(lives=1)
    p.post("/api/final", do="name", name="boss")
    assert not p.post("/api/final", do="put", slot="there", clue="CALL")["ok"] and p.s["lives"] == 1
    p.post("/api/final", do="close")
    assert p.s["lives"] == 1 and p.s["beat"]


# ------------------------------------------------------------------ 0 이 되면
def test_nothing_works_at_zero_until_going_back(p):
    p.post("/api/back", 409)                                    # 살아 있을 때는 되돌리지 못한다
    p.post("/api/investigate", object="trophy")
    die(p)
    p.post("/api/investigate", 409, object="diary")
    assert p.post("/api/talk", 409, npc="sua")["detail"]["error"] == "over"
    assert p.http.get("/api/state", params={"sid": p.sid}).json()["state"]["lives"] == 0
    assert [l["who"] for l in p.http.get("/api/scene/over").json()["lines"]] and len(p.http.get("/api/scene/over").json()["lines"]) <= 3
    assert p.post("/api/back", to="dawn")["seen"] == []
    s = p.http.get("/api/state", params={"sid": p.sid}).json()["state"]
    assert s["lives"] == 5 and [c["id"] for c in s["clues"]] == ["CALL"] and s["testimonies"] == [] and s["met"] == []      # 첫날 처음
    p.post("/api/investigate", object="diary")


def test_a_new_day_fills_the_lives(p):
    p.post("/api/talk", npc="boss", choice="last_night")
    show(p, "boss", "CALL", "boss_home")
    p.end_day1()
    assert p.s["lives"] == 4                                    # 밤이 되어도 그대로
    p.until("d2_day")
    assert p.s["day"] == 2 and p.s["lives"] == 5
    p.edit(lives=2)
    p.until("d3_morning")
    assert p.s["lives"] == 5


def test_back_to_the_start_of_the_day_or_just_before_the_duel(p):
    p.end_day1()
    p.until("d2_day")
    p.post("/api/investigate", object="phone")
    p.idle()
    p.edit(lives=3)
    p.next()
    p.post("/api/answer", at=p.post("/api/beat")["ask"]["at"], pick=0)      # 선배와 누굴 부를지. 강태오
    p.next()
    assert p.beat == "d2_boss"
    p.post("/api/slots/0", 405) if False else p.http.put("/api/slots/0", json={"sid": p.sid, "spot": {"place": "lobby"}, "seen": ["phone"]})
    p.edit(lives=0)
    shown = p.http.get("/api/slots").json()["slots"][0]["state"]
    assert shown["lives"] == 3 and shown["beat"]["id"] == "d2_boss"      # 칸 고르는 화면에는 돌아갈 판이 보인다
    got = load(p, 0)
    assert got["state"]["lives"] == 3 and p.beat == "d2_boss" and "K1" in p.clues and got["spot"] is None      # 대결 앞. 칸도 그때 것
    p.edit(lives=0)
    p.post("/api/back", to="dawn")
    p.s = p.http.get("/api/state", params={"sid": p.sid}).json()["state"]
    assert p.beat == "d2_call" and p.s["lives"] == 5 and "K1" not in p.clues
    p.edit(lives=0)
    assert load(p, 0)["state"]["beat"]["id"] == "d2_call"        # 하루를 되돌렸으면 그 뒤의 대결 앞 저장은 없는 일이다


def test_dying_on_the_phone_goes_back_to_the_call(p):
    p.end_day1()
    p.edit(lives=1)
    p.post("/api/quiz", scene="autopsy", at=3, pick=0)
    assert p.s["lives"] == 0
    p.post("/api/interrogate", 409, npc="sua")
    p.http.put("/api/slots/0", json={"sid": p.sid})
    s = load(p, 0)["state"]
    assert s["phase"] == "evening" and s["can_interrogate"] and s["lives"] == 5


def test_a_kept_slot_has_the_lives_of_that_moment(p):
    p.post("/api/talk", npc="boss", choice="last_night")
    show(p, "boss", "CALL", "boss_home")
    p.http.put("/api/slots/1", json={"sid": p.sid})
    die(p)
    assert load(p, 1)["state"]["lives"] == 4
    p.edit(lives=0)                                             # 꺼내 온 판도 오늘 처음으로 돌아갈 수 있다
    p.post("/api/back", to="dawn")


def test_an_old_save_without_a_copy_just_fills_up(p):
    p.post("/api/investigate", object="trophy")
    p.edit(lives=0, dawn=None, check=None)
    p.post("/api/back", to="dawn")
    s = p.store.load(p.sid)
    assert s.lives == 5 and "W1" in s.clues


def test_calls_to_the_ai_are_not_forgotten(p):
    s = p.store.load(p.sid)
    s.flags["ai_calls"], s.lives = 40, 0
    p.store.save(s)
    p.post("/api/back", to="dawn")
    assert p.store.load(p.sid).flags["ai_calls"] == 40


def test_the_village_has_goodwill(tmp_path):
    c = TestClient(create_app(content=REAL, store=Store(tmp_path / "v.db"), memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=MockLLM()))
    s = c.post("/api/new", json={"case": "village"}).json()["state"]
    assert s["lives"] == 5
    g = Store(tmp_path / "v.db").load(s["sid"])
    lives.lose(g)
    assert g.lives == 4
    assert len(c.get("/api/scene/over_village").json()["lines"]) == 3


# ------------------------------------------------------------------ 목격자
@pytest.fixture
def w(tmp_path):
    store = Store(tmp_path / "w.db")
    c = TestClient(create_app(store=store, memory=Memory(REAL, FakeEmbedder()), llm=MockLLM()))
    sid = c.post("/api/w/new").json()["sid"]

    def do(path, ok=True, **body):
        r = c.post(f"/api/w/{path}", json={"sid": sid, **body})
        assert (r.status_code == 200) == ok, r.text
        return r.json()
    do.http, do.sid, do.store = c, sid, store
    return do


def test_witness_wrong_proof_and_statement(w):
    from tests.test_witness import to_ch4
    to_ch4(w)
    w("talk", npc="sunja", topic="sound"), w("talk", npc="sunja", topic="where"), w("recall", text="너까지 떨어져")
    assert w("recall", text="붙잡았다")["state"]["lives"] == 5     # 되묻기까지는 벌이 없다
    assert w("recall", text="ㅋㅋㅋ")["state"]["lives"] == 5        # 안 떠오르는 낱말도
    assert w("recall", text="붙잡았다", proof="MSG")["state"]["lives"] == 4
    assert w("recall", text="붙잡았다", proof="NWA")["state"]["lives"] == 4
    assert w("talk", npc="det", present="MSG")["state"]["lives"] == 4      # 보여 주기만 했다
    w("recall", text="신발에 눌렸다"), w("recall", text="신발에 눌렸다", proof="BRUISE")
    r = w("finish", answers={})
    assert r["step"] == "answers" and r["state"]["lives"] in (3, 4)
    s = w.store.load(w.sid)
    assert s.check                                              # 진술 앞에서 저절로 저장
    s.lives = 0
    w.store.save(s)
    w("look", ok=False, spot="w_hand")
    w.http.put("/api/slots/0", json={"sid": w.sid})
    got = w.http.post("/api/slots/0/load").json()["state"]
    assert got["lives"] == 4 and got["chapter"] == 4 and got["final"]


def test_witness_back_to_the_start_of_the_chapter(w):
    w("look", spot="w_hand"), w("recall", text="비"), w("next", n=1)
    w("talk", npc="doyun", topic="night")
    w.store.put_casefile(w.sid, {"runs": 2, "belief": 80})
    s = w.store.load(w.sid)
    s.lives = 0
    w.store.save(s)
    assert w.http.post("/api/back", json={"sid": w.sid, "to": "dawn"}).status_code == 200
    r = w.http.get("/api/w/state", params={"sid": w.sid}).json()["state"]
    assert r["chapter"] == 2 and r["lives"] == 5 and not r["people"]["doyun"]["met"] and {c["id"] for c in r["clues"]} == {"BRUISE", "M1", "PATCH"}
    assert w.store.casefile(w.sid) == {"gone": 2}                        # 형사가 그동안 적은 것도 없던 일이 된다
    assert len(w.http.get("/api/w/scene/over").json()["lines"]) == 3

"""「기억을 잃은 목격자」: 처음부터 세 결말까지 갈 수 있고, 답이 새지 않는다."""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.content import load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store
from app.npc_agent import alike
from app.witness import MEMORY_IDS, Witness, _read


@pytest.fixture(scope="module")
def mem():
    return Memory(load_content(), FakeEmbedder())


@pytest.fixture
def play(tmp_path, mem):
    store = Store(tmp_path / "t.db")
    c = TestClient(create_app(store=store, memory=mem, llm=MockLLM()))
    sid = c.post("/api/w/new").json()["sid"]

    def refill():
        """틀린 것까지 다 눌러 보는 시험에서만 쓴다. 칸이 주는 것은 test_lives.py 가 본다"""
        s = store.load(sid)
        s.lives = 5
        store.save(s)

    def do(path, ok=True, **body):
        r = c.post(f"/api/w/{path}", json={"sid": sid, **body})
        assert (r.status_code == 200) == ok, r.text
        return r.json()
    do.client, do.sid, do.refill, do.store = c, sid, refill, store
    return do


def have(r):
    return {c["id"] for c in r["state"]["clues"]}


def to_ch4(do):
    do("look", spot="w_hand")
    r = do("recall", text="비")
    assert r["event"] is None and r["state"]["chapter"] == 1 and r["state"]["leave"]      # 저절로 안 넘어간다
    assert do("next", n=1)["event"] == {"type": "chapter", "n": 2}
    assert do("next", n=1)["event"] is None                     # 끊겼다가 두 번 온 부름
    do("next", ok=False, n=2)
    for n in ("doyun", "sera", "mansu"):
        do("talk", npc=n, topic="night")
    do("recall", text="싸웠다")
    do("recall", text="문자")
    r = do("next", n=2)
    assert r["event"]["n"] == 3 and {"BUTTON", "MSG", "GATE"} <= have(r)
    assert do("recall", text="손")["kind"] == "locked"          # 단추가 먼저다
    do("recall", text="소매를 잡았다")
    r = do("recall", text="손")
    assert r["id"] == "M3" and r["event"] is None
    r = do("next", n=3)
    assert r["event"]["n"] == 4 and not r["state"]["leave"]
    do("look", spot="w_hand")                                   # 거울 앞에서 파스를 뗀다


def to_final(do):
    to_ch4(do)
    do("talk", npc="sunja", topic="sound")
    do("talk", npc="sunja", topic="where")
    assert do("recall", text="너까지 떨어져")["id"] == "M6"
    for word, m, bad, good in (("붙잡았다", "M7", "MSG", "NWA"), ("신발에 눌렸다", "M8", "GATE", "BRUISE")):
        r = do("recall", text=word)                             # 낱말만으로는 안 열리고, 무엇이 답인지도 안 알려 준다
        assert r["kind"] == "ask" and m not in have(r) and "proof" not in r and good not in json.dumps(r["lines"])
        r = do("recall", text=word, proof=bad)
        assert r["kind"] == "miss" and m not in have(r)
        r = do("recall", text=word, proof=good)
        assert r["id"] == m and r["because"]
    r = do("talk", npc="det", topic="restore")
    assert r["state"]["final"]
    return r


RIGHT = {"gate": "inside", "button": "catch", "voice": "me", "msg": "cake", "hand": "step"}


def test_hold_ending(play):
    to_final(play)
    assert play("finish", answers=RIGHT | {"msg": "sorry"})["step"] == "answers"
    assert "하나" in play("finish", answers=RIGHT | {"msg": "sorry"})["say"]
    r = play("finish", answers=RIGHT)
    assert r["step"] == "culprit" and r["state"]["stated"]
    assert play("finish", culprit="mansu")["step"] == "proof"            # 이름만으로는 안 된다
    play.refill()
    for bad in ("KEY", "GATE", "RESTORE", "BRUISE", "M8"):               # 근거가 약하면 왜 약한지 말해 준다
        r = play("finish", culprit="mansu", proof=bad)
        assert r["step"] == "proof" and r["say"] and "ending" not in r and r["state"]["lives"] == 4
        play.refill()
    play("look", spot="h_floor", fit=True)
    assert play("finish", culprit="mansu", proof="FOOT")["step"] == "motive"
    assert play("finish", culprit="mansu", proof="FOOT", motive="KEY")["step"] == "motive"
    assert play("finish", culprit="mansu", proof="FOOT", motive="SCREW")["step"] == "motive"     # 아직 안 찾은 증거
    r = play("finish", culprit="mansu", proof="FOOT", motive="RESTORE")
    assert r["ending"] == "hold" and r["state"]["ending"] == "hold" and r["state"]["stats"]["wrong"] >= 9


@pytest.mark.parametrize("who,proof", [("doyun", "GATE"), ("sera", "RESTORE")])
def test_visitor_ending(play, who, proof):
    """엉뚱한 사람을 짚어도 똑같이 두 가지를 묻는다. 그 자리에서 틀렸다고 하지 않는다"""
    to_final(play)
    first = [play("finish", answers=RIGHT, culprit=w) for w in ("mansu", who)]
    assert first[0]["step"] == first[1]["step"] == "proof" and first[0]["ask"] == first[1]["ask"]
    r = play("finish", culprit=who, proof=proof)
    assert r["step"] == "motive"
    assert play("finish", culprit=who, proof=proof, motive="RESTORE")["ending"] == "visitor"


def test_confess_ending(play):
    to_ch4(play)
    play("finish", ok=False, answers=RIGHT, culprit="mansu", proof="FOOT")
    assert play("finish", confess=True)["ending"] == "confess"


def test_lies_break(play):
    to_ch4(play)
    r = play("talk", npc="doyun", present="GATE")
    assert r["contradiction"] and r["clue"] is None
    assert play("talk", npc="doyun", topic="first")["clue"]["id"] == "BREATH"
    assert not play("talk", npc="doyun", present="GATE")["contradiction"]       # 두 번째는 쾅 하지 않는다
    play("talk", npc="det", topic="restore")
    assert play("talk", npc="det", topic="rail")["clue"]["id"] == "RAIL"
    for n, c in (("sera", "RESTORE"), ("mansu", "RESTORE"), ("mansu", "BREATH")):
        assert play("talk", npc=n, present=c)["contradiction"]


def test_spoken_evidence_breaks_lies(play):
    """증거를 내밀지 않고 말로 대도 통한다. 단, 가진 증거라야 한다"""
    to_ch4(play)
    assert not play("talk", npc="mansu", text="숨이 하나도 안 찼다던데요")["contradiction"]          # 아직 도윤에게 못 들었다
    r = play("talk", npc="doyun", text="현관 기록에 아홉 시에 들어온 걸로 찍혀 있어")
    assert r["contradiction"] and r["clue"] is None
    assert play("talk", npc="doyun", text="너 나한테 말 안 한 거 있지?")["clue"]["id"] == "BREATH"
    assert play("talk", npc="mansu", text="도윤이가 그러는데 아저씨가 먼저 와 있었대요")["contradiction"]
    play("talk", npc="det", topic="restore")
    assert not play("talk", npc="mansu", text="아저씨가 제 문자 지웠죠")["contradiction"]             # 넘겨짚기
    assert play("talk", npc="mansu", text="다인이가 구청에 신고한다고 문자 보냈잖아요")["contradiction"]
    assert play("talk", npc="sera", text="그날 다인이한테 보증금 얘기 하자고 했잖아")["contradiction"]
    assert play("look", spot="w_window")["state"]["stats"]["broke"] == 4


def test_words_heard_from_others_break_a_lie(play):
    to_ch4(play)
    assert not play("talk", npc="mansu", text="'한 번만' 하고 비셨다면서요")["contradiction"]
    play("talk", npc="det", topic="restore")
    play("talk", npc="sera", present="RESTORE")
    r = play("talk", npc="mansu", text="'한 번만' 하고 비셨다면서요")
    assert r["contradiction"] and "세라" in r["lines"][1]["text"]


def test_topics_change_after_the_lie_breaks(play):
    """또 물으면 짧게, 들통난 뒤에는 옛말을 다시 하지 않는다"""
    to_ch4(play)
    first = play("talk", npc="det", topic="scene")["weave"]
    assert play("talk", npc="det", topic="scene")["weave"] != first
    again = play("talk", npc="doyun", topic="night")["weave"]
    play("talk", npc="doyun", present="GATE")
    after = play("talk", npc="doyun", topic="night")["weave"]
    assert after != again and not any("안 만났" in l["text"] for l in after)


def test_right_guess_too_early_is_not_called_wrong(play):
    to_ch4(play)
    r = play("recall", text="누가 손을 밟았다")
    assert r["kind"] == "locked" and "그게 먼저다" in r["lines"][0]
    play("talk", npc="sunja", topic="sound")
    assert "할머니" in play("recall", text="너까지 떨어져")["lines"][0]


def test_first_hand_memory_shows_no_face(play):
    play("look", spot="w_hand")
    play("recall", text="비")
    play("next", n=1)
    for n in ("doyun", "sera", "mansu"):
        play("talk", npc=n, topic="night")
    play("recall", text="싸웠다"); play("recall", text="문자"); play("next", n=2); play("recall", text="소매를 잡았다")
    r = play("recall", text="아저씨가 손을 밀었다")
    assert r["kind"] == "miss" and "M3" not in have(r)
    assert play("recall", text="손")["id"] == "M3"


def test_bag_holds_the_screws_only_after_ch4(play):
    assert not play("look", spot="h_bag")["clue"]
    to_ch4(play)
    assert play("look", spot="h_bag")["clue"]["id"] == "SCREW"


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


def test_recall_proof_must_be_owned(play):
    to_ch4(play)
    play("recall", text="붙잡았다", proof="SLEEVE", ok=False)


def test_content_refs():
    clues, mems, cast, final = _read("clues"), _read("memories"), _read("cast"), _read("final")
    known = {"bare", "flag:guard"} | {l["id"] for c in cast.values() for l in c["lies"]} | set(clues) | set(mems) | {f"ch{n}" for n in range(1, 5)} | {"flag:" + _read("close")["close"]["close"]["flag"]} | {f"said:{n}.{t['id']}" for n, c in cast.items() for t in c["topics"]}
    assert set(mems) == set(MEMORY_IDS)
    for m in mems.values():
        assert set(m["need"]) <= known and (not m["need"] or m["hint"])
        if why := m.get("why"):
            assert set(why["proof"]) | set(why.get("near", {})) <= known and not set(why["proof"]) & set(why.get("near", {}))
    given = {"PATCH", "BUTTON", "MSG", "GATE"} | {o["clue"] for o in _read("spots").values() if "clue" in o}
    every_lie = {l["id"] for c in cast.values() for l in c["lies"]}
    for c in cast.values():
        lies = {l["id"] for l in c["lies"]}
        for t in c["topics"]:
            assert set(t.get("when", [])) <= known and t.get("lie") in lies | {None}
        for k, p in c["present"].items():
            assert k in known and p.get("breaks") in lies | {None}
        given |= {x["clue"] for x in [*c["topics"], *c["present"].values()] if "clue" in x}
        assert all(0 <= f <= 3 for x in [*c["topics"], *c["present"].values()] for f, _ in x["lines"])
        for t in c["topics"]:
            if then := t.get("then"):
                assert then["after"] in known | every_lie and then["lines"]
        for x in [*c["present"].values(), *c.get("cites", [])]:
            assert re.compile(x.get("say", "")) and (not x.get("say") or x["breaks"] in lies)
        for l in c["lies"]:                                        # 들통난 뒤에 할 말이 정해져 있다
            assert l["after"]
            broken_by = [k for k, p in c["present"].items() if p.get("breaks") == l["id"]]
            assert broken_by == l["contradicted_by"]
        assert len(c["press"]) == 3 and len(c["deflects"]) >= 3 and c["unknown"]
        secret = [w for f in c["facts"] for w in f.get("keywords", [])]
        assert not [w for w in secret for l in [*c["deflects"], *c["scripted"].values()] if w in l]
    assert given == set(clues)                                     # 모든 증거를 실제로 얻을 수 있다
    assert set(final["grounds"]) == set(final["suspects"])
    for g in final["grounds"].values():
        assert set(g["proof"]) | set(g["motive"]) <= known
    right = final["grounds"][final["culprit"]]
    for step in ("proof", "motive"):                               # 진범에게 통하는 근거에 '약하다'는 말이 붙어 있으면 안 된다
        assert not set(right[step]) & set(final["weak"][step])
    for a in final["ask"]:
        assert sum(bool(o.get("right")) for o in a["options"]) == 1


def test_ipo_unaffected_by_witness_session(play):
    assert play.client.get("/api/w/state", params={"sid": play.client.post("/api/new").json()["sid"]}).status_code == 404


def test_early_right_guess_is_heard(play):
    """1장에서 벌써 '누가 밟았다'고 맞혀도 못 들은 척하지 않는다. 그렇다고 열리지도 않는다"""
    play("look", spot="w_hand")
    r = play("recall", text="누가 내 손등을 밟았다")
    assert r["kind"] == "locked" and "못 믿겠다" in r["lines"][1] and "M8" not in have(r)


def test_rookie_only_jokes_and_keeps_quiet(play):
    """맹기우: 복도에서 처음 한 번 만난 뒤부터, 같은 말은 한 번만, 말한 다음 물건 하나와 단서를 얻은 순간에는 조용하다"""
    aside = lambda spot: play("look", spot=spot)["aside"]      # noqa: E731
    assert not play("corridor")["lines"] and not aside("h_clock")          # 1장에는 없다
    play("look", spot="w_hand")
    play("recall", text="비")
    play("next", n=1)
    assert play("look", spot="w_window")["state"]["rookie"] and not aside("h_clock")        # 만나기 전에는 말이 없다
    assert len(play("corridor")["lines"]) == 8 and not play("corridor")["lines"]
    assert not aside("h_clock")                                            # 첫 등장 바로 다음 물건
    r = play("look", spot="h_clock")
    assert [x["who"] for x in r["aside"]] == ["맹기우"] * 2 and not r["clue"] and not r["state"]["rookie"]
    assert not aside("w_window") and aside("w_window") and not aside("h_vending")
    assert not aside("h_clock") and not aside("w_hand")


def test_rookie_can_be_talked_to_but_gives_nothing(play):
    """맹기우에게 말을 걸면 적힌 말이 차례로 나오고, 다 들으면 마지막 말만 되풀이한다. 판에는 아무것도 안 보탠다"""
    play("look", spot="w_hand")
    play("recall", text="비")
    play("next", n=1)
    assert not play("rookie")["lines"]                                     # 만나기 전
    s = play("corridor")["state"]
    assert s["folk"]["rookie"]["met"]
    heard = [[x["text"] for x in play("rookie")["lines"]] for _ in range(7)]
    assert len({str(x) for x in heard}) == 5 and heard[4] == heard[5] == heard[6]
    t = play("rookie")["state"]
    assert (t["clues"], t["testimonies"], t["lead"], t["lives"]) == (s["clues"], s["testimonies"], s["lead"], s["lives"])


# ------------------------------------------------------------------ 하루 마감과 되돌아보기 (대본/목격자_하루마감과_되돌아보기.md)
def to_ch2_done(do):
    do("look", spot="w_hand")
    do("recall", text="비")
    do("close", ok=False)                                       # 1장에는 없다
    do("next", n=1)
    do("close", ok=False)                                       # 덜 했으면 막힌다
    for n in ("doyun", "sera", "mansu"):
        do("talk", npc=n, topic="night")
    do("recall", text="싸웠다")
    do("recall", text="문자")


def text_of(r):
    assert 1 <= len(r["moments"]) <= 4 and all(m["lines"] for m in r["moments"])
    t = "\n".join([l for m in r["moments"] for l in m["lines"]])
    assert not re.search(r"\{|\}|None|틀렸|맞았", t), t
    return t


def test_the_night_between_two_and_three(play):
    to_ch2_done(play)
    r = play("close")
    assert r["close"]["met"]["pairs"] == [["박말례", "오세라"], ["최도윤", "강만수"]] and r["state"]["chapter"] == 2 and "안 놔줬" not in json.dumps(r, ensure_ascii=False)
    play("close")
    r = play("next", n=2)
    assert r["event"]["n"] == 3 and "hold" in [t["id"] for t in r["state"]["people"]["sera"]["topics"]] and '"notes"' not in json.dumps(r) and '"nights"' not in json.dumps(r)
    r = play("talk", npc="sera", topic="hold")
    assert "안 놔줬나 봐" in r["weave"][3]["text"] and "안 놔줬나 봐" in r["state"]["testimonies"][-1]["text"]
    r = play("recall", text="소매를 잡았다")
    assert r["id"] == "M5" and r["lines"][-1] == "…싸우다가 그랬나. 내가 안 놔줬나."
    assert r["lines"][-1] not in next(c for c in r["state"]["clues"] if c["id"] == "M5")["lines"]      # 수첩에는 안 남는다
    assert play("recall", text="손")["id"] == "M3"
    play("lookback", ok=False)
    play("finish", confess=True)
    t = play("lookback")["look"]
    assert all(x in text_of(t) for x in ("오세라에게 「안 놔줬대」라는 말을 들었다.", "단추를 떠올릴 때, 그 말이 같이 떠올랐다.", "처음에는 「손」이라고 썼다.")) and "「…제가 그랬어요.」라고 말했다." in text_of(t)
    assert [l["who"] for l in t["night"]["talk"]] == ["박말례", "오세라"] * 2
    m = t["night"]["map"]
    assert [(p["id"], p["told"]) for p in m["talk"]] == [("sunja", False), ("sera", True), ("doyun", False), ("mansu", False)]      # 나에게 말해 준 사람만
    assert all(any(w and w in p["text"] for w in p["mark"]) for p in m["talk"]) and "섞였다" in m["me"]["note"]
    en = play.client.post("/api/w/lookback", json={"sid": play.sid}, headers={"X-Lang": "en"}).json()["look"]
    en["night"].pop("talk"), [p.pop("text") for p in en["night"]["map"]["talk"]]                       # 그 판에서 한국어로 나눈 말은 그대로 남는다
    assert not re.search("[가-힣]", json.dumps([en["title"], en["night"], en["last"]], ensure_ascii=False))


def test_looking_back_without_the_night(play):
    """마감이 없던 옛 저장: 화제도 섞인 줄도 없고, 끝까지 간다"""
    to_final(play)
    assert "hold" not in [t["id"] for t in play("look", spot="h_clock")["state"]["people"]["sera"]["topics"]]
    play("finish", answers=RIGHT | {"voice": "dain"} if "dain" in str(_read("final")["ask"]) else RIGHT)
    play("finish", answers=RIGHT)
    play("look", spot="h_floor", fit=True)
    play("finish", culprit="doyun")
    play("finish", culprit="mansu")
    play("finish", culprit="mansu", proof="FOOT")
    assert play("finish", culprit="mansu", proof="FOOT", motive="RESTORE")["ending"] == "hold"
    r = play("lookback")["look"]
    assert r["night"] is None and "처음에는 「최도윤」을 짚었다. 그러다 마음을 바꿔 「강만수」를 짚었다." in text_of(r) and "「신발」" not in text_of(r)


def test_nothing_to_look_back_on(play):
    play("finish", confess=True)
    assert text_of(play("lookback")["look"]) .startswith("형사에게 「…제가 그랬어요.」라고 말했다.")


def test_second_note_tells_what_i_asked_and_which_lies_broke(play):
    """둘째 장: 내가 친 말, 깨진 거짓말, 형사가 본 나. 못 깬 거짓말은 몇 개인지만 알려 준다"""
    to_ch4(play)
    play("talk", npc="doyun", topic="night"), play("talk", npc="doyun", present="GATE"), play("talk", npc="doyun", topic="first")
    play("talk", npc="mansu", text="아저씨 그날 옥상에 오셨죠?"), play("talk", npc="det", present="BREATH")
    s = play.store.load(play.sid)
    s.flags["theory"] = {"lie": 50, "blank": 50, "other": 18, "why": None, "seen": 9, "used": [s.flags["said"][-1]["n"]], "lang": "ko"}
    play.store.save(s)
    play("finish", confess=True)
    more = {m["tag"]: "\n".join(m["lines"]) for m in play("lookback")["look"]["more"]}
    assert "1번 물었다. 강만수에게는 「아저씨 그날 옥상에 오셨죠?」라고 물었다." in more["내가 물은 말"]
    lies = more["깨진 거짓말"]
    assert "현관 기록 이야기가 나오자" in lies and "3개 더 있었다" in lies and "오세라" not in lies and "강만수" not in lies and "난간" not in lies
    assert "「숨이 차지 않은 사람」을 보여 준 뒤로는" in more["형사가 본 나"]
    assert not re.search(r"\{|\}|None", "".join(more.values()))


def test_second_note_without_a_word_typed(play):
    """단추로만 물은 판(공개 게임)에는 내가 친 말 칸이 없다"""
    play("finish", confess=True)
    more = play("lookback")["look"]["more"]
    assert [m["tag"] for m in more] == ["깨진 거짓말"] and more[0]["lines"] == ["사람들이 한 말 가운데 거짓말이 4개 있었다. 나는 끝까지 몰랐다."]


def test_a_later_memory_does_not_spoil_the_one_before(play):
    """놓친 손(M3)이 떠오르기 전에는 '놓기 전에'라는 실마리를 흘리지 않는다"""
    to_ch2_done(play)
    play("next", n=2)
    said = "붙잡다"
    early = play("recall", text=said)
    assert early["kind"] == "locked" and not any("놓기 전" in l for l in early["lines"])
    play("recall", text="소매를 잡았다")
    assert play("recall", text="손")["id"] == "M3"
    assert any("놓기 전" in l for l in play("recall", text=said)["lines"])


def test_a_thing_put_away_makes_me_let_it_go(tmp_path, mem):
    from app.npc_agent import NpcReply

    class Ai(MockLLM):
        name, line = "claude", "그건 벌써 치웠어."

        def reply(self, spec):
            return NpcReply(action="answer", line=self.line, emotion="normal", trust_delta=0, suspicion_delta=0, reveals=[], thought="")
    ai = Ai()
    c = TestClient(create_app(store=Store(tmp_path / "p.db"), memory=mem, llm=ai))
    sid = c.post("/api/w/new").json()["sid"]
    ask = lambda text: c.post("/api/w/talk", json={"sid": sid, "npc": "sunja", "text": text}).json()      # noqa: E731
    assert "그만 묻자" in ask("주머니에 든 거 보여 주세요")["mine"]
    assert "mine" not in ask("밥은 드셨어요?")
    ai.line = "싫어."
    assert "mine" not in ask("주머니에 든 거 보여 주세요")


def test_the_floor_gives_nothing_until_the_bruise_is_matched(play):
    """젖은 자국은 보기만 해서는 단서가 안 된다. 멍을 직접 대 보고 맞춰야 한다"""
    early = play("look", spot="h_floor", fit=True)
    assert early["clue"] is None and "match" not in early                    # 4장 전에는 대 볼 자국도 없다
    to_final(play)
    r = play("look", spot="h_floor")
    assert r["match"] and r["clue"] is None and "FOOT" not in have(r) and "세 개" not in "".join(r["lines"])
    r = play("look", spot="h_floor", fit=True)
    assert r["clue"]["id"] == "FOOT" and "match" not in r
    again = play("look", spot="h_floor")
    assert "match" not in again and again["lines"] == r["lines"]             # 한 번 맞추면 다시 안 시킨다


def test_a_chapter_knows_when_there_is_nothing_left(play):
    """상장 전야처럼: 꼭 할 것을 다 하면 'ready', 물을 것과 얻을 것까지 다 하면 'all'. 저절로 넘기는 것은 화면이 한다"""
    look = lambda spot: play("look", spot=spot)["state"]["enough"]      # noqa: E731
    ask_all = lambda r: [play("talk", npc=k, topic=t["id"]) for k, p in r["state"]["people"].items() if p["here"] for t in p["topics"] if not t["heard"]]      # noqa: E731
    assert look("w_hand") == ""
    assert play("recall", text="비")["state"]["enough"] == "ready"      # 아직 물을 것이 남았다
    ask_all(play("look", spot="w_window"))
    r = play("look", spot="w_locker")
    assert r["state"]["enough"] == "all" and r["state"]["chapter"] == 1      # 서버는 스스로 안 넘긴다
    assert play("next", n=1)["state"]["enough"] == ""
    ask_all(play("look", spot="w_window"))
    play("recall", text="싸웠다")
    assert play("recall", text="문자")["state"]["enough"] == "ready"      # 복도에 아직 안 나가 봤다
    play("corridor")
    assert look("w_window") == "all"
    play("next", n=2)
    play("recall", text="소매를 잡았다")
    ask_all(play("look", spot="w_window"))
    assert play("recall", text="손")["state"]["enough"] == "ready"      # 현관 기록으로 깰 수 있는 거짓말이 남았다
    assert "doyun_night" in play("talk", npc="doyun", present="GATE")["state"]["people"]["doyun"]["contradicted"]
    assert "BREATH" not in have(play("look", spot="w_monitor"))         # 먼저 와 있던 사람 얘기는 4장에 나온다
    ask_all(play("look", spot="w_window"))
    r = play("look", spot="w_window")
    assert r["state"]["enough"] == "all"
    assert play("next", n=3)["state"]["enough"] == ""                    # 4장은 저절로 안 끝난다


def test_ai_knows_what_the_person_would_say_but_not_the_clue(tmp_path, mem):
    """AI 에게 그 사람의 성격과 지금 들려줄 화제의 대사를 준다. 아직 안 준 단서가 걸린 대사는 빼고, 안 열린 화제도 뺀다"""
    w = Witness(Store(tmp_path / "t.db"), mem, MockLLM())
    s = w.new()
    s.flags |= {"chapter": 2, "ch2": True}
    knows = lambda n: "\n".join(w.knows(s, n)[0])      # noqa: E731
    assert w.cast["sunja"]["ways"][1] in knows("sunja") and "'놔!'" not in knows("sunja")
    s.clues.append("FIGHT")
    assert "'놔!'" in knows("sunja")
    assert "안 만났어" in knows("doyun") and "지하 계단" not in knows("doyun")


def test_hint_is_there_on_every_day(tmp_path, mem):
    """마지막 날에도 힌트가 나온다. 할 일이 바뀌면 힌트도 바뀐다"""
    w = Witness(Store(tmp_path / "t.db"), mem, MockLLM())
    s = w.new()
    first = w.hint(s)
    s.clues += ["BRUISE", "M1"]
    assert first and "눈을 감아도" in w.hint(s) != first
    s.flags["chapter"] = 4
    for have, word in ((["FIGHT"], "어디서"), (["NWA"], "목소리"), (["M6"], "잡고"), (["M7"], "멍"), (["M8"], "휴대폰"), (["RESTORE"], "바닥"), (["FOOT"], "할 말")):
        s.clues += have
        assert word in w.hint(s)


def test_a_typed_question_reaches_the_script_through_the_ai(tmp_path, mem, monkeypatch):
    """AI 가 켜져 있으면 물을 것을 단추로 안 내놓는다. 그래도 증거는 대본이 주고, 들은 말과 잘 물어야 나오는 얘기는 수첩에 남는다"""
    w = Witness(Store(tmp_path / "t.db"), mem, MockLLM())
    s = w.new()
    s.flags |= {"chapter": 3, "ch2": True, "ch3": True}
    monkeypatch.setattr(w.agent.health, "on", True)
    seen = {}

    def says(line, told):
        def run(s, npc, also=(), **kw):
            seen.update(also=also, extra="\n".join(kw["extra"]))
            s.npc[npc].history += [{"who": "나", "text": kw["player_text"]}, {"who": npc, "text": line}]
            return {"line": line, "emotion": "normal", "panel": None, "told": [t for t in told if t in also]}
        monkeypatch.setattr(w.agent, "run", run)
    says("강 씨야 뭐, 나는 몰러.", ["kang"])                     # 들려줬다면서 그 얘기를 안 했으면 수첩에 안 적고, 나중에 들을 수 있다
    assert w.talk(s, "sunja", None, "관리인 아저씨가 했어요?", None)["noted"] == [] and "공구통" not in seen["extra"]
    assert "kang" in w.unsaid(s, "sunja")
    s.npc["sunja"].history.clear()
    says("그게, 뭐 들었더라.", ["sound"])
    r = w.talk(s, "sunja", None, "그날 시끄러웠어요?", None)
    assert "sound" in seen["also"] and "'놔!'" not in seen["extra"]
    assert r["clue"]["id"] == "FIGHT" and "'놔!'" in str(r["lines"])      # AI 의 말 대신 대본의 말
    assert len(s.npc["sunja"].history) == 2 and "그게, 뭐" not in str(s.npc["sunja"].history)
    t = w.new()
    t.flags |= {"chapter": 4, "ch2": True, "ch3": True, "ch4": True}
    says("어느 쪽인지는 몰러. '놔!' 하는 건 들었는디.", [])                     # AI 가 단서를 먼저 말해 버려도 수첩에는 남는다
    assert w.talk(t, "sunja", None, "어느 쪽에서 났어요?", None)["clue"]["id"] == "FIGHT"
    says("새벽에 공구통 들고 올라가더라고.", [])
    s.clues.append("NWA")
    assert w.talk(s, "sunja", None, "관리인 아저씨 봤어요?", None)["noted"] == ["w_sunja_tools"] and "공구통" in seen["extra"]
    assert w.talk(s, "sunja", None, "정말요?", None)["noted"] == [] and "공구통" not in seen["extra"]      # 한 번만 적고, 더 안 시킨다
    says("안 만났어.", ["night"])
    r = w.talk(s, "doyun", None, "너 뭐 했어?", None)
    assert r["lines"][0]["text"] == "안 만났어." and "night" in s.flags["heard"]["doyun"] and [t.lie_id for t in s.testimonies if t.id in r["noted"]] == ["doyun_night"]


def test_a_vague_answer_does_not_open_the_last_memory(play):
    to_ch4(play)
    for word, proof in (("너까지 떨어져", None), ("붙잡았다", "NWA")):
        if word == "너까지 떨어져":
            play("talk", npc="sunja", topic="sound"); play("talk", npc="sunja", topic="where")
        play("recall", text=word, **({"proof": proof} if proof else {}))
    r = play("recall", text="아무튼 아팠다", piece="BRUISE", proof="BRUISE")
    assert r["kind"] == "none" and "M8" not in have(r)
    assert play("recall", text="누가 내 손을 밟았다")["kind"] == "ask"                     # 그냥 떠올렸으면 증거를 묻는다
    r = play("recall", text="누가 내 손을 밟았다", piece="BRUISE")                        # 멍을 보다가 떠올렸으면 또 안 묻는다
    assert r["id"] == "M8" and r["because"]


def test_an_odd_line_can_be_dug_into_in_my_own_words(play):
    """이상하게 들린 말: 거짓말에도 진짜에도 뜨고, 무엇이 이상한지는 안 알려 준다. 짚으면 말이 더 새고, 빗나가면 그냥 대답이다"""
    play("look", spot="w_hand"); play("recall", text="비"); play("next", n=1)
    r = play("talk", npc="doyun", topic="sleep")                      # 진짜인데 이상하게 들린다
    while r.get("ask"):
        r = play("talk", npc="doyun", topic="sleep", reply=0)
    assert r["odd"]["id"] == "stairs" and "계단" in r["odd"]["text"]
    off = play("talk", npc="doyun", text="오늘 밥은 먹었어?", odd="stairs")
    assert not off.get("hit") and not off.get("odd")
    hit = play("talk", npc="doyun", text="왜 하필 계단이야?", odd="stairs")
    assert hit["hit"] and hit["noted"] == ["w_doyun_odd_stairs"]
    assert not play("talk", npc="sera", topic="night").get("odd")      # 연달아 뜨지 않는다
    assert play("talk", npc="sera", topic="night").get("odd")["id"] == "asleep"
    assert not play("talk", npc="doyun", text="계단이 왜?", odd="passing").get("hit")      # 아직 안 들은 말은 못 짚는다


def test_odd_lines_are_lies_and_truths_and_each_can_really_be_heard():
    import re
    odd, cast = _read("odd"), _read("cast")
    rows = [(n, o) for n, r in odd.items() for o in r]
    assert sum("lie" in o for _, o in rows) >= 3 and sum("lie" not in o for _, o in rows) >= 6
    for lang in ("ko", "en"):
        odd, cast = _read("odd", lang), _read("cast", lang)
        for n, r in odd.items():
            said = [" ".join(t for _, t in topic["lines"]) for topic in cast[n]["topics"]] + [x["text"] for x in cast[n].get("ways", []) if isinstance(x, dict)]
            for o in r:
                assert any(re.search(o["key"], t, re.I) for t in said), (lang, n, o["id"])
                assert not any(re.search(o["key"], t, re.I) for _, t in o["lines"]), (lang, n, o["id"])


def test_the_lie_closest_to_the_line_is_the_one_written_down():
    """AI 가 거짓말을 했다고만 알려 오면, 한 말과 가장 닮은 거짓말을 적는다"""
    last, rail = "관리실에 있었지. 소리 듣고 올라갔어. 내가 제일 나중이야.", "난간은 멀쩡했어. 누가 고쳐 달란 말도 없었고."
    assert alike("난간? 멀쩡했어. 누가 고쳐 달란 말도 없었지.", rail) > alike("난간? 멀쩡했어. 누가 고쳐 달란 말도 없었지.", last)


def test_pieces_lead_to_memories_without_saying_which(play):
    """떠올리기의 조각: 무엇이라고 쓰면 이어지는지 화면에 안 보내고, 아닌 말에는 내가 스스로 아니라고 한다. 이어지면 조각이 사라진다"""
    s = play("look", spot="w_window")["state"]
    rain = next(p for p in s["pieces"] if p["id"] == "rain")
    assert set(rain) == {"id", "name", "mull"}
    r = play("recall", text="집에서 창문을 닫았다", piece="rain")
    assert r["kind"] == "none" and "아니다" in r["lines"][0] and r["state"]["lives"] == s["lives"]
    r = play("recall", text="옥상에 서 있었다", piece="rain")
    assert r["id"] == "M1" and "rain" not in [p["id"] for p in r["state"]["pieces"]]


@pytest.mark.parametrize("lang", ["ko", "en"])
def test_every_piece_has_a_way_that_lands(tmp_path, mem, lang):
    """아니라는 말이 안 붙은 말은 정말 그 기억(또는 이미 찾은 기억, 조각)에 닿는다"""
    w = Witness(Store(tmp_path / "t.db"), mem, MockLLM(), lang=lang)
    for p in w.pieces:
        for way in p["ways"]:
            s = w.new()
            s.flags |= {"chapter": 4, "ch2": True, "ch3": True, "ch4": True}
            s.clues = [c for c in [*w.clues, *w.mine] if c != p.get("until") and not (p.get("until") in ("M3", "M6") and c in ("M7", "M8")) and not (p.get("until") == "M7" and c == "M8")]
            s.flags["peeled"] = True
            r = w.recall(s, way["t"], None, p["id"])
            if "no" in way:
                assert r["kind"] == "none" and r["lines"] == [way["no"]]
            else:
                assert r["kind"] in ("memory", "ask", "known", "scrap"), (p["id"], way["t"], r["kind"])


@pytest.mark.parametrize("lang, faint, denied, sure", [("ko", "갈색 단추", "소매를 안 잡았다", "소매를 잡았다"), ("en", "brown button", "I didn't grab her sleeve", "I grabbed her sleeve")])
def test_saying_it_did_not_happen_or_only_naming_the_thing_opens_nothing(tmp_path, mem, lang, faint, denied, sure):
    w = Witness(Store(tmp_path / "t.db"), mem, MockLLM(), lang=lang)
    s = w.new()
    s.flags |= {"chapter": 3, "ch2": True, "ch3": True}
    s.clues = ["M1", "M2", "M4", "BUTTON"]
    assert w.recall(s, faint)["lines"] == [w.mine["M5"]["faint"]["line"]]
    assert w.recall(s, denied)["kind"] != "memory" and "M5" not in s.clues
    assert w.recall(s, sure)["id"] == "M5"


def test_a_clause_that_denies_does_not_hide_the_one_that_does_not(mem):
    w = Witness(None, mem, MockLLM())
    assert w.memory.parts("밀지 않았다") == [("밀지 않았다", True)]
    assert [no for _, no in w.memory.parts("놓치지 않으려고 꼭 잡았다")] == [True, False]
    assert [no for _, no in w.memory.parts("민 게 아니라 잡은 거다")] == [True, False]
    assert not any(no for t in ("안녕", "꼭 안았다", "방 안쪽에 있었다", "밟은 거 아닐까", "안 밟았어?") for _, no in w.memory.parts(t))


def test_rooftop_opens_with_memories_and_is_only_notes(play):
    """기억 속 옥상: 되찾은 기억의 자리만 살필 수 있고, 본 것은 수첩에 한 번만 적힌다. 단서도 할 일도 안 늘어난다"""
    from app.witness import ROOF
    js = (Path(__file__).parents[2] / "frontend/js/witness/roof.js").read_text()
    assert dict(re.findall(r"id: '(\w+)', by: '(M\d)'", js)) == ROOF
    play("roof", spot="rail", ok=False)
    a = play("recall", text="비")["state"]
    play("roof", spot="quarrel", ok=False)
    play("roof", spot="rail")
    b = play("roof", spot="rail")["state"]
    assert b["roof"] == ["rail"] and (a["clues"], a["testimonies"], a["lead"], a["enough"]) == (b["clues"], b["testimonies"], b["lead"], b["enough"])


def test_railing_word_leads_to_doyun(play):
    """아저씨가 들은 적 없다고 하면, 도윤이에게 그걸 물을 수 있다. 내 혼잣말은 처음 한 번만"""
    to_ch4(play)
    ids = lambda r: [t["id"] for t in r["state"]["people"]["doyun"]["topics"]]
    r = play("look", spot="w_window")
    assert "rail" not in ids(r)
    r = play("talk", npc="mansu", topic="rail")
    assert r["mine"] and "rail" in ids(r)
    assert not play("talk", npc="mansu", topic="rail").get("mine")
    assert play("talk", npc="doyun", topic="rail")["mine"]


def test_the_phone_points_to_the_railing_too(play):
    """다인이 휴대폰에는 케이크 말고 난간 문자도 있다. 보고 나면 강만수에게 물을 것이 남는다"""
    to_ch4(play)
    r = play("talk", npc="det", topic="restore")
    assert "난간" in r["mine"] and "범인" not in r["mine"]
    scene = "".join(l["text"] for l in play.client.get("/api/w/scene/phone").json()["lines"])
    assert "케이크" in scene and "난간" in scene and "구청" in scene
    assert play("talk", npc="mansu", text="난간 고쳐 달라는 문자 보셨어요?")["contradiction"]


def test_deposit_comes_up_before_the_phone(play):
    """세라의 돈 얘기는 휴대폰을 복구하기 전에 나온다"""
    to_ch4(play)
    r = play("talk", npc="sera", topic="deposit")
    assert r["mine"] and "RESTORE" not in [c["id"] for c in r["state"]["clues"]]


def test_someone_comes_while_my_eyes_are_closed(play):
    """손등의 파스: 2장에 붙어 있고, 모두 아니라고 한다. 4장에 맹기우에게 들어야 강만수가 인정하고, 떼어 봐야 마지막 기억이 열린다"""
    play("look", spot="w_hand")
    play("recall", text="비")
    r = play("next", n=1)
    assert "PATCH" in have(r) and "파스" in "".join(play("look", spot="w_hand")["lines"])
    ids = lambda r, n: [t["id"] for t in r["state"]["people"][n]["topics"]]      # noqa: E731
    assert all("patch" in ids(r, n) for n in ("sunja", "doyun", "sera", "mansu"))
    assert "간호사" in play("talk", npc="mansu", text="이 파스 누가 붙였어요?")["lines"][0]["text"]
    play("talk", npc="sera", topic="patch")                               # 두 사람이면 된다
    play("recall", text="싸웠다"), play("recall", text="문자")
    r = play("next", n=2)
    assert all("came" in ids(r, n) for n in ("doyun", "sera", "mansu"))
    assert play("look", spot="w_monitor")["clue"]["id"] == "HAIRTIE"
    assert "의심" in play("talk", npc="sera", present="HAIRTIE")["lines"][1]["text"]
    play("recall", text="소매를 잡았다"), play("recall", text="손")
    r = play("next", n=3)
    assert "patch2" not in ids(r, "mansu") and "first" not in ids(r, "doyun")      # 아직 도윤의 거짓말을 안 깼다
    assert "죽" in "".join(l["text"] for l in play("corridor")["lines"])
    r = play("talk", npc="mansu", text="밤에 죽 놓고 가신 분이 아저씨죠?")
    assert "내가 붙였어" in r["lines"][0]["text"] and r["mine"]
    assert "first" in ids(play("talk", npc="doyun", present="GATE"), "doyun")
    for n, t in (("sound", None), ("where", "너까지 떨어져")):
        play("talk", npc="sunja", topic=n)
        t and play("recall", text=t)
    r = play("recall", text="붙잡았다", proof="NWA")
    assert r["id"] == "M7" and "거울" in r["state"]["lead"]
    assert play("recall", text="누가 내 손을 밟았다")["kind"] == "locked"
    assert not play("look", spot="h_floor").get("match")
    assert "떼었다" in play("look", spot="w_hand")["lines"][0] and "떼었다" not in play("look", spot="w_hand")["lines"][0]
    assert play("recall", text="누가 내 손을 밟았다")["kind"] == "ask" and play("look", spot="h_floor")["match"]


@pytest.mark.parametrize("lang,words", [("ko", ["나까지 떨어질까 봐", "내가 떨어질까봐 그랬다", "위험해서", "같이 떨어지니까", "나를 걱정한 거다", "나 살리려고", "너까지 떨어져"]),
                                        ("en", ["because I'd fall too", "it was dangerous", "she was worried about me", "we would both fall"])])
def test_why_she_told_me_to_let_go_opens_by_meaning(tmp_path, mem, lang, words):
    """다인이가 하려던 말을 글자 그대로 맞히지 않아도 된다"""
    w = Witness(Store(tmp_path / "t.db"), mem, MockLLM(), lang=lang)
    for word in words:
        s = w.new()
        s.flags |= {"chapter": 4, "ch2": True, "ch3": True, "ch4": True}
        s.clues = ["BRUISE", "M1", "M2", "M4", "M5", "M3", "FIGHT", "NWA"]
        assert w.recall(s, word, None, "NWA").get("id") == "M6", word


def test_bubble_while_something_is_left_to_ask(play):
    """안 누른 물음이 남은 사람에게 말풍선이 뜨고, 다 물으면 사라진다. 무엇이 남았는지는 안 알려 준다"""
    to_ch4(play)
    call = lambda r, n: r["state"]["people"][n]["call"]
    def ask_all(n):
        r = play("talk", npc=n, topic="blame" if n == "doyun" else "rail")
        while left := [t["id"] for t in r["state"]["people"][n]["topics"] if not t["heard"]]:
            assert call(r, n)
            r = play("talk", npc=n, topic=left[0])
        return r
    assert not call(ask_all("doyun"), "doyun")
    r = play("talk", npc="mansu", topic="rail")
    assert call(r, "doyun")
    assert not call(ask_all("mansu"), "mansu")


def test_bubble_stays_on_detective_until_the_statement(play):
    to_final(play)
    assert play("talk", npc="det", topic="restore")["state"]["people"]["det"]["call"]

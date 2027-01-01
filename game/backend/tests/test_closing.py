"""하루 마감 (app/closing.py) 과 결말 뒤의 되돌아보기 (app/lookback.py). 진짜 AI 는 부르지 않는다"""
import json
import re
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app import closing, days, lookback, weave
from app.content import load_content, load_village
from app.lang import tr
from app.llm import DEFAULT_MODEL, LLMError, MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.npc_agent import GAME_CALLS
from tests.test_village import RIGHT, Play
from tests.test_weave import flat
from tests.test_api import told

V, REAL = load_village(), load_content()
SPEC = next(b for b in V.days["beats"] if b["id"] == "v1_close")["close"]
WRITTEN = [p["lines"] for p in SPEC["pairs"]]
SECRET = [l["text"] for p in WRITTEN for l in p]
GOOD = {"tak": "이장님, 자요? 이상한 전화가 왔어.", "chunho": "그거 너구리야. 굴을 파 놨대.", "malsuk": "아이고, 비가 새네.", "jeongsik": "너구리가 굴을 파 놨대요. 나사 하나 풀린 셈이죠."}
NAMES = {n: days.people(V)[n]["name"] for n in GOOD}
RAC = "너구리야. 뒷마당에 굴을 파 놨대."


class Folk(MockLLM):
    """마을 사람들을 쓰는 가짜 AI. lines: {사람: 말 또는 오류}"""
    name = "claude"
    model = DEFAULT_MODEL

    def __init__(self, then=None, **lines):
        self.lines, self.then, self.got, self.lock = GOOD | lines, then, [], threading.Lock()

    def say(self, system, prompt, wait):
        who = next(n for n, name in NAMES.items() if f"인물 {name}이다" in system)
        with self.lock:
            self.got.append((who, system, prompt, wait))
        if self.then:
            self.then(who)
        if isinstance(self.lines[who], Exception):
            raise self.lines[who]
        return self.lines[who]


@pytest.fixture
def night(tmp_path):
    """첫날 밤이 막 끝난 판"""
    def make(llm=None, **flags):
        p = Play(tmp_path)
        p.run("v1_close")
        if flags:
            p.edit(flags={**p.store.load(p.sid).flags, **flags})
        if llm:
            p.http = TestClient(create_app(content=REAL, store=p.store, memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=llm))
        return p
    return make


def talks(p):
    return p.store.load(p.sid).nights["v1_close"]["talks"]


# ------------------------------------------------------------------ 하루 마감
def test_the_day_ends_with_who_met(night):
    p = night()
    b = p.s["beat"]
    assert (b["kind"], b["title"], b["remark"]) == ("close", "1일차 종료", "밥 두 그릇, 노크 세 번.")
    assert b["met"] == {"lead": "내가 잠든 뒤에 만난 사람들", "tail": "(우산이 모자라서 둘씩 썼다.)", "pairs": [["탁 형사", "이장"], ["말숙", "정식"]]}
    p.next()
    r = p.post("/api/beat")
    assert p.beat == "v2_morning" and [l["text"] for l in r["lines"]][0] == "둘째 날, 토요일" and [l.get("pic") for l in r["lines"][:2]] == ["", "v_hall_day"]
    p.post("/api/close", code=409)


def test_two_pairs_talk_on_their_own(night):
    ai = Folk()
    p = night(ai)
    r = p.post("/api/close")
    assert set(r) <= {"ok", "ai", "state"} and len(ai.got) == 8 and p.store.load(p.sid).flags["ai_calls"] == 8
    assert talks(p) == [[{"who": w, "text": GOOD[w]} for w in days.pair(q) * 2] for q in SPEC["pairs"]]
    p.post("/api/close")
    assert len(ai.got) == 8                              # 화면을 다시 열어도 두 번 안 부른다
    for who, system, prompt, wait in ai.got:
        assert 0 < wait <= closing.WAIT and SPEC["cast"][who]["knows"] in system
        others = set(GOOD) - {who}
        assert not any(SPEC["cast"][o]["knows"] in system for o in others if SPEC["cast"][o]["knows"] != SPEC["cast"][who]["knows"])      # 남이 아는 것은 안 받는다
        for hidden in ("스물아홉 해", "서지안", "초록 목도리", "감자 굴"):
            assert hidden not in system + prompt
    first = [g for g in ai.got if g[0] == "chunho"][0]
    assert GOOD["tak"] in first[2] and "굴을 파 놨대" in first[2] and "{" not in first[1] + first[2]


@pytest.mark.parametrize("lines, kept", [
    ({"chunho": LLMError("busy")}, [True, False]), ({"jeongsik": ""}, [False, True]), ({"tak": "나는 경찰이 아니잖아."}, [True, False]), ({"malsuk": "나한테만 안 왔어."}, [False, True]),
    ({"chunho": "국이 식었어."}, [True, False]), ({"jeongsik": "너구리 굴을 파 놨대요. " + "나" * 100}, [False, True]), ({n: "범인은 나야." for n in GOOD}, [True, True])])
def test_a_bad_pair_uses_what_is_written(night, lines, kept):
    """한 쌍이 실패하면 그 쌍만 미리 써 둔 대화다. 깃발은 늘 같다"""
    p = night(Folk(**lines))
    p.post("/api/close")
    assert [t == w for t, w in zip(talks(p), WRITTEN)] == kept and p.store.load(p.sid).flags["vc1_raccoon"] is True


def test_a_slow_night_does_not_hold_the_day(night, monkeypatch):
    monkeypatch.setattr(closing, "WAIT", 1)
    p = night(Folk(then=lambda who: time.sleep(3 if who == "chunho" else 0)))
    t = time.monotonic()
    p.post("/api/close")
    assert time.monotonic() - t < 2 and talks(p)[0] == WRITTEN[0] and talks(p)[1] != WRITTEN[1]


def test_calls_are_counted_with_the_rest(night):
    ai = Folk()
    p = night(ai, ai_calls=GAME_CALLS - 7)
    p.post("/api/close")
    assert not ai.got and talks(p) == WRITTEN and p.store.load(p.sid).flags["ai_calls"] == GAME_CALLS - 7


def test_leaving_before_they_finish(tmp_path, night):
    """AI 를 기다리는 동안 다음 날로 넘어가도 넘어간 판이 되돌아오지 않는다"""
    p = night()
    ai = Folk()
    here = Memory(days.shelf(REAL), FakeEmbedder())
    other = TestClient(create_app(content=REAL, store=p.store, memory=here, llm=MockLLM()))
    once = []
    ai.then = lambda who: who == "tak" and not once and (once.append(1), other.post("/api/next", json={"sid": p.sid, "at": "v1_close"}))
    p.http = TestClient(create_app(content=REAL, store=p.store, memory=here, llm=ai))
    p.http.post("/api/close", json={"sid": p.sid})
    s = p.store.load(p.sid)
    assert s.beat == "v2_morning" and s.nights["v1_close"]["talks"] != WRITTEN


def test_whatever_they_said_the_next_day_is_the_same(tmp_path):
    """AI 가 무엇을 썼든 둘째 날 듣는 말은 같다. 다시 물어도 같은 말이다"""
    said, words = [], lambda r: r["lines"] + told(r) + [l["text"] for l in r["after"] if l["id"] != "me"]      # noqa: E731
    for i, ai in enumerate([None, Folk(), Folk(chunho=LLMError("busy"))]):
        p = Play(tmp_path / str(i))
        p.run("v1_close")
        if ai:
            p.http = TestClient(create_app(content=REAL, store=p.store, memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=ai))
        p.post("/api/close")
        p.run("v2_day")
        said.append({n: [words(p.post("/api/extra", npc=n, topic=t)) for _ in range(2)] for n, t in (("tak", "call"), ("suncheol", "noise"), ("hyesuk", "noise"), ("chunho", "noise"), ("gapsu", "noise"))})
    assert said[0] == said[1] == said[2]
    assert said[0]["chunho"] == [["너구리라니까. 뒷마당에 굴을 파 놨대."]] * 2 and "굴을 파 놨대" in str(said[0]["hyesuk"]) and RAC in str(said[0]["tak"])


def test_a_save_from_before_did_not_hear(tmp_path):
    p = Play(tmp_path)
    p.run("v2_day")
    f = p.store.load(p.sid).flags
    p.edit(flags={k: v for k, v in f.items() if k != "vc1_raccoon"})
    assert told(p.post("/api/extra", npc="jeongsik", topic="noise")) == ["소리요? 비가 홈통에 떨어지면 그럴 때가 있어요."]
    assert told(p.post("/api/extra", npc="malsuk", topic="noise")) == ["할미는 지붕 새는 소리밖에 못 들었어."]


def test_what_they_said_stays_secret_until_the_end(tmp_path):
    """밤에 나눈 말은 결말 전에는 어떤 응답에도 없다. 결말이 어떻든"""
    ai = Folk(tak="비밀tak. 자요?", chunho="비밀chunho 너구리가 굴을 파 놨대.", malsuk="비밀malsuk. 아이고.")
    p = Play(tmp_path, picks=RIGHT)
    p.run("v1_close")
    p.http = TestClient(create_app(content=REAL, store=p.store, memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=ai))
    p.post("/api/lookback", code=409)
    p.post("/api/close")
    assert "비밀chunho" in str(talks(p))
    assert p.run()["kind"] == "end"
    mine = [t for t in SECRET if t != RAC]               # 이 한 줄은 다음 날 사람들이 똑같이 한다
    raw = "\n".join(json.dumps(json.loads(t), ensure_ascii=False) for t in p.raw)
    assert "비밀" not in re.sub("비밀(?!tak|chunho|malsuk)", "", raw) and not [t for t in mine if t in raw]
    assert '"notes"' not in raw and '"nights"' not in raw
    r = p.post("/api/lookback")["look"]
    assert "비밀chunho" in json.dumps(r, ensure_ascii=False)


# ------------------------------------------------------------------ 되돌아보기
def look(p):
    r = p.post("/api/lookback")["look"]
    assert set(r) == {"title", "moments", "night", "last"} and r["title"] == "사흘 동안 들은 말, 고른 말"
    assert [l["text"] for l in r["night"]["talk"]] == [l["text"] for l in WRITTEN[0]] and r["night"]["talk"][0]["who"] == "탁 형사"
    assert r["last"] == ["모두가 같은 말을 하면, 내가 본 것을 두고도 그 말을 따를 때가 있다.", "(동조 — 애쉬의 선 길이 실험)"]
    text = "\n".join(l for m in r["moments"] for l in m["lines"])
    assert 1 <= len(r["moments"]) <= 4 and all(m["tag"] and m["lines"] for m in r["moments"]) and not re.search(r"\{|\}|None|틀렸|맞았|수첩을 꺼낸다|수첩을 편다", text), text
    return text


def test_looking_back_from_the_empty_village(tmp_path):
    p = Play(tmp_path, words={"좋아하는 색": "[이름] 파랑"}, picks=["너구리", "펜을 내려놓는다", "이장", "창고"])
    assert p.run()["id"] == "v_fin_empty"
    t = look(p)
    assert "첫날 저녁, 「[이름] 파랑」이라고 말했다. 둘째 날 아침, 노란 이불을 받았다." in t
    assert "「너구리」를 골랐다." in t and "창고 돌 앞에서 끌린 진흙을 봤다." in t and "「이장」을 골랐다." in t


def test_looking_back_after_signing(tmp_path):
    p = Play(tmp_path, picks=["모르겠다", "이름을 쓴다"])
    assert p.run()["id"] == "v_fin_line"
    t = look(p)
    assert "그다음, 이름을 썼다." in t and "월요일, 경찰에게 「너구리 소리래요.」라고 말했다." in t and "셋째 날, 수첩에서 「" in t and "진흙" not in t


def test_starting_over_does_not_erase_what_was_chosen(tmp_path):
    p = Play(tmp_path, picks=["펜을 내려놓는다", "이장", "창고", "너구리"])
    assert p.run()["id"] == "v_fin_empty"
    had = len(p.store.load(p.sid).notes)
    p.post("/api/rewind")
    s = p.store.load(p.sid)
    assert len(s.notes) == had + 1 and s.nights and "v4_who" not in s.flags
    p.picks = RIGHT
    assert p.run()["id"] == "v_fin_rice"
    t = look(p)
    assert "처음에는 「이장」을, 다음에는 「혜숙" in t and "처음에는 「" in t.split("다음에는 「혜숙")[1]


def test_starting_over_from_a_loaded_slot(tmp_path):
    """저장 칸에서 꺼낸 판은 번호가 새로 붙는다. 되돌아가도 그 번호 그대로여야 이어진다"""
    p = Play(tmp_path, picks=["모르겠다", "이름을 쓴다"])
    assert p.run()["again"] is True
    s = p.store.load(p.sid)
    p.sid = s.sid = "from_slot"
    p.store.save(s)
    p.post("/api/rewind")
    assert p.store.load("from_slot").beat == p.beat == "v4_table" and p.post("/api/beat")


def facts(p, notes, beat="v_fin_rice", **flags):
    p.edit(notes=notes, beat=beat, flags={**p.store.load(p.sid).flags, **flags})
    return p.post("/api/lookback")["look"]


def test_someone_who_never_wavered(tmp_path):
    p = Play(tmp_path, picks=RIGHT)
    p.run()
    n = lambda k, v, t: {"key": k, "value": v, "text": t}      # noqa: E731
    base = [n("color", 0, "저, 그 색 아닌데요"), *({"key": "heard", "value": w} for w in ("chunho", "tak", "gapsu", "malsuk", "chunho")), n("noise", "knock", "누가 두드린 소리"),
            n("note", "hyesuk", "혜숙"), n("who", "hyesuk", "혜숙"), n("spot", "yard", "뒷마당")]
    r = facts(p, base)
    t = [l for m in r["moments"] for l in m["lines"]]
    assert "둘째 날, 4명에게 「너구리」라는 말을 들었다. 그날 밤에도 「누가 두드린 소리」를 골랐다." in t and "사흘 동안 고른 것은, 그때마다 내가 보고 들은 쪽이었다." in t and len(r["moments"]) == 4
    r = facts(p, [*base, {"key": "show", "value": "V_GIFT", "ok": False, "beat": "v4_say"}, {"key": "show", "value": "V_BOOK", "ok": True, "beat": "v4_say"}])
    t = [l for m in r["moments"] for l in m["lines"]]
    assert "사흘 동안 고른 것은, 그때마다 내가 보고 들은 쪽이었다." not in t and "수첩에도, 마지막 밤에도 「혜숙」을 골랐다." in t and len(r["moments"]) == 4
    r = facts(p, [m for m in base if m["key"] != "spot"] + [{"key": "show", "value": "V_GIFT", "ok": False, "beat": "v4_say"}, {"key": "show", "value": "V_BOOK", "ok": True, "beat": "v4_say"}])
    assert any(m["lines"][0].startswith("마지막 밤, 「") and "내밀었다. 그다음, 「" in m["lines"][0] for m in r["moments"])      # 자리가 남을 때만
    r = facts(p, [m for m in base if m["value"] not in ("gapsu", "malsuk")])
    assert ["둘째 날, 이장, 탁 형사에게 「너구리」라는 말을 들었다."] == [m["lines"][0] for m in r["moments"]][1:2] or r["moments"][1]["lines"][0].startswith("둘째 날, 2명에게")


def test_a_save_without_notes(tmp_path):
    """기록이 생기기 전에 끝낸 판은 되돌아보기를 건너뛴다"""
    p = Play(tmp_path, picks=RIGHT)
    p.run()
    s = p.store.load(p.sid)
    old = json.loads(s.model_dump_json())
    del old["notes"], old["nights"]
    p.store.save(type(s).model_validate(old))
    assert p.post("/api/lookback")["look"] is None


def test_letters_that_change_with_the_name():
    f = {"a": "이장", "b": "순철 할아버지", "c": "{a}"}
    assert [lookback.fill(f"「{{{k}}}」{{을/를}} 골랐다.", f) for k in "abc"] == ["「이장」을 골랐다.", "「순철 할아버지」를 골랐다.", "「{a}」를 골랐다."]


# ------------------------------------------------------------------ 다듬은 곳
def test_malsuk_comes_after_the_first_find(tmp_path):
    """회관에서 하나만 찾고 돌아와도 말숙이 온다. 둘째 날 말을 걸 수 있다"""
    p = Play(tmp_path)
    p.run("v2_hall")
    p.post("/api/answer", at=p.post("/api/beat")["ask"]["at"], pick="h_mailbag")
    p.scene()
    p.next()
    r = p.post("/api/beat")
    q = r["ask"]
    assert "t_malsuk" in [o["id"] for o in q["look"]]
    p.post("/api/answer", at=q["at"], pick="t_malsuk")
    assert p.beat == "v2_hall" and "어제 떠난 아가씨 얘기 하고 있었어? 가기 전에 우리 집에 왔었어. 아침 여섯 시 반에. 내 손을 꼭 잡고 갔지." in [l["text"] for l in r["lines"]] and r["ask"]["look"]
    assert "clock" in [t["id"] for t in p.post("/api/extra", npc="malsuk")["topics"]]


def test_the_six_long_talks_can_be_reached(tmp_path):
    """늘린 화제 여섯은 그 때에 그 사람의 화제에 있고, 말하는 사람이 다 있는 사람이다"""
    book, known = weave.book("village/talks"), days.people(V)
    assert {(n, t) for n, ts in book.items() for t in ts} == {("eunchan", "girl"), ("eunchan", "thu"), ("malsuk", "clock"), ("jeongsik", "noise"), ("chunho", "thu"), ("tak", "thu")}
    for n, ts in book.items():
        for t, (d,) in ts.items():
            assert d["lines"][0]["who"] == "me" and all(l.get("who", "me") in {*known, "me"} for l in flat(d["lines"]))
    for at, want in (("v2_day", {("eunchan", "girl"), ("jeongsik", "noise")}), ("v3_day", {("eunchan", "thu"), ("chunho", "thu"), ("tak", "thu")})):
        p = Play(tmp_path / at)
        p.run(at)
        s = p.store.load(p.sid)
        s.flags["woven"], s.clues = [], [c for c in s.clues if c not in ("V_CALLS", "V_SEEN")]
        s.flags.pop("tak_told", None)
        p.store.save(s)
        for n, t in want:
            r = p.post("/api/extra", npc=n)
            row = next((x for x in r["topics"] if x["id"] == t), None)
            assert row, (n, t, r["topics"])
            r = p.post("/api/extra", npc=n, topic=t)
            assert r["ask"] and len(r["weave"]) >= 2
            r = p.post("/api/extra", npc=n, topic=t, reply=0)
            assert r["weave"] is None or isinstance(r["weave"], list)


def test_the_close_words_are_in_both_languages():
    for lang in ("ko", "en"):
        assert all(tr(f"close.{k}", lang) for k in ("system", "open", "heard", "mine", "must"))


def test_an_instruction_is_not_a_line():
    assert closing.ORDER.search("허세 섞인 반말로, 60자 안쪽, 한두 문장.")
    assert not [l["text"] for c in (REAL, load_village()) for b in c.days["beats"] if b["kind"] == "close" for p in b["close"]["pairs"] for l in p["lines"] if closing.ORDER.search(l["text"])]

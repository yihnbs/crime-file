"""이어지는 대화 (app/weave.py): 주고받는 말 사이에 원래 있던 사실과 거짓말만 놓이고, 규칙과 수첩은 한 줄로 답할 때와 같다"""
import json

import pytest
from fastapi.testclient import TestClient

from app import days, jian, weave
from app.content import CONTENT_DIR, load_content
from app.lang import read
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import Store, new_state
from tests.test_api import finish_day
from tests.test_day1 import FORBIDDEN
from tests.test_lang import HANGUL, numbers

REAL = load_content()
BOOKS = ["talks", "witness/talks"]


@pytest.fixture
def c(tmp_path):
    return TestClient(create_app(store=Store(tmp_path / "w.db"), memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=MockLLM()))


def ask(c, sid, npc="sua", path="/api/talk", lang="ko", code=200, **kw):
    r = c.post(path, json={"sid": sid, "npc": npc, **kw}, headers={"X-Lang": lang})
    assert r.status_code == code, r.text
    return r.json()


def topic(r, tid, npc="sua"):
    return next((t for t in r["state"]["suspects"][npc]["topics"] if t["id"] == tid), None)


# ------------------------------------------------------------------ 적어 둔 글
def every():
    for name in BOOKS:
        for npc, ts in weave.book(name).items():
            for tid, talks in ts.items():
                for t in talks:
                    yield name, npc, tid, t


def flat(lines):
    for l in lines:
        yield l
        for o in l.get("ask", []):
            yield o
            yield from flat(o.get("then", []))


def test_what_is_written_follows_the_form():
    """기획이 쓴 글을 여기서 다 본다. 형식: 대본/이어지는_대화_쓰는법.md"""
    cast, clues = read("witness/cast"), REAL.clues
    flags = {l["flag"] for *_, t in every() for l in flat(t["lines"]) if "flag" in l}
    for name, npc, tid, t in every():
        where = f"{name} {npc}.{tid}"
        known = REAL.characters.get(npc) if name == "talks" else None
        old = {x["id"] for x in (known or (REAL.extras.get(npc) if name == "talks" else None) or cast[npc])["topics"]} - ({tid} if "label" in t else set())
        assert ("label" in t) != (tid in old), f"{where}: 새 화제에만 label 을 적는다"
        assert set(t) <= {"when", "lines", "again", "label", "unlock"}, where
        lines, asks = t["lines"], [l for l in t["lines"] if "ask" in l]
        assert lines[0].get("who") == "me", f"{where}: 내 말로 시작한다"
        assert 1 <= len(asks) <= 2 and all(2 <= len(l["ask"]) <= 3 for l in asks), f"{where}: 고르기는 한두 번, 고를 말은 둘이나 셋"
        assert not any("ask" in x for l in asks for o in l["ask"] for x in o.get("then", [])), f"{where}: 고른 말 안에서 또 고르지 않는다"
        long = len(lines) - len(asks)
        assert all(4 <= long + len(asks) + len(o.get("then", [])) <= 10 for l in asks for o in l["ask"]), f"{where}: 네 줄에서 여덟 줄쯤"
        if "label" in t:
            assert t.get("again") and t["unlock"]["flag"] in flags, f"{where}: 새 화제에는 again 이 있고, 어느 대화가 그 깃발을 켜야 한다"
        else:
            assert "unlock" not in t, where
        assert not any({"flag", "when"} & set(o) for l in asks for o in l["ask"]), f"{where}: 깃발과 조건은 고르는 말이 아니라 then 의 줄에"
        for l in flat(lines + t.get("again", [])):
            assert set(l) <= {"who", "ko", "en", "face", "when", "flag", "fact", "lie", "told", "ask", "then"}, f"{where}: {l}"
            if "ask" in l:
                continue
            if name == "talks":
                days.holds(l.get("when"), new_state(REAL))
            if known and ("fact" in l or "lie" in l):
                assert REAL.fact(npc, l["fact"]) if "fact" in l else REAL.lie(npc, l["lie"]), f"{where}: 없는 증언 {l}"
                continue
            if "told" in l:
                assert not known, f"{where}: told 는 조연과 목격자에게만"
                continue
            assert l["ko"] and l["en"] and not HANGUL.search(l["en"]), f"{where}: 두 언어를 다 적는다 {l}"
            assert numbers(l["ko"]) == numbers(l["en"]), f"{where}: 숫자가 다르다 {l}"
            assert l.get("who", "me") in ("me", "", npc), f"{where}: {l}"
        if not known and "label" not in t:
            assert sum("told" in l for l in lines) == 1, f"{where}: 원래 대답이 나올 자리(told)가 하나"


def test_nothing_from_later_days():
    for name, npc, tid, t in every():
        if name == "talks" and (t.get("when") or {}).get("day") == 1 or "label" in t:
            assert not FORBIDDEN.search(json.dumps(t, ensure_ascii=False)), (npc, tid)


# ------------------------------------------------------------------ 용의자
def test_a_topic_goes_back_and_forth(c):
    new = c.post("/api/new").json()
    sid = new["sid"]
    assert topic(new, "last_night") and not topic(new, "bye")
    r = ask(c, sid, choice="last_night")
    assert [l["who"] for l in r["weave"]] == ["me", "sua", "me", "sua"] and len(r["ask"]) == 3 and r["line"] is None
    assert r["weave"][1]["text"] == REAL.fact("sua", "sua_night")["text"] and r["weave"][1]["noted"] == ["sua_night"]
    assert "이사님이요" not in json.dumps(r, ensure_ascii=False)                       # 고르기 전에는 뒤의 말이 안 나간다
    assert not topic(r, "last_night")["heard"]
    r = ask(c, sid, choice="last_night", reply=1)
    assert r["ask"] is None and [l["who"] for l in r["weave"]] == ["me", "sua"] and r["weave"][0]["text"] == "나올 때 사무실에 누가 남아 있었어요?"
    assert topic(r, "last_night")["heard"] and topic(r, "bye") == {"id": "bye", "label": "나올 때 한 인사", "heard": False, "new": True}
    ask(c, sid, choice="last_night", reply=1, code=409)                                # 두 번 보내도 한 번이다
    r = ask(c, sid, choice="last_night")                                               # 다 들은 화제는 전처럼 짧게
    assert "ask" not in r and r["line"] is None and [l["who"] for l in r["weave"]] == ["me", "sua"] and r["weave"][1]["text"] == REAL.fact("sua", "sua_night")["again"]


def test_a_new_topic_opens_only_by_that_choice_and_adds_no_new_testimony(c):
    sid = c.post("/api/new").json()["sid"]
    ask(c, sid, choice="last_night")
    assert not topic(ask(c, sid, choice="last_night", reply=0), "bye")
    sid = c.post("/api/new").json()["sid"]
    ask(c, sid, choice="last_night")
    ask(c, sid, choice="last_night", reply=1)
    r = ask(c, sid, choice="bye")
    assert r["new_testimonies"] == ["sua_last_seen"]
    r = ask(c, sid, choice="bye", reply=0)
    assert topic(r, "bye")["heard"] and not topic(r, "bye")["new"]
    assert {t["id"] for t in r["state"]["testimonies"]} == {"sua_night", "sua_last_seen"}
    r = ask(c, sid, choice="bye")                                                      # 또 물으면 again
    assert r["ask"] is None and r["weave"][-1]["text"].endswith("인사만 드리고 나왔어요.")
    assert ask(c, sid, choice="victim")["weave"][-1]["text"] == REAL.fact("sua", "sua_last_seen")["again"]      # 이미 한 말로 안다


def test_the_notebook_and_trust_are_as_before(c):
    """한 줄로 답할 때와 같은 증언, 같은 신뢰도"""
    a, b = (c.post("/api/new").json()["sid"] for _ in range(2))
    ask(c, a, choice="last_night")
    woven = ask(c, a, choice="last_night", reply=0)["state"]
    plain = ask(c, b, text="어젯밤에 뭐 했어요?")["state"]                               # 직접 친 말은 전처럼 한 줄
    assert woven["testimonies"] == plain["testimonies"] and woven["npc"] == plain["npc"]


def test_leaving_in_the_middle_starts_over_without_harm(c):
    sid = c.post("/api/new").json()["sid"]
    ask(c, sid, choice="last_night")
    ask(c, sid, choice="company")
    r = ask(c, sid, choice="last_night")
    assert r["weave"][1]["text"] == REAL.fact("sua", "sua_night")["again"] and len(r["state"]["testimonies"]) == 1
    ask(c, sid, choice="last_night", reply=7, code=409)


def test_in_english(c):
    sid = c.post("/api/new", headers={"X-Lang": "en"}).json()["sid"]
    r = ask(c, sid, choice="last_night", lang="en")
    assert not HANGUL.search(json.dumps([r["weave"], r["ask"]], ensure_ascii=False))
    assert not HANGUL.search(json.dumps(ask(c, sid, choice="last_night", reply=1, lang="en")["state"]["suspects"]["sua"]["topics"]))


# ------------------------------------------------------------------ 시험용 글로: 심문실, 거짓말, 조연, 목격자
@pytest.fixture
def pen(monkeypatch, tmp_path):
    def write(name, data):
        real = weave.book
        monkeypatch.setattr(weave, "book", lambda n: {p: {t: [v] for t, v in ts.items()} for p, ts in data.items()} if n == name else real(n))
        load_content.cache_clear()
        return TestClient(create_app(store=Store(tmp_path / "p.db"), memory=Memory(days.shelf(load_content()), FakeEmbedder()), llm=MockLLM()))
    yield write
    load_content.cache_clear()


W = lambda who, ko: {"who": who, "ko": ko, "en": "x"}      # noqa: E731


def test_a_lie_in_the_middle(pen):
    c = pen("talks", {"boss": {"last_night": {"lines": [W("me", "어디요?"), {"lie": "boss_home"}, {"fact": "boss_car"}, {"ask": [W("me", "네") | {"then": [W("boss", "예")]}, W("me", "음")]}, W("boss", "끝")]}}})
    sid = c.post("/api/new").json()["sid"]
    r = ask(c, sid, "boss", choice="last_night")
    assert r["new_testimonies"] == ["boss_home"] and len(r["weave"]) == 2                # 아직 못 밝히는 사실의 자리는 그냥 지나간다
    assert [l["text"] for l in ask(c, sid, "boss", choice="last_night", reply=0)["weave"]] == ["네", "예", "끝"]


def test_a_question_in_the_room_costs_one(pen):
    c = pen("talks", {"sua": {"company": {"lines": [W("me", "회사는요?"), {"fact": "sua_work"}, {"ask": [W("me", "네"), W("me", "음")]}, W("sua", "끝")]}}})
    sid = c.post("/api/new").json()["sid"]
    finish_day(c, sid)
    c.post("/api/interrogate", json={"sid": sid, "npc": "sua"})
    assert ask(c, sid, choice="company", room="interrogation")["state"]["interro"]["left"] == 4
    assert ask(c, sid, choice="company", reply=1, room="interrogation")["state"]["interro"]["left"] == 4


def test_a_bystander_says_the_old_answer_in_the_middle(pen):
    c = pen("talks", {"guard": {"night": {"lines": [W("me", "근무는요?"), {"told": True}, {"ask": [W("me", "네"), W("me", "음") | {"then": [W("guard", "허") | {"flag": "g"}]}]}, W("guard", "끝")]},
                                "more": {"label": {"ko": "더", "en": "More"}, "unlock": {"flag": "g"}, "lines": [W("me", "더요"), W("guard", "없어요")], "again": [W("guard", "없다니까")]}}})
    sid = c.post("/api/new").json()["sid"]
    row = next(t for t in REAL.extras["guard"]["topics"] if t["id"] == "night")
    r = ask(c, sid, "guard", "/api/extra", topic="night")
    assert [l["text"] for l in r["weave"]] == ["근무는요?", *row["lines"]] and r["new_testimonies"] == ["x_guard_night"] and r["ask"] == ["네", "음"]
    ask(c, sid, "guard", "/api/extra", topic="more", code=400)
    r = ask(c, sid, "guard", "/api/extra", topic="night", reply=1)
    assert next(t for t in r["topics"] if t["id"] == "more")["new"] and next(t for t in r["topics"] if t["id"] == "night")["heard"]
    r = ask(c, sid, "guard", "/api/extra", topic="more")
    assert [l["text"] for l in r["weave"]] == ["더요", "없어요"] and next(t for t in r["topics"] if t["id"] == "more")["heard"]


def test_a_witness_topic_too(pen):
    c = pen("witness/talks", {"det": {"scene": {"lines": [W("me", "어떻게요?"), {"told": True}, {"ask": [W("me", "네") | {"then": [W("det", "예") | {"flag": "w"}]}, W("me", "음")]}, W("det", "끝")]},
                                      "more": {"label": {"ko": "더", "en": "More"}, "unlock": {"flag": "w"}, "lines": [W("me", "더요"), W("det", "없습니다")], "again": [W("det", "없습니다")]}}})
    sid = c.post("/api/w/new").json()["sid"]
    row = next(t for t in read("witness/cast")["det"]["topics"] if t["id"] == "scene")
    r = ask(c, sid, "det", "/api/w/talk", topic="scene")
    assert len(r["weave"]) == 1 + len(row["lines"]) and r["ask"] == ["네", "음"]
    r = ask(c, sid, "det", "/api/w/talk", topic="scene", reply=0)
    tops = {t["id"]: t for t in r["state"]["people"]["det"]["topics"]}
    assert tops["scene"]["heard"] and tops["more"]["new"] and [l["text"] for l in r["weave"]] == ["네", "예", "끝"]
    assert ask(c, sid, "det", "/api/w/talk", topic="more")["weave"][1]["text"] == "없습니다"
    ask(c, sid, "det", "/api/w/talk", topic="scene", reply=0, code=409)


def test_the_village_is_untouched():
    assert not set(weave.book("talks")) & set(json.loads((CONTENT_DIR / "village" / "extras.json").read_text(encoding="utf-8")))


# ------------------------------------------------------------------ 적어 두지 않은 화제: 내 질문(asks.json)과 원래 대답
def test_every_topic_has_a_question_i_say():
    """어느 날이든, 어느 대답이든 단추를 누르면 할 말이 있다. 없는 화제에 적힌 질문도 없다"""
    def cast(name, kind):
        d = read("village/days" if name == "village" else "days") if name != "witness" else {"patches": []}
        base = {"talks": lambda: read("characters") if kind == "characters" else read("extras"), "village": dict, "witness": lambda: read("witness/cast")}[name]()
        for people in [base, *(p.get(kind, {}) for p in [*d["patches"], *([jian.patch()] if name == "village" else [])])]:
            yield from people.items()
    for name, kinds in (("talks", ("characters", "extras")), ("village", ("extras",)), ("witness", ("extras",))):
        asks, seen = weave.book("asks" if name == "talks" else f"{name}/asks"), set()
        for kind in kinds:
            for npc, x in cast(name, kind):
                for t in x.get("topics", []):
                    seen.add((npc, t["id"]))
                    assert t.get("gone") or (npc, t["id"]) in {(n, k) for n in asks for k in asks[n]}, f"{name} {npc}.{t['id']}: 질문이 없다"
                seen |= {(npc, f["id"]) for f in [*x.get("facts", []), *x.get("lies", [])]} if kind == "characters" else set()
        for npc, ts in asks.items():
            for k, es in ts.items():
                assert k == "again" or (npc, k) in seen, f"{name} {npc}.{k}: 그런 화제나 대답이 없다"
                assert "when" not in es[-1], f"{name} {npc}.{k}: 마지막 것은 언제든 나온다"
                for e in es:
                    if not e["ko"]:                    # 대화 속에서 이미 물어본 것 (kim.n931)
                        continue
                    assert name == "village" or len(e["ko"]) == len(e["en"]) and not HANGUL.search(json.dumps([e["en"], e.get("again", {}).get("en")])), f"{npc}.{k}"


def test_i_ask_and_they_answer(c):
    sid = c.post("/api/new").json()["sid"]
    r = ask(c, sid, choice="company")
    assert [(l["who"], l["text"]) for l in r["weave"]] == [("me", "요즘 회사 분위기는 어때요?"), ("sua", REAL.fact("sua", "sua_work")["text"])] and "ask" not in r
    assert ask(c, sid, choice="company")["weave"][0]["text"] == "아까 하신 얘기, 한 번만 더 해 주시겠어요?"
    a, b = (ask(c, sid, "boss", choice="victim")["weave"][0]["text"] for _ in range(2))
    assert a != b                                                                      # 대답이 다르면 질문도 다르다
    r = ask(c, sid, "guard", "/api/extra", topic="night")
    assert [l["who"] for l in r["weave"]] == ["me", "guard"] * 3 and r["new_testimonies"] == ["x_guard_night"] and r["lines"] == []


def test_no_later_words_on_the_first_day(c):
    """첫날에 뜨는 화제의 질문에는 뒷날에야 아는 말이 없다"""
    sid = c.post("/api/new").json()["sid"]
    for npc in ("boss", "sua", "sunja"):
        for t in REAL.characters[npc]["topics"]:
            if not t.get("unlock"):
                mine = " ".join(l["text"] for l in ask(c, sid, npc, choice=t["id"])["weave"] or [] if l["who"] == "me")
                assert mine and not FORBIDDEN.search(mine), f"{npc}.{t['id']}: {mine}"


def test_what_goes_in_the_notebook_is_marked_on_the_last_line():
    """수첩에 적었다는 알림은 그 말을 다 듣고 나서 뜬다"""
    from app import extras
    out = {"contradiction": False, "new_testimonies": ["x"]}
    rows = [{"text": "가"}, {"text": "나"}]
    extras._mark(rows, out)
    assert "noted" not in rows[0] and rows[1]["noted"] == ["x"]

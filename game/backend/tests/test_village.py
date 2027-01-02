"""「수상한 마을」을 화면이 하는 순서대로 처음부터 결말까지 돌려 본다. 글은 content/village 에만 있다."""
import json
import re
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from app.llm import LLMError
from app import days, dig, jian, rumor, village_minds
from app.content import load_village
from app.state import GameState, Store, Testimony, new_state
from tests.test_days import Play as Base
from app.content import load_content
from app.lang import read
from app.main import callers, create_app
from app.memory import FakeEmbedder, Memory
from app.npc_agent import GAME_CALLS, contains_secret
from tests.test_suspect import DOWN, Fake, look, say
from tests.test_api import told

V = load_village()
FIRST = {"V_LETTER", "V_MOM", "V_BUS", "V_REPORT", "V_SEEN", "V_SCARF", "V_CALLS", "V_PHOTO", "V_BUNDLE", "V_GRAN", "V_GIFT", "V_BOOK", "V_STAMP", "V_OLD", "V_JIAN", "V_RUMOR"}
ENDS = {"rice": "수상한 마을 · 다 오면 먹어야지", "empty": "수상한 마을 · 빈 마을", "line": "수상한 마을 · 어서 와요"}


class Play(Base):
    """words: 직접 쓰는 말. picks: 장면에서 고를 것 (글자). 안 정한 물음은 될 때까지 다 골라 본다"""

    def __init__(self, path, words=None, picks=()):
        self.words, self.picks, self.pics, self.went = words or {}, list(picks), [], {}
        super().__init__(path, content=load_content())
        self.sid = ""
        self.sid = self.post("/api/new", case="village")["sid"]

    def post(self, path, code=200, **body):
        if path == "/api/answer" and code == 200:        # 이 시험은 맞을 때까지 골라 본다. 마을 인심이 바닥나지 않게 채운다
            s = self.store.load(self.sid)
            s.lives = 5
            self.store.save(s)
        return super().post(path, code, **body)

    def tell(self, lines):
        self.heard += [r["text"] for r in lines]
        self.pics += [r["pic"] for r in lines if "pic" in r]

    said = property(lambda self: "\n".join(self.heard))

    def scene(self, before=None):
        here = self.beat
        for _ in range(80):
            r = self.post("/api/beat")
            self.tell(r["lines"])
            ask = r["ask"]
            if not ask:
                return here
            self.heard.append(ask["text"])
            if "write" in ask:
                assert self.post("/api/answer", at=ask["at"], pick=self.words.get(ask["write"], "할머니" if ask["write"] == "닮은 사람" else "파란색"))["ok"]
            elif "look" in ask:
                self.look(ask)
                if self.beat != here:                    # 고른 것이 곁길로 데려갔다
                    return here
            elif ask["pick"]:
                for c in reversed(self.clues):
                    r = self.post("/api/answer", at=ask["at"], pick=c)
                    self.tell(r["lines"])
                    if r["ok"]:
                        break
                else:
                    raise AssertionError((here, "통하는 단서가 없다"))
            else:
                want = [o["id"] for o in ask["options"] if o["text"] in self.picks]
                for o in want or [o["id"] for o in ask["options"]]:
                    r = self.post("/api/answer", at=ask["at"], pick=o)
                    self.tell(r["lines"])
                    if r["ok"]:
                        break
        raise AssertionError((here, "장면이 안 끝난다"))

    def look(self, ask):
        here = self.beat
        for o in sorted(ask["look"], key=lambda o: o["id"] in ("out", "box", "f5", "gran") or o["id"] == "sweater" and len(ask["look"]) < 5):      # 나가는 것은 맨 나중에
            if "talk" in o:
                self.meet(o["talk"])
                if self.beat != here:
                    return
                continue
            r = self.post("/api/answer", at=ask["at"], pick=o["id"])
            self.tell(r["lines"])
            if r["ok"] or r["state"]["beat"]["id"] != here:
                return

    def meet(self, npc):
        """모든 화제를 두 번씩 묻고 가진 것을 다 내민다"""
        here = self.beat
        r = self.post("/api/extra", npc=npc)
        for t in r["topics"] * 2:
            r = self.post("/api/extra", npc=npc, topic=t["id"])
            self.heard += r["lines"]
            self.tell(r["after"])
        for c in self.clues:
            r = self.post("/api/extra", npc=npc, present={"clue": c})
            self.heard += r["lines"]
            self.tell(r["after"])
            if self.beat != here:                        # 내밀었더니 장면이 시작됐다
                return

    def touch(self, obj):
        r = self.post("/api/investigate", object=obj)
        self.heard.append(r["text"])
        self.tell(r["after"])
        ev = r["event"] or {}
        if ev.get("type") == "talk":
            self.meet(ev["npc"])
        return ev.get("type") == "scene"

    done = property(lambda self: days.ready(V, self.store.load(self.sid)))      # 화면은 모른다. 눌러 봐야 안다

    def free(self, order=None):
        """돌아다니는 낮: 열린 것을 다 눌러 보고 선 사람에게 다 말을 건다. 장면으로 들어가면 True"""
        here = self.beat
        for who in SEATS.get(self.s["beat"].get("seats"), []):
            self.meet(who)
            if self.beat != here or self.done:
                return
        for o in order or self.s["beat"]["open"]:
            if o == "gran" or self.beat != here or self.went.get((here, o), 0) > 1:      # 같은 문은 두 번까지만
                continue
            self.went[here, o] = self.went.get((here, o), 0) + 1
            if self.touch(o):
                return
        if self.beat == here and "gran" in self.s["beat"]["open"]:
            self.touch("gran")

    def run(self, until=None, stop=400):
        for _ in range(stop):
            b = self.s["beat"]
            if b["kind"] == "end" or b["id"] == until:
                return b
            if b["kind"] == "close":
                assert self.post("/api/close")["ok"]
                self.next()
                continue
            if b["kind"] == "free":
                if self.done:
                    self.next()
                    continue
                n = self.steps = getattr(self, "steps", 0) + 1
                opened = b["open"][n % len(b["open"]):] + b["open"][:n % len(b["open"])]
                self.free(opened)
                if self.s["beat"]["kind"] == "free" and self.s["beat"]["id"] == b["id"] and self.done:
                    self.next()
                continue
            self.scene()
            if self.beat == b["id"]:
                self.next()
        raise AssertionError((self.beat, "막혔다"))


EVERY = ["eunchan", "jeongsik", "malsuk", "suncheol", "gapsu", "boksun", "chunho", "tak", "hyesuk"]
SEATS = {"v1_walk": EVERY, "v2_day": ["jeongsik", "gapsu", "eunchan"], "v3_day": ["jeongsik", "malsuk", "gapsu", "suncheol", "eunchan", "boksun"], "v3_rumor": ["gapsu", "malsuk", "suncheol"], "v3_mayor": ["chunho", "eunchan"]}
RIGHT = ["펜을 내려놓는다", "혜숙", "뒷마당"]


def test_every_name_in_the_story_exists():
    assert days.problems(V) == []
    assert set(V.clues) == FIRST
    for b in V.days["beats"]:
        for o in b.get("open", []):
            assert o in V.objects, (b["id"], o)
    for i, o in V.objects.items():
        assert not o.get("enter") or any(b["id"] == o["enter"] for b in V.days["beats"]), i


@pytest.mark.parametrize("picks,end", [(RIGHT, "rice"), (["펜을 내려놓는다", "혜숙", "창고"], "empty"), (["펜을 내려놓는다", "이장", "뒷마당"], "empty"),
                                       (["펜을 내려놓는다", "갑수, 말숙, 정식, 순철", "고개 너머"], "empty"), (["펜을 든다", "이름을 쓴다"], "line"), (["펜을 든다", "내려놓는다", "혜숙", "뒷마당"], "rice")])
def test_all_the_endings(tmp_path, picks, end):
    p = Play(tmp_path, {"좋아하는 음식": "호박죽 말고 다", "어릴 때 별명": "꼬미"}, picks)
    assert p.run()["title"] == ENDS[end]
    assert set(p.clues) == FIRST
    assert ("윤선희요" in p.said) == (end == "rice")
    if end == "empty" and "혜숙" not in picks:           # 틀렸으면 누가 맞는지 말하지 않는다
        assert "…선희는, 그때" not in p.said


@pytest.mark.parametrize("color,kind", [("파란색", "some"), ("노란색", "yellow"), ("YELLOW", "yellow"), ("노란색 싫어", "some"), ("노랑은 별로", "some"), ("", "blank"), ("   ", "blank"), ("씨발", "some"),
                                        ("🌻🌻", "some"), ("\"'<b>x</b>", "some"), ("{nick}{me}", "some"), ("chunho", "some"), ("가" * 500, "some"), ("a\nb\x00", "some")])
def test_what_the_player_writes(tmp_path, color, kind):
    p = Play(tmp_path, {"좋아하는 색": color}, RIGHT)
    p.run(until="v1_room")
    s = p.store.load(p.sid)
    kept = s.flags["wrote"]["color"]
    assert s.flags["color_is"] == kind and len(kept) <= 10
    if kind == "some":
        assert f"「{kept}」? 그래, 내가 한번 찾아볼게." in p.said                   # 친 그대로. 사람 이름표나 {자리}로 읽지 않는다
        assert kept == " ".join(color.replace("\x00", "").split())[:10].strip()
    p.run(until="v3_confess")
    book = next(c["text"] for c in p.s["clues"] if c["id"] == "V_BOOK")
    assert {"some": f"내가 말한 색: 「{kept}」", "blank": "나는 색을 말한 적이 없다.", "yellow": "처음 혼자 온 여행이라고는 말한 적이 없다."}[kind] in book
    assert ("어제 내가 말한 색" in p.said) == (kind == "some")


def test_food_and_nickname_branches(tmp_path):
    p = Play(tmp_path, {"좋아하는 색": "노란색", "좋아하는 음식": "호박죽", "어릴 때 별명": ""}, RIGHT)
    p.run(until="v2_move")
    assert "혼자 하는 여행은 이번이 처음이지?" in p.said and "그럼 소담이. 이름이 벌써 귀엽네." in p.said and "만난 지 하루도 안 됐는데" in p.said
    p = Play(tmp_path, {"좋아하는 색": "노랑", "좋아하는 음식": "호박죽 말고 다", "어릴 때 별명": "x"}, RIGHT)
    p.run(until="v2_move")
    assert "호박죽이잖아. 어제 그렇게 말했잖아." in p.said


def test_answers_never_reach_the_browser(tmp_path):
    p = Play(tmp_path, picks=RIGHT)
    p.run(until="v4_where")
    for t in p.raw:
        assert not re.search(r'"(ok|need|out|culprit|when|v4_who|v4_spot|enter|flags)": ?(?!true|false)', t.replace('"ok":true', "").replace('"ok":false', "")), t[:300]
    r = p.post("/api/beat")
    assert all(set(o) == {"id", "text"} for o in r["ask"]["options"]) and len(r["ask"]["options"]) == 5
    assert "어서 와요" not in json.dumps(p.s, ensure_ascii=False) and "v_end" not in json.dumps(p.s)


def test_the_picture_comes_back_in_the_middle_of_a_scene(tmp_path):
    p = Play(tmp_path)
    p.run("v2_gran")
    r = p.post("/api/beat")
    assert r["pic"] == "v_gran" and all("box" in o for o in r["ask"]["look"])
    p.post("/api/answer", at=r["ask"]["at"], pick="gran")
    r = p.post("/api/beat")
    p.post("/api/answer", at=r["ask"]["at"], pick=1)
    assert p.post("/api/beat")["pic"] == "v_photo"


def test_the_first_evening_is_free(tmp_path):
    """눈을 뜨면 바로 걷는다. 아홉 명 모두 저마다 다른 말을 하고, 혜숙에게 방을 물어야 넘어간다"""
    p = Play(tmp_path)
    assert p.beat == "v1_stop" and p.run("v1_walk")
    hello = [p.post("/api/extra", npc=n)["lines"][0] for n in EVERY]
    assert len(set(hello)) == 9 and hello[-1] == "어서 와요. 춥죠? 밥은 먹었어요?" and not p.s["beat"]["due"]
    odd = {n: [p.post("/api/extra", npc=n, text="ㅁㄴㅇㄹ")["lines"][0] for _ in range(4)] for n in EVERY}
    assert len({t for v in odd.values() for t in v}) == 36
    assert "주운 장기말" not in str(p.post("/api/extra", npc="suncheol")["topics"])
    assert p.touch("v_bus") and p.beat == "v1_bus"
    p.scene()
    p.next()
    assert p.beat == "v1_walk" and "주운 장기말" in str(p.post("/api/extra", npc="suncheol")["topics"])
    assert p.post("/api/extra", npc="hyesuk", topic="room").get("event") is None and not p.s["beat"]["due"]      # 방만 물어서는 안 넘어간다
    assert p.post("/api/extra", npc="hyesuk", topic="enter")["event"] == {"type": "beat"}


def test_nothing_on_the_first_evening_leads_to_another_day(tmp_path):
    p = Play(tmp_path)
    p.run("v1_walk")
    for o in p.s["beat"]["open"]:
        if o != "inn":
            if p.touch(o):
                p.scene()
                p.next()
            assert p.beat == "v1_walk" and p.s["day"] == 1, o


def test_counting_the_bowls(tmp_path):
    """열한 그릇은 플레이어가 센다. 틀리면 다시 세고, 많다고 먼저 말하지 않는다"""
    p = Play(tmp_path)
    p.run("v1_dinner")
    for _ in range(20):
        q = p.post("/api/beat")
        assert "열하나다" not in str(q["lines"]) and "하나 많" not in str(q["lines"])
        ask = q["ask"]
        if ask.get("bare"):
            break
        for o in ask.get("look") or ask.get("options") or [{"id": "x"}]:
            if p.post("/api/answer", at=ask["at"], pick=o["id"])["ok"]:
                break
    assert [p.post("/api/answer", at=ask["at"], pick=n)["ok"] for n in (0, 2, 1)] == [False, False, True]


def test_an_old_save_goes_on(tmp_path):
    """대본이 바뀌기 전에 저장한 판. 줄 번호가 안 맞으니 보던 장면을 처음부터 하고, 끝까지 간다"""
    old = ["v1_stop", "v1_walk", "v1_door", "v1_room", "v1_dinner", "v1_floor", "v1_bell", "v2_morning", "v2_move", "v2_day", "v2_eve", "v2_hall", "v2_yard", "v2_gran", "v2_door", "v3_confess", "v3_go", "v3_call",
           "v3_day", "v3_cop", "v3_note", "v3_mayor", "v3_shed", "v3_bag", "v3_ground", "v4_table", "v4_say", "v4_hyesuk", "v4_where", "v4_stone", "v_end_rice"]
    p = Play(tmp_path, picks=RIGHT)
    seen, done = {}, 0
    for _ in range(400):                                 # 새 대본을 하며 토막마다 판을 떠 둔다
        seen.setdefault(p.beat, p.store.load(p.sid).model_copy(deep=True))
        b = p.s["beat"]
        if b["kind"] == "end":
            break
        if b["kind"] == "free" and not p.done:
            p.steps = getattr(p, "steps", 0) + 1
            p.free(b["open"][p.steps % len(b["open"]):] + b["open"][:p.steps % len(b["open"])])
        else:
            if b["kind"] == "scene":
                p.scene()
            if p.beat == b["id"]:
                p.next()
    for bid in old:
        if bid not in seen:
            continue
        s = seen[bid].model_copy(deep=True)
        s.flags.pop("rev")
        s.flags["looks"] = {f"{bid}:{n}": ["h_book", "a0", "l3"] for n in range(30)}
        s.at, s.sid = 7, f"old_{bid}"
        p.store.save(s)
        p.sid, p.went, p.steps = s.sid, {}, 0
        p.s = p.http.get("/api/state", params={"sid": s.sid}).json()["state"]
        for _ in range(40):                              # 그 토막을 벗어난다. 곁길은 돌아온다
            b = p.s["beat"]
            if b["id"] != bid or b["kind"] == "end":
                break
            if b["kind"] == "free" and not p.done:
                p.free()
            else:
                if b["kind"] == "scene":
                    p.scene()
                if p.beat == bid:
                    p.next()
        assert p.beat != bid, bid
        if bid in ("v1_dinner", "v3_cop"):
            assert p.run()["kind"] == "end"
        done += 1
    assert done > 25


def test_the_third_day_asks_for_the_phone_first(tmp_path):
    p = Play(tmp_path, picks=RIGHT)
    p.run(until="v3_go")
    for o in ("inn", "cop", "v_hall", "yard", "stone_gran", "bus_log", "shed"):
        r = p.post("/api/investigate", object=o)
        assert r["text"] == "정류장 옆으로 가서 상자에 적힌 번호로 전화해야겠다." and not r["event"] and not r["clue"] and not r["after"]
    assert p.post("/api/investigate", object="v_phone")["event"] == {"type": "scene"}
    assert p.beat == "v3_call"


def test_saving_and_loading(tmp_path):
    p = Play(tmp_path, {"좋아하는 색": "보라"}, RIGHT)
    p.run(until="v2_day")
    for n in (0, 2):
        assert p.http.put(f"/api/slots/{n}", json={"sid": p.sid}).status_code == 200
    rows = p.http.get("/api/slots").json()["slots"]
    assert [(r["n"], r["case"], r["state"]["beat"]["id"]) for r in rows] == [(-3, "village", "v2_day"), (2, "village", "v2_day")]
    d = p.http.post("/api/slots/2/load").json()
    p.sid, p.s = d["sid"], d["state"]
    assert p.run()["title"] == ENDS["rice"] and "내가 말한 색: 「보라」" in p.said


def test_the_other_case_is_untouched(tmp_path):
    p = Base(tmp_path, content=load_content())
    assert p.s["clues"][0]["id"] == "CALL" and p.s["beat"] is None and set(p.s["suspects"]) == set(load_content().characters)


def test_back_to_the_table_after_a_bad_ending(tmp_path):
    """나쁜 결말에서만 밥상으로 돌아간다. 그 뒤에 고르고 쓴 것은 없던 일이 되고, 다시 하면 다른 결말로 간다"""
    p = Play(tmp_path, picks=["펜을 내려놓는다", "이장", "창고"])
    p.run("v4_table")
    had = (p.clues, p.store.load(p.sid).flags)
    p.post("/api/rewind", code=409)
    assert p.run()["id"] == "v_fin_empty" and p.s["beat"]["again"] is True
    p.post("/api/rewind")
    assert p.beat == "v4_table" and (p.clues, p.store.load(p.sid).flags) == had
    p.picks = RIGHT
    assert p.run()["id"] == "v_fin_rice" and "again" not in p.s["beat"]
    p.post("/api/rewind", code=409)


def test_faces_stay_until_they_change():
    """표정은 줄마다 적혀 있고, 바뀔 때까지 이어진다. 한 줄은 지문인데 얼굴이 보인다"""
    beats = {b["id"]: b for b in V.days["beats"]}
    rows = beats["v4_hyesuk"]["lines"]
    i = next(i for i, l in enumerate(rows) if l.get("show"))
    assert (rows[i]["show"], rows[i]["face"], rows[i]["who"]) == ("hyesuk", "f3", "")
    assert {l.get("face") for l in rows[i + 1:] if l.get("who") == "hyesuk"} == {"f2"}
    assert next(l for l in rows if l.get("text") == "…아니야. 노란색이야. 노란색이라고 했어.").get("face") is None
    assert all(re.fullmatch(r"f[0-3]", l["face"]) for b in beats.values() for l in b.get("lines", []) if "face" in l)


def test_words_after_they_have_told(tmp_path):
    """털어놓은 뒤에는 전에 하던 거짓말로 돌아가지 않고, 하지 않은 말이 수첩에 적히지도 않는다"""
    p = Play(tmp_path)
    p.run("v3_day")
    p.edit(clues=[*p.clues, "V_SEEN", "V_SCARF"], flags={**p.store.load(p.sid).flags, "tak_told": True})
    ask = lambda who, **kw: p.post("/api/extra", npc=who, **kw)      # noqa: E731
    r = ask("eunchan", topic="thu")
    assert (told(r), r["face"]) == (["이 버스에 있었어요. …기다렸어요, 밤새."], 2)
    assert "일찍 잤어요" not in str([x for x in p.s["testimonies"] if x["npc"] == "eunchan"])
    assert ask("tak")["lines"] == ["진짜 112에 신고하려고 했는데, 번호를 눌렀다가 지웠어. 조금만 기다려 줘."]
    p.edit(clues=[*p.clues, "V_BUS", "V_LETTER"])
    said = [str((q["lines"] or told(q), q["after"])) for q in (ask(w, **kw) for w in ("malsuk", "gapsu", "jeongsik", "suncheol") for kw in ({}, {"topic": "thu"}, {"present": {"clue": "V_LETTER"}}))]
    assert len(set(said)) == 12 and not any("일찍 잤어요" in t or "초저녁" in t for t in said) and "잘 웃고 있지?" in said[0]
    r = ask("eunchan", present={"clue": "V_BUS"})        # 긴 장면은 한 번만. 그 뒤로는 한마디
    assert (r["event"] or {}).get("type") != "scene" and r["lines"] == ["0명이요. 지우려다가 못 지웠어요."]


@pytest.mark.parametrize("how", [{"text": "그날 지안 씨가 왔었잖아요"}, {"topic": "press"}])
def test_tak_confesses_only_when_pressed(tmp_path, how):
    """종이를 내밀면 둘러대기만 한다. 직접 친 말이나 단추로 더 따져야 털어놓는다"""
    p = Play(tmp_path)
    p.run("v3_day")
    p.edit(clues=[*p.clues, "V_REPORT"])
    assert "press" not in [t["id"] for t in p.post("/api/extra", npc="tak")["topics"]]
    r = p.post("/api/extra", npc="tak", present={"clue": "V_REPORT"})
    assert p.beat == "v3_day" and [l.get("clash") for l in r["after"]] == [None, "tak", None] and "press" in [t["id"] for t in r["topics"]]
    assert p.post("/api/extra", npc="tak", **how)["event"] == {"type": "scene"} and p.beat == "v3_tak"


def test_the_day_ends_by_itself_when_everything_is_done(tmp_path):
    """꼭 할 것이 남았으면 빈 말, 말풍선이 남은 사람이 있으면 ready (묻고 넘긴다), 다 했으면 all (저절로 넘긴다)"""
    p = Play(tmp_path)
    p.run("v2_day")
    enough = lambda: p.post("/api/extra", npc="gapsu")["state"]["enough"]      # noqa: E731
    p.edit(clues=[c for c in p.clues if c not in ("V_BOOK", "V_STAMP", "V_OLD")])
    assert enough() == ""
    p.edit(clues=[*p.clues, "V_BOOK", "V_STAMP", "V_OLD"], flags={**p.store.load(p.sid).flags, "heard": {}})
    assert enough() == "ready"

    def ask_all():
        for _ in range(4):                                      # 물으면 새로 열리는 것도 있다
            for npc in p.post("/api/extra", npc="gapsu")["state"]["calls"]:
                for t in p.post("/api/extra", npc=npc)["topics"]:
                    if not t["heard"]:
                        p.post("/api/extra", npc=npc, topic=t["id"])
        assert not p.post("/api/extra", npc="gapsu")["state"]["calls"]
    ask_all()
    assert enough() == "all"
    p.run("v3_day")
    p.edit(clues=[*p.clues, "V_BUS", "V_REPORT", "V_SEEN"], flags={**p.store.load(p.sid).flags, "tak_told": True})
    assert enough() == ""
    p.edit(clues=[*p.clues, "V_SCARF"])
    assert enough() == "ready"
    ask_all()
    assert enough() == "all"


def test_when_the_lives_run_out_you_come_back_close_by(tmp_path):
    """저녁상에서 다 꺼지면 셋째 날 처음이 아니라 저녁상부터, 적어도 세 칸으로"""
    from app import lives
    p = Play(tmp_path)
    p.run("v4_table")
    s = p.store.load(p.sid)
    assert s.check
    had = list(s.clues)
    s.lives = 0
    new = lives.back(p.store, s)
    assert (new.beat, new.clues) == ("v4_table", had) and new.lives >= 3


def test_the_goal_moves_on_as_people_tell(tmp_path):
    p = Play(tmp_path)
    p.run("v3_day")
    lead = lambda: p.post("/api/extra", npc="gapsu")["state"]["lead"]      # noqa: E731
    assert "목요일 밤" in lead()
    p.edit(clues=[*p.clues, "V_SEEN"], flags={**p.store.load(p.sid).flags, "tak_told": True})
    assert "목도리" in lead()
    p.edit(clues=[*p.clues, "V_SCARF"])
    assert "수첩" in lead()


def test_showing_the_right_thing_starts_a_scene(tmp_path):
    p = Play(tmp_path)
    p.run("v3_day")
    p.edit(clues=[*p.clues, "V_BUS"])
    assert p.post("/api/extra", npc="eunchan", present={"clue": "V_BUS"})["event"] == {"type": "scene"} and p.beat == "v3_eunchan"
    assert [r.get("clash") for r in p.post("/api/beat")["lines"]] == [None, "eunchan"]      # 둘러대는 순간 모순 발견이 뜬다
    p.scene()
    p.next()
    assert p.beat == "v3_day" and "V_SEEN" in p.clues


def test_the_hall_is_searched_by_hand(tmp_path):
    """장부는 남의 줄 둘을 견준 다음 내 줄, 사진은 닮은 사람을 직접 써서 맞혀야 한다"""
    p = Play(tmp_path)
    p.run("v2_hall")
    hall = lambda: p.post("/api/beat")["ask"]            # noqa: E731
    pick = lambda q, o: p.post("/api/answer", at=q["at"], pick=o)      # noqa: E731
    pick(hall(), "h_book")
    assert p.beat == "v2_book"
    assert [o["id"] for o in hall()["look"]] == ["l0", "l1", "l2"]
    assert [pick(hall(), o)["ok"] for o in ("l0", "l0", "l2")] == [False, False, True]
    q = hall()                                           # 두 줄을 견준 다음에야 내 줄이 나온다
    assert q["text"] == "맨 밑줄은 글씨가 아직 새것이다." and "노란 가방 아가씨" not in p.said and "V_BOOK" not in p.clues
    p.scene()
    p.next()
    assert p.beat == "v2_hall" and "V_BOOK" in p.clues
    q = hall()
    assert next(o for o in q["look"] if o["id"] == "h_book")["seen"]
    assert pick(q, "h_book")["lines"][0]["text"] == "서랍이 잠겨 있다. 열쇠는 이장 앞치마 주머니에 있다." and p.beat == "v2_hall"
    pick(hall(), "h_photo")
    assert hall()["write"] == "닮은 사람" and "gran" not in json.dumps(hall())      # 답은 화면에 안 보낸다
    assert [pick(hall(), o)["ok"] for o in ("", "이장님", "말숙 할머니")] == [False] * 3 and "V_OLD" not in p.clues
    assert pick(hall(), "복순 할머니")["ok"]
    p.scene()
    p.next()
    pick(hall(), "h_mailbag")
    p.scene()
    p.next()
    pick(hall(), "out")
    assert "v2_mal" in p.store.load(p.sid).flags


@pytest.mark.parametrize("spot", ["yard", "cop"])
def test_a_side_scene_in_the_evening_comes_back_to_the_evening(tmp_path, spot):
    """둘째 날 저녁에 뒷마당이나 파출소에 들렀다 나와도 낮으로 안 돌아간다"""
    p = Play(tmp_path)
    p.run("v2_eve")
    s = p.store.load(p.sid)
    s.flags.pop("v2_cop_in", None)
    p.store.save(s)
    p.post("/api/investigate", object=spot)
    assert p.beat == "v2_" + spot
    p.scene()
    p.next()
    assert p.beat == "v2_eve"


def test_the_second_evening_is_quiet(tmp_path):
    """저녁에는 낮 사람들이 없고 네 곳만 열린다. 낮에 들른 파출소는 창문만 보이고, 안 들렀으면 들어간다"""
    p = Play(tmp_path)
    p.run("v2_eve")
    assert p.s["beat"]["open"] == ["gran", "cop", "yard", "v_phone"] and "seats" not in p.s["beat"]
    flags = p.store.load(p.sid).flags
    p.edit(flags={**flags, "v2_cop_in": True})
    r = p.post("/api/investigate", object="cop")
    assert r["text"] == "창문에 불이 켜져 있다. 트로트가 나온다." and not r["event"] and p.beat == "v2_eve"
    p.edit(flags={k: v for k, v in flags.items() if k != "v2_cop_in"})
    assert p.post("/api/investigate", object="cop")["event"] == {"type": "scene"} and p.beat == "v2_cop"


def test_showing_the_wrong_thing_on_the_third_day(tmp_path):
    """증거마다 안 보여 주는 까닭이 다르고, 사람마다 하는 말이 다르다"""
    p = Play(tmp_path)
    p.run("v3_day")
    p.edit(clues=[*p.clues, "V_BUS", "V_REPORT", "V_SEEN", "V_SCARF"], flags={k: v for k, v in p.store.load(p.sid).flags.items() if k != "tak_told"})

    def show(who, c):
        r = p.post("/api/extra", npc=who, present={"clue": c})
        return (r["lines"] or [x["text"] for x in r["after"]])[0]
    later = "아직 말하지 않기로 했다. 도로 넣는다."
    assert len({show(w, "V_BUS") for w in EVERY if w != "eunchan"} | {later}) == 9
    for c in ("V_GIFT", "V_STAMP", "V_MOM"):
        assert len({show(w, c) for w in EVERY}) == 1 and show("tak", c) != later
    assert show("eunchan", "V_SEEN") == later and show("chunho", "V_SEEN").startswith("은찬 씨한테")
    assert show("malsuk", "V_SCARF") == later and show("hyesuk", "V_SCARF").startswith("말숙 할머니가")
    assert show("boksun", "V_REPORT") == "글은 안 보여." and show("gapsu", "V_REPORT").startswith("누가 편지를 숨겼는지")
    before = show("tak", "V_SCARF")
    p.edit(clues=[*p.clues, "V_CALLS"], flags={**p.store.load(p.sid).flags, "tak_told": True})
    assert before.startswith("목도리?") and show("tak", "V_SCARF").startswith("내가 하라고")
    assert show("chunho", "V_SEEN").startswith("은찬이한테") and show("chunho", "V_CALLS").startswith("…그건 넣어 둬")


def test_everyone_in_a_scene_has_a_place_to_stand():
    js = (Path(__file__).parents[2] / "frontend/js/office3d/village.js").read_text()
    for b in V.days["beats"]:
        assert not b.get("seats") or re.search(rf"^  {b['seats']}: \[|^SEATS\.{b['seats']} = ", js, re.M), b["id"]


def test_every_scene_picture_exists():
    from pathlib import Path
    at = Path(__file__).parents[2] / "frontend/assets/village"
    named = set(re.findall(r'"pic": "(\w+)"', json.dumps(V.days)))
    assert "v_table" in named and all((at / f"{n}.png").exists() for n in named)


def test_every_sound_in_the_script_exists():
    """대본(days.json)이 부르는 소리는 전부 js/audio.js 에 있다. 없는 이름이면 아무 소리도 안 나고 지나간다"""
    root = Path(__file__).resolve().parents[2]
    script = (root / "backend/content/village/days.json").read_text()
    code = (root / "frontend/js/audio.js").read_text()
    names = set(re.findall(r'"sfx": "(\w+)"', script))
    assert {"knock_under", "knock_mine", "knock_door", "bell_far"} <= names
    assert [n for n in names if not re.search(rf"^  {n}\(", code, re.M)] == []


# 조사할 것이 화면에서 차지하는 네모 (640×360, js/office3d/scene.js 의 bounds). 건물이나 물건을 옮기면 다시 잰다
BOX = {"yard": (221, 155, 258, 178), "v_mail": (333, 157, 350, 187), "v_sign": (353, 110, 391, 189), "v_phone": (289, 128, 333, 182), "sot": (106, 264, 151, 301), "cat": (42, 158, 58, 168),
       "laundry": (68, 145, 113, 174), "pyeong": (236, 285, 301, 310), "pot": (579, 150, 597, 178), "board": (260, 133, 304, 187), "jang": (178, 140, 222, 194), "v_bus": (391, 102, 500, 216),
       "bus_log": (455, 168, 468, 180), "stone_gran": (18, 190, 54, 205), "stone_cop": (521, 173, 556, 196)}


def test_nobody_stands_in_front_of_what_can_be_searched():
    """돌아다니는 날마다: 사람이 조사할 것을 절반 넘게 가리지 않고, 그것이 잡히는 빈자리가 있다 (js/world.js 의 pick 과 같은 셈)"""
    js = (Path(__file__).parents[2] / "frontend/js/office3d/village.js").read_text()
    num = r"(-?[\d.]+)"
    place = js[js.index("export const PLACE = {"):js.index("/** 안내 글씨가 붙는 곳")]
    spots = {m[0]: tuple(map(float, m[1:])) for m in re.findall(rf"id: '(\w+)', x: {num}, y: {num}, r: {num}", place)}
    walls = [tuple(map(float, m)) for m in re.findall(rf"\[{num}, {num}, {num}, {num}\]", place)]
    seats = {m[0]: [(p, float(x), float(y)) for p, x, y in re.findall(rf"at\('(\w+)', {num}, {num}", m[1])] for m in re.findall(r"^  (v\d_\w+): \[(.*)\],", js, re.M)}
    assert set(spots) == set(BOX)

    def picked(x, y, folk, things):
        """그쪽을 보고 섰을 때 잡히는 것"""
        best = {}
        for look in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            near = []
            for id, tx, ty, r, man in things:
                far = ((tx - x) ** 2 + (ty - y) ** 2) ** .5
                front = 1 if far < 3 else ((tx - x) * look[0] + (ty - y) * look[1]) / far
                if far < r * ((.7 if front < -.2 else 1) if man else 1 + .3 * max(0, front)):
                    near.append((far / r * (.7 if man else 1) * (1.25 - .5 * front), id))
            if near:
                best[min(near)[1]] = 1
        return best

    for b in V.days["beats"]:
        if b["kind"] != "free":
            continue
        folk = seats.get(b.get("seats"), [])
        assert folk or not b.get("seats"), b["id"]
        looks = [s for s in b["open"] if s in spots]
        things = [(i, *spots[i][:2], spots[i][2] + 2, False) for i in looks] + [(p, x, y, 22, True) for p, x, y in folk]
        free = [(x, y) for x in range(4, 317, 2) for y in range(66, 177, 2)
                if not any(x + 2 > a and x - 2 < c and y > e and y - 1 < f for a, e, c, f in walls) and not any(abs(px - x) < 12 and abs(py - y) < 6 for _, px, py in folk)]
        got = set().union(*(picked(x, y, folk, things) for x, y in free))
        for i in looks:
            x0, y0, x1, y1 = BOX[i]
            cells = [(x0 + (x1 - x0) * (u + .5) / 20, y0 + (y1 - y0) * (v + .5) / 20) for u in range(20) for v in range(20)]
            hid = sum(any(abs(cx - 16 - 1.9 * x) < 11 and -48 < cy - 180 - 1.17 * (y - 87) < 3 for _, x, y in folk) for cx, cy in cells) / 400
            assert hid <= .5, (b["id"], i, hid)
            assert i in got, (b["id"], i)


def test_who_comes_with_a_light():
    """돌을 밀 때 오는 불빛은 넷이고, 혜숙은 없다. 오는 사람은 다 처음부터 맵에 있다"""
    b = next(b for b in V.days["beats"] if b["id"] == "v4_push")
    js = (Path(__file__).parents[2] / "frontend/js/office3d/village.js").read_text()
    row = re.search(r"^  v4_push: .*", js, re.M)[0]
    comes = [t["come"] for l in b["lines"] for a in l.get("ask", []) for t in a["then"] if "come" in t]
    assert set(comes[-1]) == {"gapsu", "eunchan", "jeongsik", "suncheol"} and set(comes[0]) <= set(comes[-1])
    assert all(f"'{p}'" in row for p in comes[-1]) and "hyesuk" not in row


def test_the_police_box_window_is_dark_in_the_evening(tmp_path):
    p = Play(tmp_path)
    s = p.store.load(p.sid)
    s.day = 2
    for clues, pic in (([], "v_cop"), (["V_BOOK", "V_STAMP", "V_OLD"], "v_cop_eve")):
        s.clues = clues
        days.enter(V, s, "v2_cop")
        days.play(V, s)
        assert days.scenery(V, s) == pic


# ------------------------------------------------------------------ 직접 친 말에 AI 가 답한다 (app/village_minds.py). 가짜 AI 라 돈이 안 든다
MINDS = json.loads((Path(__file__).resolve().parents[1] / "content" / "village" / "minds.json").read_text(encoding="utf-8"))
ODD = "우주선 궤도 계산"                                   # 어느 화제에도 안 걸리는 말


def talker(tmp_path, *turns):
    """마을에 AI(가짜)를 켠 판"""
    llm = Fake(*turns)
    app = create_app(content=load_content(), store=Store(tmp_path / "ai.db"), memory=Memory(load_content(), FakeEmbedder()), llm=llm)
    web, store = TestClient(app), Store(tmp_path / "ai.db")
    sid = web.post("/api/new", json={"case": "village"}).json()["sid"]

    def tell(npc="chunho", text=ODD, lang="ko", **kw):
        r = web.post("/api/extra", json={"sid": sid, "npc": npc, "text": text, **kw}, headers={"X-Lang": lang})
        assert r.status_code == 200, r.text
        return r.json()

    def put(**kw):
        s = store.load(sid)
        for k, v in kw.items():
            setattr(s, k, {**s.flags, **v} if k == "flags" else v)
        store.save(s)
    return NS(tell=tell, put=put, load=lambda: store.load(sid), llm=llm)


def reply(line, **kw):
    return [say(line, **{"sources": [{"claim": "c", "from": "me"}]} | kw)]


def blanks(npc):
    return V.extras[npc]["blank"]


def test_typed_words_are_answered_by_the_agent_and_change_nothing(tmp_path):
    g = talker(tmp_path, [look()], reply("국만 안 타면 살 만해.", reveals=["c_town"]))
    before = g.load()
    r = g.tell()
    assert r["lines"] == ["국만 안 타면 살 만해."] and r["new_testimonies"] == [] and r["ai"]["state"] == "on"
    after = g.load()
    assert after.flags.pop("ai_calls") == 2 and after.flags.pop("ai_talk")["chunho"]["history"][-1]["text"] == "국만 안 타면 살 만해."
    assert after.flags.pop("hearts") == {}                  # 마음이 움직였다고 알린 사람
    assert after.flags.pop("heard") == {"chunho": []}       # 화제 목록을 만들 때 늘 생기는 빈 칸
    assert after == before                                  # 대화 기록과 AI 횟수 말고는 그대로
    assert [t["name"] for t in g.llm.kw["tools"]] == ["search_memory", "check_statements", "reply"]


@pytest.mark.parametrize("flags", [{}, {"tak_told": True}])
@pytest.mark.parametrize("day,clues", [(1, []), (2, []), (3, ["V_MOM"]), (3, ["V_SEEN", "V_SCARF", "V_CALLS"])])
def test_nothing_closed_reaches_the_prompt(day, clues, flags):
    s = GameState(sid="x", day=day, clues=clues, flags=flags)
    for npc, p in MINDS["people"].items():
        ch = village_minds.character(MINDS, s, npc)
        hidden = ch["facts"][-1]["keywords"]
        given = [ch["persona"], *ch["unknown"], *ch["press"], *(f["text"] for f in ch["facts"][:-1]), *(x["statement"] for x in ch["lies"]), *(m["text"] for m in ch["memories"])]
        for text in given + [ch["scripted"]["deflect"], *ch["deflects"]]:
            assert not contains_secret(text, ch["facts"][-1:]) or npc == "tak" and "족제비" in text, (day, clues, npc, text, [w for w in hidden if w.replace(" ", "") in text.replace(" ", "")])
        shut = {f["text"] for f in p["facts"]} - {f["text"] for f in ch["facts"]}
        assert not any(t in "\n".join(given) for t in shut)


def test_the_whole_prompt_has_no_secret(tmp_path):
    g = talker(tmp_path, [look(), look("check_statements")], reply("글쎄."))
    for npc in MINDS["people"]:
        g.llm.turns[:] = [[look(), look("check_statements")], reply("글쎄.")]
        g.llm.sent.clear()
        g.tell(npc)
        sent = str([g.llm.kw["system"], *g.llm.sent])
        assert not contains_secret(sent, village_minds.character(MINDS, g.load(), npc)["facts"][-1:]) or npc == "tak", npc


def test_a_secret_in_the_answer_is_thrown_away_at_once(tmp_path):
    g = talker(tmp_path, reply("딸이 있어."))
    line = g.tell()["lines"][0]
    assert line != "딸이 있어." and line in blanks("chunho") and g.load().flags["ai_calls"] == 1


def test_two_sentences_at_most(tmp_path):
    g = talker(tmp_path, reply("하나야. 둘이야. 셋이야."))
    assert g.tell()["lines"] == ["하나야. 둘이야."]


def test_words_that_never_reach_the_model(tmp_path):
    g = talker(tmp_path, reply("글쎄."))
    r = g.tell("boksun", "밤에 무슨 소리 들으셨어요?")
    assert r["lines"] == ["밥부터 먹어. 밥 먹고 얘기해."]
    g.put(day=2)
    r = g.tell("chunho", "그 선물 상자 누구 거예요 " + ODD)
    assert r["lines"] == [] and r["after"][0]["id"] is None and "함부로" in r["after"][0]["text"]
    assert g.llm.sent == [] and "ai_calls" not in g.load().flags


def test_without_an_answer_it_is_the_usual_blank(tmp_path):
    g = talker(tmp_path, DOWN)
    r = g.tell()
    assert r["lines"] == blanks("chunho")[:1] and r["ai"]["state"] == "lost" and g.load().flags["ai_calls"] == 1 and "ai_talk" not in g.load().flags
    g.put(flags={"ai_calls": GAME_CALLS})
    assert g.tell()["lines"] == blanks("chunho")[1:2] and g.load().flags["ai_calls"] == GAME_CALLS


def test_topics_and_english_do_not_call_the_model(tmp_path):
    g = talker(tmp_path, reply("글쎄."))
    label = g.tell("chunho", ODD, lang="en")
    assert label["lines"] == blanks("chunho")[:1]
    topic = label["topics"][0]["id"]
    r = g.tell("chunho", None, topic=topic)
    assert r["lines"] or r["after"] or r.get("weave")
    assert g.llm.sent == []


def test_a_broken_lie_is_not_told_again(tmp_path):
    old = "태워 드렸어요. 첫차에요."
    g = talker(tmp_path, reply(old))
    g.put(day=3, clues=["V_SEEN"], flags={"ai_talk": {"eunchan": {"history": [{"who": "은찬", "text": old}]}}})
    assert g.tell("eunchan")["lines"][0] != old
    assert "같이 가기로 했는데" in str(g.llm.sent) and g.llm.sent


def test_typed_words_are_not_guessed_when_the_agent_can_answer(tmp_path):
    """이름을 부른 화제만 대본으로. 나머지는 비슷해 보여도 그 사람이 스스로 답한다"""
    g = talker(tmp_path, reply("간장에 찍어 먹어!"))
    assert g.tell("gapsu", "제일 맛있게 먹는 방법은 뭐예요?")["lines"] == ["간장에 찍어 먹어!"]


def test_he_remembers_what_the_buttons_made_him_say(tmp_path):
    g = talker(tmp_path, reply("글쎄."))
    topic = g.tell("gapsu", "여기는 뭐가 맛있어요?")
    said = topic["lines"] or [w["text"] for w in topic["weave"] if w["who"] == "gapsu"]
    assert said and not g.llm.sent
    g.tell("gapsu")
    assert said[0] in str(g.llm.sent)


def test_the_bus_stop_and_the_thud_have_set_answers(tmp_path):
    g = talker(tmp_path, reply("글쎄."))
    assert "밥부터" in g.tell("boksun", "밤에 쿵 하는 거 났어요?")["lines"][0]
    g.put(day=3)
    assert "우편" in g.tell("chunho", "정류장에 계셨죠? 저 봤어요.")["lines"][0] and g.llm.sent == []


def test_quotes_in_the_lookback_were_really_said():
    data = json.dumps([{k: v for k, v in V.days.items() if k != "lookback"}, V.extras, V.objects], ensure_ascii=False)
    quotes = [q for m in V.days["lookback"]["moments"] for l in m["lines"] for q in re.findall(r"에게 「([^」{]+)」", l["text"])]
    assert quotes and not [q for q in quotes if q not in data]


# ------------------------------------------------------------------ 상장 전야의 조연도 아는 만큼은 스스로 답한다 (content/extra_minds.json)
def aide_game(tmp_path, *turns):
    from app.content import load_content as ipo
    llm, store = Fake(*turns), Store(tmp_path / "ipo.db")
    web = TestClient(create_app(content=ipo(), store=store, memory=Memory(days.shelf(ipo()), FakeEmbedder()), llm=llm))
    sid = web.post("/api/new", json={}).json()["sid"]
    return NS(llm=llm, store=store, sid=sid, tell=lambda npc, lang="ko", **kw: web.post("/api/extra", json={"sid": sid, "npc": npc, **kw}, headers={"X-Lang": lang}).json())


def test_the_guard_answers_typed_words_from_what_is_open_only(tmp_path):
    g = aide_game(tmp_path, [look()], reply("볼펜 아직 잘 나와요."))
    assert g.tell("guard")["typed"] is True and g.tell("guard", lang="en")["typed"] is False
    r = g.tell("guard", text=ODD)
    assert r["lines"] == ["볼펜 아직 잘 나와요."] and r["new_testimonies"] == []
    sent = str([g.llm.kw["system"], *g.llm.sent])
    assert "밤새 자리 안 비웠습니다" in sent and "형사" in sent and "마을" not in sent
    assert "10시쯤에 30분" not in sent and "임원 카드" not in sent      # 안 깨진 거짓말, 아직 안 열린 화제는 안 간다


def test_after_the_lie_breaks_the_guard_knows_he_was_caught(tmp_path):
    g = aide_game(tmp_path, [look()], reply("네."))
    s = g.store.load(g.sid)
    s.flags["xbroken"] = {"guard": ["guard_desk"]}
    g.store.save(s)
    g.tell("guard", text=ODD)
    sent = str(g.llm.sent)
    assert "10시쯤에 30분" in sent and "밤새 자리 안 비웠습니다" not in sent


def test_an_aide_who_puts_something_away_makes_me_stop_asking(tmp_path):
    g = aide_game(tmp_path, reply("벌써 집어넣었어요.", put_away="순찰 일지"))
    r = g.tell("guard", text="그 종이 좀 보여 주세요 " + ODD)
    assert r["after"][-1]["id"] == "me" and "순찰 일지" in r["after"][-1]["text"] and r["state"]["pages"]["people"]["guard"]["kept"] == ["순찰 일지"]


def test_without_ai_there_is_no_box_to_type_in(tmp_path):
    p = Play(tmp_path)
    assert p.post("/api/extra", npc="chunho")["typed"] is False


def test_an_aide_thinks_before_answering_about_evidence(tmp_path):
    """정해 둔 대답이 없는 증거를 내밀면 '잘 모르겠네요' 대신 스스로 답한다. AI 가 없거나 정해 둔 대답이 있으면 대본대로"""
    g = aide_game(tmp_path, [look()], reply("이사님이 늘 쓰시던 거네요."))
    s = g.store.load(g.sid)
    s.clues += ["W1", "K6"]
    g.store.save(s)
    assert "안 찍으면" in str(g.tell("guard", present={"clue": "K6"})) and not g.llm.sent
    r = g.tell("guard", present={"clue": "W1"})
    assert r["lines"] == ["이사님이 늘 쓰시던 거네요."] and not r["contradiction"]


# ------------------------------------------------------------------ 마을 사람마다 따로 있는 서랍 (content/village/memories.json)
OWN = json.loads((Path(__file__).resolve().parents[1] / "content" / "village" / "memories.json").read_text(encoding="utf-8"))["people"]


def drawer(mem, npc, **kw):
    s = GameState(sid="a", **kw)
    ch = village_minds.character(MINDS, s, npc)
    return village_minds._Drawer(mem, npc, [m["text"] for m in ch["memories"]], ch["facts"][-1]["keywords"])


def test_everyone_has_a_drawer_of_their_own():
    mem = Memory(load_content(), FakeEmbedder())
    assert set(OWN) == set(MINDS["people"])
    for npc, p in OWN.items():
        assert len(p["rows"]) >= 15 and p["never"] and {"인적사항", "성격", "이웃", "하루"} <= {r["kind"] for r in p["rows"]}, npc
        mine = {r["text"] for r in p["rows"]} | {m["text"] for m in MINDS["people"][npc]["memories"]}
        got = drawer(mem, npc, day=3, clues=["V_SEEN", "V_SCARF", "V_CALLS"], flags={"tak_told": True}).recall(p["rows"][0]["text"], "a")
        assert got[0]["text"] == p["rows"][0]["text"] and {m["text"] for m in got} <= mine, npc


def test_a_closed_memory_stays_closed_even_when_it_is_in_the_drawer():
    mem = Memory(load_content(), FakeEmbedder())
    row = next(r["text"] for r in OWN["chunho"]["rows"] if "소금을 덜" in r["text"])
    assert row in [m["text"] for m in drawer(mem, "chunho", day=3, clues=["V_CALLS"]).recall(row, "a")]
    assert row not in [m["text"] for m in drawer(mem, "chunho", day=3).recall(row, "a")]      # 다른 판에서 이미 넣어 둔 글이라도


def test_talk_is_kept_in_the_drawer_for_this_game_only(tmp_path):
    mem = Memory(load_content(), FakeEmbedder())
    d = drawer(mem, "gapsu", day=1)
    d.remember("gapsu", "a", "손님이 귤을 싫어한다고 했다")
    d.remember("gapsu", "a", "손님이 떡을 달라고 했다")            # 아직 닫힌 낱말이 든 말은 도로 꺼내지 않는다
    said = lambda sid: [m["text"] for m in d.recall("귤 싫어한다고 했다", sid)]      # noqa: E731
    assert "손님이 귤을 싫어한다고 했다" in said("a") and "손님이 떡을 달라고 했다" not in said("a") and "손님이 귤을 싫어한다고 했다" not in said("b")
    mem.copy("a", "b")
    assert "손님이 귤을 싫어한다고 했다" in said("b")
    mem.forget("a")
    assert "손님이 귤을 싫어한다고 했다" not in said("a") and "손님이 귤을 싫어한다고 했다" in said("b")


def test_the_same_story_is_not_told_twice_when_words_are_typed(tmp_path):
    g = talker(tmp_path, reply("아까 말한 그대로야."))
    g.put(day=2)
    first = g.tell("gapsu", "앞에 살던 아가씨")
    assert g.load().flags["heard"]["gapsu"] and not g.load().flags.get("ai_calls")      # 처음에는 정해진 얘기
    assert g.tell("gapsu", "앞에 살던 아가씨")["lines"] == ["아까 말한 그대로야."] != first["lines"]


def test_no_key_is_written_twice():
    """같은 이름이 두 번 있으면 뒤엣것만 남아서, 엉뚱한 글이 AI 에게 간다"""
    def once(pairs):
        keys = [k for k, _ in pairs]
        assert len(keys) == len(set(keys)), {k for k in keys if keys.count(k) > 1}
        return dict(pairs)
    for f in (Path(__file__).resolve().parents[1] / "content").rglob("*.json"):
        json.loads(f.read_text(encoding="utf-8"), object_pairs_hook=once)


def test_foreign_letters_never_reach_the_screen(tmp_path):
    g = talker(tmp_path, reply("국이 味 좋아."), reply("국이 忠 좋아."))
    assert g.tell()["lines"][0] in blanks("chunho")


def test_a_line_cut_at_a_quote_loses_only_that_sentence():
    from app.npc_agent import whole
    assert whole("12층 화장실이야, 아니 화장실이야. 거기서.") == "12층 화장실이야. 거기서."      # 고쳐 말한다면서 같은 말을 또 한 것
    assert whole("난 몰러. 다투는 소리 나고 '놔!'") == "난 몰러."
    for line in ("'놔!' 하고 소리가 났지.", "다투는 소리 나고 '놔!'", 'I heard it. She yelled "Let go!"'):
        assert whole(line) == line


@pytest.mark.parametrize("pick, first", [("문을 연다", "문을 여니 일곱 명이 비를 맞고"), ("가만히 있는다", "문을 여니 일곱 명이 흠뻑 젖어")])
def test_the_door_stays_shut_until_the_player_opens_it(tmp_path, pick, first):
    """둘째 날 밤, 안 연다고 고르면 이야기를 다 들은 뒤에 스스로 열 때까지 문이 닫혀 있다. 날은 사람들이 돌아간 뒤에 바뀐다"""
    p = Play(tmp_path, picks=[pick])
    p.run("v3_confess")
    assert p.s["day"] == 2
    p.heard.clear()
    p.run("v3_morning")
    doors = [h for h in p.heard if h.startswith("문을 여니")]
    assert len(doors) == 1 and doors[0].startswith(first)
    assert (p.heard.index(doors[0]) > next(i for i, h in enumerate(p.heard) if "에취" in h)) == (pick != "문을 연다")
    assert p.s["day"] == 3 and "셋째 날, 일요일" not in p.said


def test_bubbles_over_people_with_buttons_left():
    """상장 전야도 같다: 안 누른 물음이 남은 사람 머리 위에만 말풍선이 뜨고, 다 물으면 사라진다"""
    c = load_content()
    s = new_state(c)
    s.flags["heard"] = {"guard": [t["id"] for t in c.extras["guard"]["topics"]]}
    s.flags["asked"] = {"sua": [t["id"] for t in c.characters["sua"]["topics"]]}
    up = callers(c, s)
    assert "owner" in up and "boss" in up and not {"guard", "sua", "jiho"} & set(up)


# ------------------------------------------------------------------ 지안의 기억 (app/jian.py)
MEMORY = read("village/jian")["people"]


def test_every_villager_has_one_memory_that_counts_itself():
    assert set(MEMORY) == set(EVERY)
    for n, p in MEMORY.items():
        line = " ".join(p["lines"])
        assert re.search(p["keys"], line) and len(p["lines"]) == 1 and line.count(". ") + line.count("! ") <= 1, n
        s = fresh(2)
        first = village_minds.character(MINDS, s, n)
        assert p["hint"] in first["persona"] and line not in first["persona"] and not re.search(p["keys"], p["hint"]), n      # 처음에는 첫마디만 안다
        s.flags["jian_hint"] = [n]
        who = village_minds.character(MINDS, s, n)
        assert line in who["persona"] and not contains_secret(line, who["facts"][-1:]), n
    for n, p in MEMORY.items():                              # 남의 얘기로 세지 않는다
        assert not any(re.search(p["keys"], " ".join(q["lines"])) for m, q in MEMORY.items() if m != n), n


def test_first_words_count_however_you_asked():
    """「어디로 갔어요?」처럼 물어도 첫마디가 나왔으면 그다음에는 속에 있는 얘기를 한다"""
    for n, p in MEMORY.items():
        s = fresh(2)
        assert jian.first(s, n, "요즘 어떻게 지내요?", "글쎄, 모르겠네.") is None and not jian.deep(s, n), n
        assert jian.first(s, n, "그 언니는 어디로 갔어요?", p["hint"]) and jian.deep(s, n), n


def test_words_he_said_become_things_to_bring_up(tmp_path):
    """꺼낼 얘기: 물음은 짧은 낱말로, 방금 들은 대답에 정말 나온 낱말만 더 붙는다"""
    for n, p in MEMORY.items():                              # 첫마디에는 속얘기로 이어지는 낱말이 꼭 하나 있다
        assert dig.found("village", n, p["hint"])[0]["word"] in p["hint"], n
    assert not dig.found("village", "malsuk", "밥은 먹었니?") and not dig.found("village", "gapsu", "나 갑수야!")
    g = talker(tmp_path, reply(MEMORY["jeongsik"]["hint"]))
    g.put(day=2, at=0, beat="v2_day")
    first = g.tell("jeongsik", "앞에 살던 아가씨랑 친했어요?")
    assert first["dig"] == [{"word": "이상한 걸", "say": "이상한 게 뭐였어요?", "show": "이상한 것"}]
    assert all(len(w) <= 10 for w in read("dig")["words"].values())


def test_asking_about_a_neighbour_is_not_asking_about_her():
    s = fresh(2)
    assert not jian.about(s, "chunho", "혜숙 아주머니는 어떤 분이에요?") and jian.about(s, "chunho", "혜숙 아주머니가 그 아가씨랑 친했어요?")


def test_a_memory_is_heard_only_by_asking(tmp_path):
    """AI 가 켜져 있으면 단추로 안 나온다. 대답에 그 얘기가 들어 있어야 적힌다"""
    g = talker(tmp_path, reply("글쎄, 좋은 애였지."), reply(MEMORY["malsuk"]["hint"]), reply(MEMORY["malsuk"]["lines"][0]), reply(MEMORY["malsuk"]["lines"][0]))
    g.put(day=2, at=0, beat="v2_day", lives=3)
    first = g.tell("malsuk", "안녕하세요")
    assert "jian" not in {t["id"] for t in first["topics"]} and not g.load().flags.get("jian")
    hint = g.tell("malsuk", "앞에 살던 아가씨랑 친했어요?")
    assert not g.load().flags.get("jian") and read("village/jian")["more"] in [r["text"] for r in hint["after"]]
    got = g.tell("malsuk", "왜 속상해했어요? 더 얘기해 주세요")
    assert g.load().flags["jian"] == ["malsuk"] and "V_JIAN" in g.load().clues and g.load().lives == 4
    assert MEMORY["malsuk"]["after"] in [r["text"] for r in got["after"]]
    assert "jian" in {t["id"] for t in got["topics"]}        # 들은 뒤에는 단추로 다시 들을 수 있다
    again = g.tell("malsuk", "그 얘기 또 해 주세요")
    assert g.load().flags["jian"] == ["malsuk"] and g.load().lives == 4 and not again["after"]


def test_without_ai_a_memory_is_a_button(tmp_path):
    g = Play(tmp_path / "b.db")
    s = g.store.load(g.sid)
    s.day, s.beat, s.at = 2, "v2_day", 0
    g.store.save(s)
    r = g.post("/api/extra", npc="gapsu")
    assert "jian" in {t["id"] for t in r["topics"]} and "gapsu" in callers(V, g.store.load(g.sid))
    g.post("/api/extra", npc="gapsu", topic="jian")
    assert g.store.load(g.sid).flags["jian"] == ["gapsu"]
    assert "감자" in next(c for c in g.post("/api/extra", npc="gapsu")["state"]["clues"] if c["id"] == "V_JIAN")["text"]


# ------------------------------------------------------------------ 소문 내기 (app/rumor.py)
RUMOR = read("village/rumor")


def fresh(day):
    s = new_state(load_content())
    s.day, s.flags = day, {"case": "village"}
    return s


class Gossip:
    """사람마다 정해 둔 것을 그대로 부른다. 오류를 넣으면 그 차례에 끊긴다"""
    def __init__(self, *turns):
        self.turns, self.seen = list(turns), []

    def investigate(self, system, brief, tools, use, done, turns, last, nudge=None, until=None, watch=None):
        t = self.turns.pop(0)
        self.seen.append((system, brief, tools[-1]["input_schema"]["properties"]))
        if isinstance(t, Exception):
            raise t
        for args in t if isinstance(t, list) else [t]:
            use("decide", {"why": "그냥", "choice": "전한다", "to": "소담", "line": "", "kind": "다른 말"} | args)
            watch(None, 0)
        if not done():
            raise LLMError("x")


HEALTH = NS(on=True, ok=lambda: None)


def spread(text, *turns, to="gapsu", live=True):
    s = fresh(3)
    s.flags.update(rumor_to=to, wrote={"rumor": text} if text else {})
    llm = Gossip(*turns)
    rumor.spread(s, llm, NS(on=live, ok=lambda: None))
    return s, llm


@pytest.mark.parametrize("text,kind", [("편지가 나왔대요", "thing"), ("누가 찾아온대요", "body"), ("노란 걸 주웠어요", "thing"), ("밤에 사람을 봤어요", "body"), ("배고파요", "other"), ("", "body")])
def test_a_rumor_is_sorted_and_always_spreads(text, kind):
    s, _ = spread(text, live=False)
    assert s.flags["rumor_is"] == kind and [r["who"] for r in s.flags["rows"]["rumor"]] == ["gapsu", "malsuk", "suncheol"]
    assert s.flags["wrote"]["rumor_last"] == s.flags["rows"]["rumor"][-1]["text"] and not s.flags.get("ai_calls") and "gossip" not in s.flags


def test_each_villager_decides_where_the_rumor_goes():
    s, llm = spread("배고파요", {"to": "은찬", "line": "소담이가 배고프대!", "kind": "물건"}, {"to": "말숙", "line": "밥을 세 그릇 먹는대요."}, {"to": "소담", "line": "소담아, 밥집 차린다며?"})
    got = [rumor.hop(s, n, llm, HEALTH) for n in range(4)]
    assert [(r["who"], r["to"], r["over"]) for r in got[:3]] == [("gapsu", "eunchan", False), ("eunchan", "malsuk", False), ("malsuk", "me", True)] and got[3] == got[2]
    assert s.flags["wrote"]["rumor_last"] == "소담아, 밥집 차린다며?" and s.flags["rumor_is"] == "thing" and "rumor_kept" not in s.flags
    (_, first, a), (_, second, b), (_, _, c) = llm.seen
    assert "배고파요" in first and "갑수에게서" in second and "소담이가 배고프대!" in second and "배고파요" not in second
    assert "소담" not in a["to"]["enum"] and "갑수" not in b["to"]["enum"] and set(c["to"]["enum"]) == {"순철", "정식", "소담"}      # 이미 전한 사람에게는 안 돌아간다
    assert rumor.hop(s, 0, llm, HEALTH) == got[0]                     # 다시 물어도 같은 소문이다


def test_a_rumor_can_stop_with_someone_who_keeps_it():
    s, llm = spread("배고파요", {"to": "순철", "line": "배고프대!"}, {"choice": "혼자 안다"})
    assert rumor.hop(s, 1, llm, HEALTH)["keep"] and s.flags["rumor_kept"] and s.flags["wrote"]["rumor_last"] == "배고프대!"
    s, llm = spread("배고파요", {"to": "순철", "line": "배고프대!"}, OSError("끊김"))
    assert rumor.hop(s, 1, llm, HEALTH)["over"]                       # 도중에 끊겨도 이야기는 이어진다


def test_a_rumor_never_says_what_it_must_not():
    bad = {"to": "순철", "line": "선희가 범인이래!"}
    s, _ = spread("배고파요", [bad, bad | {"line": "배고프대!"}])
    assert s.flags["gossip"]["log"][0]["line"] == "배고프대!"
    for turn in ([bad, bad], OSError("끊김")):
        s, _ = spread("배고파요", turn)
        assert "gossip" not in s.flags and s.flags["rumor_script"] and s.flags["wrote"]["rumor_last"] == RUMOR["lines"]["other"][-1]


def test_i_walk_around_while_the_rumor_goes():
    s, llm = spread("배고파요", {"to": "은찬", "line": "배고프대!"}, {"choice": "혼자 안다"})
    b = next(b for b in V.days["beats"] if b["id"] == "v3_rumor")
    s.beat, s.at = "v3_rumor", next(i for i, l in enumerate(b["lines"]) if "write" in l) + 1
    ask = days.question(V, s, days.play(V, s)[1])
    assert ask == {"at": s.at, "gossip": True} and days.answer(V, s, ask["at"], 0)["hop"] == 0
    assert days.answer(V, s, ask["at"], 1)["hop"] == 1 and rumor.hop(s, 1, llm, HEALTH)["keep"]
    for wrong in (9, -1, "x"):
        with pytest.raises(KeyError):
            days.answer(V, s, ask["at"], wrong)
    assert days.answer(V, s, ask["at"], "end")["ok"]
    rows, ask = days.play(V, s)
    assert ask is None and [r["text"][:6] for r in rows] == ["얘기가 여기서"[:6]]


def test_i_stop_myself_from_saying_police():
    s, _ = spread("경찰에 신고했어요", live=False)
    assert s.flags["rumor_held"] and s.flags["wrote"]["rumor"] == RUMOR["blank"]


def test_every_kind_of_rumor_makes_someone_move():
    b = next(b for b in V.days["beats"] if b["id"] == "v3_watch")
    for o in next(l for l in b["lines"] if l.get("count"))["look"]:
        assert {l["when"]["is"]["rumor_is"] for l in o["then"] if "when" in l} == set(RUMOR["sort"].values()), o["id"]


def test_kind_words_open_a_heart_and_it_lasts(tmp_path):
    """마음은 그 사람이 답하면서 정한다. 쌓이면 혼잣말로 한 번 알려 주고, 속얘기와 저녁상에 이어진다"""
    from app import rise
    warm = [reply(x, trust_delta=8) for x in ("고마워, 아가.", "하루 종일 콩을 골랐지.", "그래, 여기 앉아.")]
    g = talker(tmp_path, *warm, reply("흥.", trust_delta=-10), reply("듣기 싫어.", trust_delta=-10))
    g.put(day=2, at=0, beat="v2_day")
    row = read("village/jian")["heart"]["open"]["row"].format(name="말숙 할머니가")
    told = [[r["text"] for r in g.tell("malsuk", x)["after"]] for x in ("할머니 손이 따뜻해요", "오늘 힘드셨죠", "제가 옆에 있을게요")]
    assert [row in t for t in told] == [False, True, False]
    s = g.load()
    assert village_minds.heart(s, "malsuk") == "open" and not village_minds.heart(s, "gapsu")
    assert MEMORY["malsuk"]["lines"][0] in village_minds.character(MINDS, s, "malsuk")["persona"]
    assert read("village/jian")["heart"]["open"]["table"] in rise._system(s, "malsuk") and read("village/jian")["heart"]["open"]["table"] not in rise._system(s, "gapsu")
    g.tell("malsuk", "할머니 거짓말쟁이")
    assert village_minds.heart(g.load(), "malsuk") is None      # 막말을 하면 도로 식는다


def test_the_board_shows_only_what_i_heard():
    """마을 사람들 판: 들은 말만 붙고, 거짓말은 내가 알아낸 뒤에만 줄이 그어진다"""
    from app import records
    s = fresh(1)
    assert set(records.folk(s)) == set(EVERY) and not any(p["rows"] for p in records.folk(s).values())
    s = fresh(3)
    s.testimonies = [Testimony(id="v_family", npc="chunho", text="대대로 여기 살았지.")]
    assert records.folk(s)["chunho"]["rows"] == [{"text": "할머니가 우리 어머니야.", "truth": None}]
    s.clues.append("V_LETTER")
    assert records.folk(s)["chunho"]["rows"][0]["truth"]


def test_every_board_row_waits_for_something_real():
    text = json.dumps(V.days, ensure_ascii=False) + json.dumps(read("village/extras"), ensure_ascii=False)
    for rows in (v["rows"] for k, v in read("village/folk").items() if k != "//"):
        for r in rows:
            for w in (r["when"], r.get("cut") or {}):
                for k, v in w.items():
                    if k == "said" and v.startswith("x_"):
                        _, npc, topic = v.split("_")
                        assert topic in text and npc in EVERY
                    elif k in ("said", "flag", "clue"):
                        assert f'"{v}"' in text, v


def test_answers_are_written_one_way():
    """한 대답에 글자 줄과 {who, text} 줄이 섞이면 그 화제를 고를 때 서버가 멈춘다"""
    def mixed(d, at=""):
        if isinstance(d, dict):
            for k, v in d.items():
                if k in ("lines", "again", "react", "greet") and isinstance(v, list) and len({type(x) for x in v}) > 1:
                    yield f"{at}/{k}"
                yield from mixed(v, f"{at}/{k}")
        elif isinstance(d, list):
            for i, v in enumerate(d):
                yield from mixed(v, f"{at}/{i}")
    root = Path(__file__).parents[1] / "content"
    assert not [(f.name, at) for f in root.rglob("*.json") for at in mixed(json.loads(f.read_text(encoding="utf-8")))]

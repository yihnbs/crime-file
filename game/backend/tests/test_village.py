"""「수상한 마을」을 화면이 하는 순서대로 처음부터 결말까지 돌려 본다. 글은 content/village 에만 있다."""
import json
import re
from pathlib import Path

import pytest

from app import days
from app.content import load_village
from app.state import GameState, Store
from tests.test_days import Play as Base
from app.content import load_content

V = load_village()
FIRST = {"V_LETTER", "V_MOM", "V_BUS", "V_REPORT", "V_SEEN", "V_SCARF", "V_CALLS", "V_PHOTO", "V_BUNDLE", "V_GRAN", "V_GIFT", "V_BOOK", "V_STAMP", "V_OLD"}
ENDS = {"rice": "수상한 마을 · 다 오면 먹어야지", "empty": "수상한 마을 · 빈 마을", "line": "수상한 마을 · 어서 와요"}


class Play(Base):
    """words: 직접 쓰는 말. picks: 장면에서 고를 것 (글자). 안 정한 물음은 될 때까지 다 골라 본다"""

    def __init__(self, path, words=None, picks=()):
        self.words, self.picks, self.pics, self.went = words or {}, list(picks), [], {}
        super().__init__(path, content=load_content())
        self.sid = ""
        self.sid = self.post("/api/new", case="village")["sid"]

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
                assert self.post("/api/answer", at=ask["at"], pick=self.words.get(ask["write"], "파란색"))["ok"]
            elif "look" in ask:
                self.look(ask)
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
        for o in sorted(ask["look"], key=lambda o: o["id"] in ("out", "box", "f5") or o["id"] == "sweater" and len(ask["look"]) < 5):      # 나가는 것은 맨 나중에
            if "talk" in o:
                self.meet(o["talk"])
                continue
            r = self.post("/api/answer", at=ask["at"], pick=o["id"])
            self.tell(r["lines"])
            if r["ok"]:
                return

    def meet(self, npc):
        """모든 화제를 두 번씩 묻고 가진 것을 다 내민다"""
        r = self.post("/api/extra", npc=npc)
        for t in r["topics"] * 2:
            r = self.post("/api/extra", npc=npc, topic=t["id"])
            self.heard += r["lines"]
            self.tell(r["after"])
        for c in self.clues:
            r = self.post("/api/extra", npc=npc, present={"clue": c})
            self.heard += r["lines"]
            self.tell(r["after"])

    def touch(self, obj):
        r = self.post("/api/investigate", object=obj)
        self.heard.append(r["text"])
        self.tell(r["after"])
        ev = r["event"] or {}
        if ev.get("type") == "talk":
            self.meet(ev["npc"])
        return ev.get("type") == "scene"

    def free(self, order=None):
        """돌아다니는 낮: 열린 것을 다 눌러 보고 선 사람에게 다 말을 건다. 장면으로 들어가면 True"""
        here = self.beat
        for who in SEATS.get(self.s["beat"].get("seats"), []):
            self.meet(who)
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
            if b["kind"] == "free":
                if b["due"]:
                    self.next()
                    continue
                n = self.steps = getattr(self, "steps", 0) + 1
                opened = b["open"][n % len(b["open"]):] + b["open"][:n % len(b["open"])]
                self.free(opened)
                if self.s["beat"]["kind"] == "free" and self.s["beat"]["id"] == b["id"] and b.get("due"):
                    self.next()
                continue
            self.scene()
            self.next()
        raise AssertionError((self.beat, "막혔다"))


SEATS = {"v1_walk": [], "v2_day": ["jeongsik", "gapsu", "eunchan"], "v3_day": ["jeongsik", "malsuk", "gapsu", "suncheol", "eunchan", "boksun"], "v3_mayor": ["chunho", "eunchan"]}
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
                                       (["펜을 내려놓는다", "어른 넷", "고개 너머"], "empty"), (["펜을 든다", "이름을 쓴다"], "line"), (["펜을 든다", "내려놓는다", "혜숙", "뒷마당"], "rice")])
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
    p.run(until="v1_walk")
    s = p.store.load(p.sid)
    kept = s.flags["wrote"]["color"]
    assert s.flags["color_is"] == kind and len(kept) <= 10
    if kind == "some":
        assert f"「{kept}」…." in p.said                   # 친 그대로. 사람 이름표나 {자리}로 읽지 않는다
        assert kept == " ".join(color.replace("\x00", "").split())[:10].strip()
    p.run(until="v3_confess")
    book = next(c["text"] for c in p.s["clues"] if c["id"] == "V_BOOK")
    assert {"some": f"내가 말한 색: 「{kept}」", "blank": "나는 색을 말한 적이 없다.", "yellow": "처음 혼자 온 여행이라고는 말한 적이 없다."}[kind] in book
    assert ("저, 그 색 아닌데요." in p.said) == (kind == "some")


def test_food_and_nickname_branches(tmp_path):
    p = Play(tmp_path, {"좋아하는 색": "노란색", "좋아하는 음식": "호박죽", "어릴 때 별명": ""}, RIGHT)
    p.run(until="v2_move")
    assert "혼자 하는 여행은 이번이 처음이지?" in p.said and "「소담이」 일어났네!" in p.said and "만난 지 하루도 안 됐는데" in p.said
    p = Play(tmp_path, {"좋아하는 색": "노랑", "좋아하는 음식": "호박죽 말고 다", "어릴 때 별명": "x"}, RIGHT)
    p.run(until="v2_move")
    assert "호박죽 달라고는 안 했는데요" in p.said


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
    assert p.beat == "v1_stop"
    r = p.post("/api/beat")
    assert r["pic"] == "" and "v_stop" in [l.get("pic") for l in r["lines"]] and r["ask"]["write"]
    p.post("/api/answer", at=r["ask"]["at"], pick="파랑")
    assert p.post("/api/beat")["pic"] == "v_stop"


def test_the_third_day_asks_for_the_phone_first(tmp_path):
    p = Play(tmp_path, picks=RIGHT)
    p.run(until="v3_go")
    for o in ("inn", "cop", "v_hall", "yard", "stone_gran", "bus_log", "shed"):
        r = p.post("/api/investigate", object=o)
        assert r["text"] == "상자에 적힌 번호부터 걸어 본다." and not r["event"] and not r["clue"] and not r["after"]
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
    assert next(l for l in rows if l.get("text") == "…노란색이야.").get("face") is None
    assert all(re.fullmatch(r"f[0-3]", l["face"]) for b in beats.values() for l in b.get("lines", []) if "face" in l)


def test_words_after_they_have_told(tmp_path):
    """털어놓은 뒤에는 전에 하던 거짓말로 돌아가지 않고, 하지 않은 말이 수첩에 적히지도 않는다"""
    p = Play(tmp_path)
    p.run("v3_day")
    p.edit(clues=[*p.clues, "V_SEEN", "V_SCARF"], flags={**p.store.load(p.sid).flags, "tak_told": True})
    ask = lambda who, **kw: p.post("/api/extra", npc=who, **kw)      # noqa: E731
    r = ask("eunchan", topic="thu")
    assert (r["lines"], r["face"]) == (["이 버스에 있었어요. …기다렸어요, 밤새."], 2)
    assert "일찍 잤어요" not in str([x for x in p.s["testimonies"] if x["npc"] == "eunchan"])
    assert ask("tak")["lines"] == ["1, 1, 2. …눌렀다가 지웠어. 조금만 기다려."]
    for who in ("malsuk", "gapsu", "jeongsik", "suncheol"):
        assert ask(who)["after"][0]["text"].endswith("잘 웃고 있지?")
        assert ask(who, topic="thu")["after"][0] | {"who": ""} == {"id": "gapsu", "who": "", "text": "넷이서 떡 쪘지. 저녁까지는 일찍 잔 걸로 할게.", "face": "f1"}


def test_the_ledger_opens_once(tmp_path):
    p = Play(tmp_path)
    p.run("v2_hall")
    q = p.post("/api/beat")
    assert "말숙이도 조금 있으면 와." in str(q["lines"])
    look = lambda: [r["text"] for r in p.post("/api/answer", at=q["ask"]["at"], pick="h_book")["lines"]]      # noqa: E731
    assert look() and look() == ["서랍이 잠겨 있다. 열쇠는 이장 앞치마 주머니에 있다."]


def test_every_scene_picture_exists():
    from pathlib import Path
    at = Path(__file__).parents[2] / "frontend/assets/village"
    named = set(re.findall(r'"pic": "(\w+)"', json.dumps(V.days)))
    assert "v_table" in named and all((at / f"{n}.png").exists() for n in named)


def test_malsuk_can_be_met_before_the_evening(tmp_path):
    """장부, 우편 가방, 액자를 다 보고 나가려 하면 말숙이 들어온다. 말을 걸 수 있고, 한 번 더 나가야 나간다"""
    p = Play(tmp_path)
    p.run("v2_hall")
    at = p.post("/api/beat")["ask"]["at"]
    for o in ("h_book", "h_mailbag", "h_photo", "out"):
        p.post("/api/answer", at=at, pick=o)
    r = p.post("/api/beat")
    assert r["lines"][0]["text"].startswith("말숙 할머니가 들어온다") and r["ask"]["at"] != at
    assert "malsuk" in [o.get("talk") for o in r["ask"]["look"]]
    p.post("/api/answer", at=r["ask"]["at"], pick="out")
    assert p.post("/api/beat")["ask"] is None


def test_every_sound_in_the_script_exists():
    """대본(days.json)이 부르는 소리는 전부 js/audio.js 에 있다. 없는 이름이면 아무 소리도 안 나고 지나간다"""
    root = Path(__file__).resolve().parents[2]
    script = (root / "backend/content/village/days.json").read_text()
    code = (root / "frontend/js/audio.js").read_text()
    names = set(re.findall(r'"sfx": "(\w+)"', script))
    assert {"knock_under", "knock_mine", "knock_door", "bell_far"} <= names
    assert [n for n in names if not re.search(rf"^  {n}\(", code, re.M)] == []

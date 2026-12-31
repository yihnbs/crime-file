"""2, 3일차 뼈대. 시험용 내용(fixtures/days_trial.json)으로 1일차 끝부터 결말까지 돌려 본다. 진짜 대본은 여기 없다."""
import json
from dataclasses import replace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import days
from app.content import load_content
from app.llm import MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.state import GameState, Store, Testimony, new_state
from tests.test_api import told

TRIAL = json.loads((Path(__file__).parent / "fixtures" / "days_trial.json").read_text(encoding="utf-8"))
TRIAL_CONTENT = replace(load_content(), days=TRIAL)
NEED = {"there": ["Z4"], "did": ["Z5"], "call": ["Z6", "Z7"]}


class Play:
    """화면이 하는 것과 같은 순서로 서버를 부른다"""

    def __init__(self, path, content=TRIAL_CONTENT):
        self.store, self.content = Store(path / "d.db"), content
        self.http = TestClient(create_app(content=content, store=self.store, memory=Memory(days.shelf(content), FakeEmbedder()), llm=MockLLM()))
        self.sid, self.heard, self.raw = "", [], []
        self.post("/api/new")
        self.sid = self.s["sid"]

    def post(self, path, code=200, **body):
        r = self.http.post(path, json={"sid": self.sid, **body})
        assert r.status_code == code, (path, body, r.text)
        out = r.json()
        self.raw.append(r.text)
        if out.get("state"):
            self.s = out["state"]
        return out

    beat = property(lambda self: self.s["beat"]["id"] if self.s.get("beat") else None)
    clues = property(lambda self: [c["id"] for c in self.s["clues"]])

    def next(self):
        return self.post("/api/next", at=self.beat, met=next(iter((self.s["beat"] or {}).get("meet", [])), None))

    def edit(self, **kw):
        s = self.store.load(self.sid)
        for k, v in kw.items():
            setattr(s, k, v)
        self.store.save(s)

    def end_day1(self):
        self.idle()
        assert self.post("/api/end_day")["event"] == {"type": "autopsy"}

    now = property(lambda self: days.at(self.content, self.store.load(self.sid)))
    must = property(lambda self: (days.beat(self.content, self.store.load(self.sid)) or self.content.days.get("day1", {})).get("must", []))

    def idle(self, skip=None):
        """그날 꼭 할 것만 화면에서 하듯이 하나씩 한다. skip: 이것 하나는 안 한다"""
        for m in self.must:
            if m["id"] != skip:
                self.fulfil(m["when"]) if "when" in m else None      # when 이 없는 것은 말을 거는 것 (next 가 한다)

    def fulfil(self, when):
        when = when["any"][0] if "any" in when else when
        (kind, v), = when.items()
        now = self.now
        if kind == "looked":
            return [self.see(o) for o in v]
        if kind == "told":
            return [self.hear(n, t) for n, t in v.items()]
        assert kind == "clue", when
        if v in self.clues:
            return
        for o, x in now.objects.items():
            if x.get("clue") == v:
                return self.see(o)
        n, t = next((n, t["id"]) for n, x in now.extras.items() for t in x["topics"] if t.get("clue") == v or f"'give': '{v}'" in str(t.get("then")) or f"'give': ['{v}'" in str(t.get("then")))
        self.hear(n, t)

    def see(self, o):
        assert self.now.objects[o].get("place", "office") in ((self.s["beat"] or {}).get("places") or self.content.places), o      # 갈 수 있는 곳에 있다
        assert self.post("/api/investigate", object=o)["event"] == ({"type": "beat"} if days.due(self.now, self.store.load(self.sid)) else None)

    def hear(self, npc, topic):
        """화제를 골라 끝까지 듣는다"""
        path, key, rows = ("/api/talk", "choice", "choices") if npc in self.now.characters else ("/api/extra", "topic", "topics")
        assert topic in [t["id"] for t in self.post(path, npc=npc)[rows]], (npc, topic)      # 화제 단추가 떠 있다
        r = self.post(path, npc=npc, **{key: topic})
        while r.get("ask"):
            r = self.post(path, npc=npc, reply=0, **{key: topic})

    def scene(self, choose=None):
        """장면 하나를 끝까지. 물음에는 통할 때까지 하나씩 다 골라 본다"""
        here = self.beat
        for _ in range(60):
            r = self.post("/api/beat")
            self.heard += [l["text"] for l in r["lines"]]
            if not r["ask"]:
                self.next()
                return
            ask = r["ask"]
            self.edit(lives=5)                            # 틀린 것까지 다 눌러 보는 시험이다. 칸이 주는 것은 test_lives.py 가 본다
            for p in self.clues if ask["pick"] else [o["id"] for o in ask["options"]]:
                got = self.post("/api/answer", at=ask["at"], pick=p)
                self.heard += [l["text"] for l in got["lines"]]
                if not got["ok"]:
                    self.edit(lives=5)
                if got["ok"]:
                    break
            else:
                raise AssertionError(f"{here}: 아무것도 안 통한다")
        raise AssertionError(f"{here}: 안 끝난다")

    def until(self, beat):
        """그날 꼭 할 것만 하고 넘어간다"""
        for _ in range(60):
            if self.beat == beat:
                return
            if self.s["beat"] and self.s["beat"]["kind"] == "scene":
                self.scene()
            else:
                if self.s["beat"] and self.s["beat"]["kind"] == "free":
                    self.idle()
                self.next()
        raise AssertionError((beat, self.beat))


@pytest.fixture
def p(tmp_path):
    game = Play(tmp_path)
    game.end_day1()
    return game


# ------------------------------------------------------------------ 조건과 덮어쓰기
def test_conditions():
    s = new_state(TRIAL_CONTENT)
    s.day, s.beat, s.flags = 2, "b", {"x": True, "who": "jiho", "asked": {"sua": ["victim"]}, "heard": {"kim": ["night"]}}
    s.npc["boss"].contradicted, s.clues = ["boss_out"], ["CALL", "P1"]
    s.flags["xbroken"] = {"owner": ["owner_same"]}
    s.interrogated = {"1": "sua"}
    s.testimonies = [Testimony(id="x", npc="boss", text="집에 있었다", lie_id="boss_home")]
    yes = [None, {}, {"day": 2}, {"from": 1}, {"beat": "b"}, {"clue": "P1"}, {"clue": ["P1", "CALL"]}, {"flag": "x"}, {"broken": "boss_out"}, {"broken": "owner_same"},
           {"is": {"who": "jiho"}}, {"not": {"clue": "K9"}}, {"any": [{"clue": "K9"}, {"flag": "x"}]}, {"interrogated": {"1": "sua"}}, {"told": {"sua": "victim", "kim": "night"}}, {"told": {"kim": None}}, {"said": "boss_home"}]
    no = [{"day": 1}, {"from": 3}, {"beat": ["a"]}, {"clue": ["P1", "K9"]}, {"flag": ["x", "y"]}, {"broken": "boss_home"}, {"is": {"who": "sua"}}, {"not": {"flag": "x"}}, {"any": []},
          {"day": 2, "clue": "K9"}, {"interrogated": {"1": "boss"}}, {"told": {"sua": "night"}}, {"told": {"boss": None}}, {"said": "boss_out"}]
    assert [w for w in yes if not days.holds(w, s)] == [] and [w for w in no if days.holds(w, s)] == []
    with pytest.raises(ValueError):                       # 오타가 '늘 참'이 되면 정답이 일찍 샌다
        days.holds({"cleu": "K9"}, s)


def test_day_one_is_untouched_and_other_days_are_merged():
    s = new_state(TRIAL_CONTENT)
    base = load_content()
    one = days.at(TRIAL_CONTENT, s)
    assert (one.objects, one.characters, one.extras, one.docs) == (base.objects, base.characters, base.extras, base.docs)
    s.day = 2
    two = days.at(TRIAL_CONTENT, s)
    assert two.objects["phone"]["clue"] == "Z2" and two.objects["trophy"] == base.objects["trophy"]
    was, now = base.characters["boss"], two.characters["boss"]
    assert [t["id"] for t in now["topics"]] == [t["id"] for t in was["topics"]] + ["t_call"]
    assert next(t for t in now["topics"] if t["id"] == "last_night")["label"] == "시험 목요일 밤"      # 같은 id 의 1일차 글을 바꿔 보인다
    assert now["scripted"]["deflect"] == was["scripted"]["deflect"]
    assert "Z2" not in str(base.objects)                  # 원본은 그대로다
    assert days.at(two, s) == two                         # 두 번 덮어도 같다


# ------------------------------------------------------------------ 하루 넘기기
def test_without_day_data_nothing_changes(tmp_path):
    g = Play(tmp_path, replace(load_content(), days={}))
    g.end_day1()
    assert g.s["beat"] is None and g.s["has_next"] is False
    g.post("/api/next", 409, at=None)


def test_cannot_leave_day_one_early(tmp_path):
    g = Play(tmp_path)
    assert g.s["has_next"] and g.s["beat"] is None
    g.post("/api/next", 409, at=None)


def test_day_two_refills_and_changes(tmp_path):
    p = Play(tmp_path)
    p.post("/api/investigate", object="phone")            # 1일차에 이미 본 물건들
    p.post("/api/investigate", object="body")
    p.end_day1()
    p.next()
    assert p.beat == "t2_call" and p.s["day"] == 2 and p.s["phase"] == "scene"
    assert {"K2", "T1"} <= set(p.clues)                   # 심문을 건너뛰어도 부검 결과는 있다
    p.scene()
    assert p.beat == "t2_day" and p.s["phase"] == "day" and "Z1" in p.clues
    assert "첫날 밤에 백수아를 불렀다." not in p.heard
    assert p.s["lead"] == "시험. 휴대폰을 본다."
    assert p.s["suspects"]["boss"]["greeting"].startswith("시험.")
    assert any(n["id"] == "sunja" and n["gone"] for n in p.s["stage"]["office"]["npcs"])
    assert set(p.s["fresh"]) == {"phone", "body", "floor_line"}         # 글이 바뀌었으니 다시 새것으로 보인다
    r = p.post("/api/investigate", object="phone")
    assert r["clue"]["id"] == "Z2" and p.s["lead"] == "시험. 돌아가도 된다." and set(p.s["fresh"]) == {"body", "floor_line"}
    r = p.post("/api/investigate", object="floor_line")
    assert [l["text"] for l in r["after"]] == ["시험. 기름칠을 안 해서."] and r["after"][0]["id"] == "guard"
    assert "시험. 주말에도 나오셨네요." in p.post("/api/extra", npc="guard")["lines"]
    found = p.post("/api/search", query="코끼리 보고서")["results"]
    assert "d_trial" in [d["id"] for d in found]
    p.next()
    assert p.beat == "t2_boss"                            # 놓친 게 없으면 메우는 장면은 건너뛴다


def test_new_things_are_unknown_before_their_day(tmp_path):
    g = Play(tmp_path)
    g.post("/api/investigate", 404, object="copier")
    assert "d_trial" not in str(g.post("/api/search", query="코끼리 보고서"))
    g.post("/api/open_doc", 404, doc="d_trial")
    assert "시험" not in "".join(g.raw)


def test_the_button_is_always_there_and_the_server_says_no(p):
    p.until("t3_am")
    assert p.s["beat"]["places"] == ["office"] and p.s["beat"]["closed"] and p.s["leave"]
    assert p.post("/api/next", 409, at="t3_am")["detail"] == {"error": "stuck", "message": "시험. 아직 못 간다."}
    assert p.post("/api/hint") == {"text": "시험. 복합기."}
    before = p.s
    r = p.post("/api/investigate", object="copier")
    assert r["event"] is None and p.s["leave"] and not p.s["beat"]["due"] and p.beat == "t3_am"
    assert {k for k in before if before[k] != p.s[k]} == {"clues", "enough", "fresh", "pages"}      # 다 했다는 것만 안다. 무엇을 했는지는 모른다
    assert p.post("/api/hint") == {"text": ""}
    p.post("/api/investigate", object="phone")            # 더 볼 수도 있다
    p.next()
    assert p.beat != "t3_am"


def test_a_part_with_until_goes_on_by_itself(tmp_path):
    """until 이 있는 토막만 저절로 이어진다 (수상한 마을에서 방을 물었을 때)"""
    d = TRIAL_CONTENT.days
    loose = replace(TRIAL_CONTENT, days=d | {"beats": [b | {"until": {"clue": "Z4"}} if b["id"] == "t3_am" else b for b in d["beats"]]})
    p = Play(tmp_path, loose)
    p.end_day1()
    p.until("t3_am")
    assert p.post("/api/investigate", object="copier")["event"] == {"type": "beat"} and p.s["beat"]["due"]


def test_interrogation_comes_back_every_day(p):
    p.post("/api/interrogate", npc="sua")
    p.post("/api/interrogate/end")
    p.until("t2_night")
    assert p.s["can_interrogate"] and p.s["phase"] == "evening" and p.s["beat"]["people"] == ["sua", "boss"]
    p.post("/api/interrogate", 409, npc="sunja")
    p.post("/api/interrogate", npc="sua")
    assert p.s["interro"]["left"] == 5
    p.post("/api/interrogate/end")
    assert not p.s["can_interrogate"]


# ------------------------------------------------------------------ 장면과 고르기
def test_scene_question_hides_the_answer(p):
    p.until("t2_boss")
    r = p.post("/api/beat")
    assert r["ask"]["options"] == [{"id": 0, "text": "휴대폰"}, {"id": 1, "text": "구두"}] and "ok" not in json.dumps(r["ask"])
    assert "구두요" not in json.dumps(r, ensure_ascii=False)
    at = r["ask"]["at"]
    r = p.post("/api/answer", at=at, pick=0)
    assert not r["ok"] and [l["text"] for l in r["lines"]] == ["시험. 보시죠."]
    r = p.post("/api/answer", at=at, pick=0)
    assert [l["text"] for l in r["lines"]] == ["시험. 보시죠.", "시험. 딱 소리가 난다."]
    p.post("/api/next", 409, at="t2_boss")                # 답하기 전에는 못 넘어간다
    assert p.post("/api/answer", at=at, pick=1)["ok"]
    assert p.post("/api/answer", at=at, pick=1)["ok"]     # 같은 답이 두 번 와도 다음 물음이 넘어가지 않는다
    r = p.post("/api/beat")
    assert r["lines"][0]["text"] == "시험. 구두요?" and r["lines"][0]["clue"]["id"] == "Z3"
    assert "boss_12f" in p.s["npc"]["boss"]["contradicted"]
    assert p.post("/api/answer", at=r["ask"]["at"], pick=1)["ok"]
    r = p.post("/api/beat")
    assert [l["text"] for l in r["lines"]] == ["시험. 문틈의 사람이다.", "시험. 문지호라고 적혀 있다."]


def test_reload_in_the_middle_of_a_scene_repeats_the_same_lines(p):
    p.next()
    a = p.post("/api/beat")
    p.http.put("/api/slots/2", json={"sid": p.sid})
    assert p.post("/api/beat")["lines"] == a["lines"]
    p.scene()
    got = p.http.post("/api/slots/2/load").json()
    assert got["state"]["beat"]["id"] == "t2_call"
    p.sid = got["sid"]
    assert p.post("/api/beat")["lines"] == a["lines"]


def test_next_twice_moves_once(p):
    p.next()
    p.post("/api/beat")
    p.post("/api/next", at="t2_call")
    p.post("/api/next", at="t2_call")
    assert p.beat == "t2_day"


# ------------------------------------------------------------------ 대화
def test_scripted_answers_to_shown_evidence(p):
    p.until("t2_day")
    p.post("/api/investigate", object="phone")
    r = p.post("/api/talk", npc="boss", present={"clue": "Z2"})
    assert r["line"] is None and [(l["id"], l["text"]) for l in r["after"]] == [("boss", "시험. 실사 얘기였습니다.")]
    r = p.post("/api/talk", npc="boss", present={"clue": "Z1"})
    assert [(l["id"], l["text"]) for l in r["after"]] == [(None, "시험. 이건 우리만 알기로 했다.")]
    assert told(p.post("/api/talk", npc="boss", choice="t_call")) == ["시험. 3분이면 끝날 얘기예요."]
    assert told(p.post("/api/talk", npc="boss", choice="t_call")) == ["시험. 3분 12초요."]


def test_breaking_a_lie_runs_what_follows(p):
    p.until("t3_am")
    assert any(n["id"] == "sunja" for n in p.s["stage"]["lobby"]["npcs"])
    p.post("/api/talk", npc="sunja", choice="t_loud")
    said = next(t for t in p.s["testimonies"] if "큰소리가 났어" in t["text"])
    r = p.post("/api/talk", npc="sunja", present={"clue": "Z2", "lie_id": said["id"]})
    assert r["contradiction"] and r["line"] == "시험. 그게 전화였어?" and len(r["after"]) == 2
    assert "Z8" in p.clues and next(t for t in p.s["testimonies"] if t["id"] == said["id"])["broken"]


def test_extra_can_answer_evidence_with_a_topic(p):
    p.until("t3_pm")
    r = p.post("/api/extra", npc="owner", present={"clue": "Z4"})
    assert r["lines"][0] == "시험. 혼자 먼저 왔어." and r["lines"][1]["text"] == "시험. 사장이 솥을 본다." and r["after"]
    assert next(t for t in r["topics"] if t["id"] == "t_again")["heard"]


def test_server_never_says_which_testimony_is_a_lie(tmp_path):
    g = Play(tmp_path)
    g.post("/api/talk", npc="boss", choice="last_night")
    assert g.s["testimonies"] and all(set(t) == {"id", "npc", "text", "broken"} for t in g.s["testimonies"])


# ------------------------------------------------------------------ 지목
def fill(p, name, slots):
    assert p.beat == "t_pick"
    p.post("/api/final", do="name", name=name)
    for slot, clues in slots.items():
        for c in clues:
            p.post("/api/final", do="put", slot=slot, clue=c)


def ending(p):
    for _ in range(9):
        if p.s["beat"]["kind"] == "end":
            return p.s["beat"]["title"].split(" · ")[1]
        p.scene()
    raise AssertionError(p.beat)


def full(p):
    p.until("t3_pm")
    p.post("/api/investigate", object="g_stairs")
    p.until("t_pick")


def test_truth(p):
    full(p)
    fill(p, "sua", NEED)
    assert all(x["full"] for x in p.s["beat"]["slots"])
    p.post("/api/final", do="close")
    assert p.beat == "t_duel"
    assert ending(p) == "진실" and "시험. 진실 결말." in p.heard


@pytest.mark.parametrize("name,slots,want", [("jiho", NEED, "놓침"), ("boss", {}, "놓침"), ("sua", {"there": ["Z4"]}, "종결"), (None, NEED, "종결"), ("sua", NEED | {"call": ["Z6"]}, "종결")])
def test_other_endings(p, name, slots, want):
    full(p)
    fill(p, name, slots)
    p.post("/api/final", do="close")
    assert ending(p) == want
    assert ("시험. 문지호가 끌려간다." in p.heard) == (name == "jiho")


def test_slots_answer_the_same_whoever_is_named(p):
    full(p)
    seen = []
    for name in ("boss", "jiho", "sunja", "sua", None):
        r = p.post("/api/final", do="name", name=name)
        out = [(r["ok"], r["line"]) for slot in NEED for c in p.clues for r in [p.post("/api/final", do="put", slot=slot, clue=c)]]
        for x in p.s["beat"]["slots"]:
            for c in x["clues"]:
                p.post("/api/final", do="take", slot=x["id"], clue=c)
        assert not any(x["clues"] for x in p.s["beat"]["slots"])
        seen.append(out)
    assert all(x == seen[0] for x in seen)


def test_slot_messages(p):
    full(p)

    def put(slot, clue):
        r = p.post("/api/final", do="put", slot=slot, clue=clue)
        return r["ok"], r["line"]
    assert put("there", "Z5") == (False, "시험. 여기 쓰긴 아깝다.")
    assert put("there", "CALL") == (False, "시험. 거기 있었다는 게 아니다.")
    assert put("call", "Z6") == (True, "시험. 하나 더.") and not p.s["beat"]["slots"][2]["full"]
    assert put("call", "Z7") == (True, "시험. 넣어.") and p.s["beat"]["slots"][2]["full"]
    p.post("/api/final", 400, do="put", slot="did", clue="K9")


def test_one_more_look_only_once(p):
    p.until("t_pick")                                     # 목도리를 못 찾고 왔다
    fill(p, "sua", {"there": ["Z4"]})
    assert p.s["beat"]["back"]
    p.post("/api/final", do="back")
    p.scene()
    assert p.beat == "t_extra" and p.s["leave"]
    assert told(p.post("/api/talk", npc="sua", choice="victim"))
    assert p.post("/api/investigate", 409, object="trophy")["detail"]["error"] == "no_ap"      # 한 가지만 할 수 있다
    p.post("/api/talk", 409, npc="boss", choice="victim")
    r = p.post("/api/investigate", object="g_stairs")     # 꼭 볼 것은 그래도 볼 수 있다
    assert r["clue"]["id"] == "Z5" and r["event"] is None
    p.next()
    assert p.beat == "t_pick" and not p.s["beat"]["back"]
    assert p.s["beat"]["name"] == "sua" and p.s["beat"]["slots"][0]["full"]      # 채워 둔 것은 남아 있다
    p.post("/api/final", 409, do="back")


def test_answers_never_reach_the_browser(p):
    full(p)
    fill(p, "sua", NEED)
    blob = "".join(p.raw)
    for word in ("culprit", "contradicted_by", '"need"', '"ending"', "lie_id", "진실 결말", "놓침 결말"):
        assert word not in blob, word


def test_only_the_musts_still_reach_an_ending(p):
    """꼭 할 것만 하고 넘어가도 막히지 않는다"""
    p.until("t_pick")
    p.post("/api/final", do="name", name="sua")
    p.post("/api/final", do="close")
    assert ending(p) == "종결"


def test_duel_never_blocks_even_without_the_right_evidence(p):
    p.until("t_pick")
    p.edit(beat="t_duel", at=0, clues=["CALL"], flags={"ending": "truth"})
    p.s["beat"]["id"] = "t_duel"
    p.s["clues"] = [{"id": "CALL"}]
    p.scene()
    assert p.beat == "t_true"


# ------------------------------------------------------------------ 저장
def test_old_save_from_the_end_of_day_one_opens(p):
    s = p.store.load(p.sid).model_dump()
    for k in ("beat", "at", "chose", "miss"):
        s.pop(k)
    p.store.save(GameState.model_validate(s))
    assert p.http.put("/api/slots/1", json={"sid": p.sid}).status_code == 200
    got = p.http.post("/api/slots/1/load").json()
    assert got["state"]["has_next"] and got["state"]["phase"] == "evening"
    p.sid = got["sid"]
    p.post("/api/next", at=None)
    assert p.beat == "t2_call"


@pytest.mark.parametrize("where", ["t2_day", "t2_boss", "t2_night", "t3_am", "t3_pm", "t_pick"])
def test_save_and_resume_anywhere(p, where):
    p.until(where)
    p.http.put("/api/slots/3", json={"sid": p.sid})
    before = p.s
    got = p.http.post("/api/slots/3/load").json()
    assert {k: v for k, v in got["state"].items() if k != "sid"} == {k: v for k, v in before.items() if k != "sid"}
    p.sid, p.s = got["sid"], got["state"]
    p.until("t_pick")
    p.post("/api/final", do="name", name="boss")
    p.post("/api/final", do="close")
    assert ending(p) == "놓침"


def test_save_from_a_removed_beat_still_opens(p):
    """대본을 고쳐 장면 이름이 바뀌어도 저장이 죽지 않는다. 그날의 처음으로 간다"""
    p.until("t3_am")
    p.edit(beat="gone")
    st = p.http.get("/api/state", params={"sid": p.sid}).json()["state"]
    assert st["beat"]["id"] == "t3_call"


# ------------------------------------------------------------------ 언어와 자료
def test_english_without_translation_still_plays(tmp_path, monkeypatch):
    from app import lang
    real = lang.fill
    monkeypatch.setattr("app.content.fill", lambda name, l="ko": TRIAL if name == "days" else real(name, l))
    load_content.cache_clear()
    try:
        g = Play(tmp_path)
        g.http.headers["X-Lang"] = "en"
        g.end_day1()
        g.until("t_pick")
        g.post("/api/final", do="name", name="jiho")
        g.post("/api/final", do="close")
        assert ending(g) == "놓침"
    finally:
        load_content.cache_clear()


def test_days_text_is_written_inline_and_translated_by_address(monkeypatch):
    from app import lang
    monkeypatch.setattr(lang, "table", lambda l, name: {"beats.a.lines.0.text": "Hi"} if (l, name) == ("en", "days") else {})
    monkeypatch.setattr(lang, "read", lambda name: {"beats": [{"id": "a", "lines": [{"text": "안녕"}, {"text": "잘 가"}]}]})
    assert lang.fill("days", "en")["beats"][0]["lines"] == [{"text": "Hi"}, {"text": "잘 가"}]
    assert lang.fill("days", "ko")["beats"][0]["lines"][0] == {"text": "안녕"}


def test_real_and_trial_data_are_well_formed():
    assert days.problems(TRIAL_CONTENT) == []
    assert days.problems(load_content()) == []
    bad = json.loads(json.dumps(TRIAL))
    bad["beats"][0]["lines"][1]["give"] = "NOPE"
    bad["beats"][1]["to"] = "nowhere"
    bad["patches"][0]["when"] = {"cleu": 1}
    assert len(days.problems(replace(load_content(), days=bad))) == 3

"""진짜 대본(content/days.json)을 1일차 끝부터 결말까지 돌려 본다. 뼈대만 보는 시험은 test_days.py"""
import json
import re

import pytest

from app import days
from app.content import load_content
from app.state import GameState
from tests.test_days import Play
from tests.test_api import told

REAL = load_content()
NEED = {"there": ["K10"], "did": ["K12"], "call": ["K13", "K5"]}
MUST = {"K1", "K3", "P3", "T5", "T2", "T3", "W1", "B2", "K11", "P2", "V1", "S1", "K4", "K9", "K14", "F1", "R1", "R2", "K10", "K13", "K5", "X2"}      # 놓쳐도 저절로 온다


@pytest.fixture
def p(tmp_path):
    game = Play(tmp_path, REAL)
    game.end_day1()
    return game


def see(p, obj):
    r = p.post("/api/investigate", object=obj)
    p.heard += [r["text"]] + [l["text"] for l in r["after"]]
    return r


def ask(p, npc, choice=None, **kw):
    r = p.post("/api/talk", npc=npc, choice=choice, **kw)
    lines = ([r["line"]] if r["line"] else told(r)) + [l["text"] for l in r.get("after") or []]
    p.heard += lines
    return lines


def extra(p, npc, topic=None, clue=None, **kw):
    r = p.post("/api/extra", npc=npc, topic=topic, present={"clue": clue} if clue else None, **kw)
    lines = r["lines"] + told(r) + [l["text"] for l in r["after"] if l["id"] != "me"]
    p.heard += lines
    return lines


def close(p, name, slots):
    if name:
        p.post("/api/final", do="name", name=name)
    for slot, cs in slots.items():
        for c in cs:
            assert p.post("/api/final", do="put", slot=slot, clue=c)["ok"], (slot, c)
    p.post("/api/final", do="close")
    for _ in range(9):
        if p.s["beat"]["kind"] == "end":
            return p.s["beat"]["title"]
        p.scene()


def test_every_name_in_the_story_exists():
    assert days.problems(REAL) == []

    objects, spots = set(days.shelf(REAL).objects), set()
    lies = {l["id"] for c in days.shelf(REAL).characters.values() for l in c["lies"]} | {"boss_all", "boss_friday", "jiho_clean", "owner_same", "guard_all", "guard_desk"}
    for q in REAL.days["patches"]:
        for o, v in q.get("objects", {}).items():
            assert o in REAL.objects or {"name", "place", "text"} <= set(v), o
        for room in q.get("stage", {}).values():
            spots |= {x["id"] for x in room.get("spots", [])}
        for n, c in q.get("characters", {}).items():
            assert n in REAL.characters
            for t in c.get("topics", []):      # 새 화제에는 답할 말이 있어야 한다
                facts = [f for f in days.shelf(REAL).characters[n]["facts"] + days.shelf(REAL).characters[n]["lies"] if f["topic"] == t["id"]]
                assert facts or t["id"] in ("last_night",), (n, t["id"])
        for n in q.get("extras", {}):
            assert n in REAL.extras
        for b in re.findall(r'"broken": "?(\w+)', str(q["when"]).replace("'", '"')):
            assert b in lies
    assert spots <= objects
    flags = set(re.findall(r"'flag': '(\w+)'", str(REAL.days["beats"]) + str(REAL.days["patches"])))
    used = set(re.findall(r"'flag': '(\w+)'", str([b.get("when") for b in REAL.days["beats"]] + [q["when"] for q in REAL.days["patches"]])))
    assert used <= flags


def lose_the_scarf(p):
    """목도리를 못 찾은 판. 이제는 꼭 할 것이라 보통은 이렇게 못 오고, 옛 저장으로만 온다"""
    p.until("d3_pm")
    p.idle(skip="basket")
    s = p.store.load(p.sid)
    days.enter(days.at(REAL, s), s, "d3_evening")
    p.store.save(s)
    p.s = p.http.get("/api/state", params={"sid": p.sid}).json()["state"]
    p.until("final_pick")
    assert "K12" not in p.clues


def test_only_the_musts_reach_the_envelope(p):
    p.until("final_pick")
    assert MUST | {"K12", "D1"} <= set(p.clues)
    for word in ("더미", "undefined", "{note_name", "{accused", "None"):
        assert word not in "".join(p.heard)
    assert close(p, None, {}) == "상장 전야 · 종결"
    assert "봉투를 그대로 닫는다. 이름 칸이 비어 있다." in p.heard


@pytest.mark.parametrize("name,line", [("boss", "9시 53분"), ("jiho", "헤드폰"), ("sunja", "짐도 못 쌌다")])
def test_wrong_names(p, name, line):
    lose_the_scarf(p)
    p.heard = []
    assert close(p, name, {"there": ["K10"]}) == "상장 전야 · 놓침"
    assert sum(line in h for h in p.heard) == 1
    assert any("목도리다. 백수아가 두 손으로" in h for h in p.heard)      # 못 찾은 목도리는 돌아간다


def test_right_name_with_an_empty_slot_is_closed_without_a_verdict(p):
    lose_the_scarf(p)
    assert close(p, "sua", {"there": ["K10"], "call": ["K13", "K5"]}) == "상장 전야 · 종결"
    assert any("이 칸이 비었잖아" in h for h in p.heard)


def test_seeing_everything_leads_to_the_truth(p):
    p.until("d2_day")
    assert p.s["day"] == 2 and p.s["leave"]
    for o in ("phone", "floor_line", "server_door", "l_stairs", "body", "balloons", "cabinet", "g_tv", "l_wreath", "sua_desk", "whiteboard"):
        see(p, o)
    assert {"K1", "T5", "T2", "D1"} <= set(p.clues)
    assert ask(p, "boss") == ["토요일에도 일하시네요. …그 전화 건은, 뭐가 좀 나왔습니까."]
    assert ask(p, "boss", "call905") == ["실사 얘기였습니다. 3분이면 끝날 얘기예요."]
    assert ask(p, "boss", "call905") == ["3분 12초요. 재 보셨으면 아시겠네요."]
    assert ask(p, "boss", "cctv") == ["법무팀이 먼저 보는 게 순서입니다. 숨기는 건 없어요."]
    for c, want in (("T5", "길이 들면"), ("W1", None), ("K3", "도로 넣는다"), ("T2", "개발팀 물건")):
        if want:
            assert want in ask(p, "boss", present={"clue": c})[0]
    r = p.post("/api/talk", npc="boss", present={"clue": "P3"})
    assert r["contradiction"] and "한강에서 투자자를" in r["line"]
    assert "찍혔으니 다행이네요" in ask(p, "boss", present={"clue": "P3"})[0]
    assert "웃는 게 하나도 없네요" in ask(p, "sua", "photo")[0]
    assert extra(p, "guard")[0].startswith("주말에도") and extra(p, "guard", "sunja") and extra(p, "guard", "friday")
    assert extra(p, "guard", clue="K3") == ["이건 우리만 알기로 했다. 도로 넣는다."]
    assert extra(p, "owner")[0].startswith("또 왔어? 오늘은") and extra(p, "kim", "monday")
    assert "어제" not in "".join(sum((extra(p, *a) for a in (("guard", "jaekyung"), ("owner", "guests"), ("kim", "boss"))), []))
    p.next()
    p.until("d2_boss")
    p.scene()                                                               # 심문
    assert {"T3", "W1", "B2"} <= set(p.clues) and not any("둘 다 나한테" in h for h in p.heard[-5:])
    p.until("d3_am")
    assert p.s["day"] == 3 and p.s["beat"]["places"] == ["office"]
    assert ask(p, "sua", present={"clue": "K9"}) == ["아직 다 안 봤다. 다 보고 묻는다."] if "K9" in p.clues else True
    see(p, "cabinet")
    assert ask(p, "sua", present={"clue": "K9"}) == ["아직 다 안 봤다. 다 보고 묻는다."]
    assert ask(p, "boss", "cabinet") == ["결재한 사람 이름, 보셨겠네요. 거기 제 이름은 없습니다."]
    assert ask(p, "boss", "last_night") == ["9시 53분에 올라갔고, 이미 죽어 있었습니다. 더 드릴 말씀은 변호사가 합니다."]
    r = see(p, "copier")
    assert r["event"] == {"type": "beat"} and p.beat == "d3_am"      # 두 서류를 다 봤다: 선배의 전화로 이어진다
    p.next()
    assert p.beat == "d3_call"
    p.until("d3_noon")
    assert extra(p, "owner") == ["왔어? 앉아. …내일이지, 그거. 나도 잠을 못 잤네."]
    assert [t["label"] for t in p.post("/api/extra", npc="kim")["topics"]].count("목요일 밤 9시 31분") == 1
    r = p.post("/api/extra", npc="kim", text="목요일 밤 9시 31분에 어디 있었어요?")
    assert r["event"] is None and "R2" in p.clues and r["after"][0]["id"] == "me"
    p.next()
    p.scene()
    assert p.beat == "d3_pm" and "K10" in p.clues
    assert "나 담요 덮어 준 아가씨네" not in "".join(p.heard)
    got = see(p, "g_stairs")
    assert got["clue"]["id"] == "K12"
    r = p.post("/api/extra", npc="owner", present={"clue": "K10"})
    assert r["contradiction"] and "owner_same" in p.s["extras"]["owner"]["contradicted"]
    assert extra(p, "owner", "guests") == ["목요일 얘기는 다 했어. 더 있으면 내가 먼저 말할게."]
    assert extra(p, "kim")[0].startswith("…저 잘못한") and extra(p, "kim", "chat") and "M1" in p.clues
    assert extra(p, "guard", "two") and extra(p, "guard", "night")[0].startswith("재무팀 얘기는")
    assert "이사님이 '대표님'" in ask(p, "sunja", "loud")[0]
    assert len(ask(p, "sunja", "bell")) == 2 and len(ask(p, "sunja", "bell")) == 1
    r = p.post("/api/talk", npc="sunja", present={"clue": "F1"})
    assert r["contradiction"] and r["line"] is None and any(l["text"] == "…나 담요 덮어 준 아가씨네." for l in r["after"]) and "K8" in p.clues
    assert ask(p, "sunja", "loud") == ["전화는 전화고, 큰소리는 그 아가씨였어. 이제 안 헷갈려."]
    for c in ("K10", "K11", "K12", "R2", "M1", "K8"):
        assert ask(p, "sua", present={"clue": c}) == ["아직 꺼내지 않는다. 지금 보여 주면 치울 시간을 주는 셈이다."]
    assert ask(p, "sua", present={"clue": "K9"})[0].startswith("312번이요.")
    assert ask(p, "sua", "order")[0].startswith("이사님이 '이대로 올려'")
    p.next()
    p.scene()
    p.scene()
    p.until("final_pick")
    p.heard = []
    assert close(p, "sua", NEED) == "상장 전야 · 진실"
    text = "\n".join(p.heard)
    assert "똑같은 캔이 두 개다" in text and "시키는 대로 했을 뿐" in text and p.heard[-1] == "스탠드를 끈다."


def test_can_find_the_scarf_on_the_last_look(p):
    lose_the_scarf(p)
    p.post("/api/final", do="back")
    p.scene()
    assert p.beat == "final_extra" and see(p, "g_stairs")["event"] is None and "K12" in p.clues
    p.next()
    p.scene()
    assert p.beat == "final_pick" and close(p, "sua", NEED) == "상장 전야 · 진실"


def test_forbidden_words_never_reach_the_ai(p):
    """아직 꺼내면 안 되는 말을 직접 치면 정해진 글이 나온다"""
    def bars(npc, text):
        r = p.post("/api/talk", npc=npc, text=text)
        return r["line"] is None and r["after"][0]["id"] in (None, npc) and r["after"][0]["text"]
    p.until("d2_day")
    assert "우리만" in bars("sua", "그거 예약 전화였죠") and "우리만" in bars("boss", "가짜 전화 아세요")
    p.until("d3_am")
    assert "우리만" in bars("sua", "9시 31분에 뭐 하셨어요") and not bars("boss", "안주머니에서 뭘 꺼냈어요")
    p.until("d3_noon")
    assert "치울 시간" in bars("sua", "카페에 안 왔다던데요")
    assert bars("sua", "진술서 본 적 있어요?") == "…여기, 비어 있네요."
    p.until("d3_pm")
    assert "치울 시간" in bars("sua", "당신이 범인이죠") and "치울 시간" in bars("sua", "노란 목도리 누구 거예요")


def test_buttons_on_the_first_day_are_scripted(tmp_path):
    """첫날도 첫인사와 화제 단추는 대본이다. 친 말과 내민 증거는 AI 에게 간다"""
    from tests.test_suspect import Fake, look, say
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.memory import FakeEmbedder, Memory
    game = Play(tmp_path, REAL)
    see(game, "sua_desk")
    llm = Fake([look()], [say("글쎄요.")])
    game.http = TestClient(create_app(content=REAL, store=game.store, memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=llm))
    for npc in ("sua", "boss", "sunja"):
        first, second = (game.post("/api/talk", npc=npc) for _ in range(2))
        assert first["line"] == REAL.characters[npc]["scripted"]["greeting"] and second["line"] == REAL.characters[npc]["scripted"]["again"]
        topics = first["choices"]
        for t in topics:
            game.post("/api/talk", npc=npc, choice=t["id"])
        assert topics and llm.sent == []
    game.post("/api/talk", npc="boss", text="요즘 잠은 잘 주무세요?")
    typed = len(llm.sent)
    assert typed
    llm.turns[:] = [[look()], [say("글쎄요.")]]
    game.post("/api/talk", npc="boss", present={"clue": game.clues[0]})
    assert len(llm.sent) > typed


def test_only_typed_words_go_to_the_ai(p, monkeypatch):
    """2일차부터 화제 단추와 내민 증거는 대본으로만 답한다"""
    from app.llm import MockLLM
    said = []

    class Paid(MockLLM):
        name = "paid"

        def reply(self, spec):
            said.append(spec)
            return super().reply(spec)
    game = Play.__new__(Play)
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.memory import FakeEmbedder, Memory
    game.store, game.sid, game.heard, game.raw, game.s = p.store, p.sid, [], [], p.s
    game.content = REAL
    game.http = TestClient(create_app(content=REAL, store=p.store, memory=Memory(days.shelf(REAL), FakeEmbedder()), llm=Paid()))
    game.until("d2_day")
    said.clear()
    ask(game, "sua"), ask(game, "sua", "photo"), ask(game, "sua", present={"clue": "K3"})
    assert said == []
    game.post("/api/talk", npc="sua", text="요즘 잠은 잘 주무세요?")
    assert said and "오늘은 토요일이다" in str(said[0].system) and "어젯밤" not in str(said[0].system)


def test_answers_never_reach_the_browser(p):
    p.until("d3_pm")
    see(p, "g_stairs")
    p.until("final_pick")
    p.post("/api/final", do="name", name="sua")
    for slot, cs in NEED.items():
        for c in cs:
            p.post("/api/final", do="put", slot=slot, clue=c)
    blob = "".join(p.raw)
    blob = re.sub(r'"contradicted":\[[^\]]*\]', "", blob)          # 이미 깨뜨린 것은 알아도 된다
    for word in ("culprit", "contradicted_by", '"need"', '"ending"', "lie_id", '"gates"', "keywords", "end_true", "final_duel", "owner_same", '"must"', '"hint"'):
        assert word not in blob, word


def test_old_notes_are_shown_in_new_words(tmp_path):
    p = Play(tmp_path, REAL)
    p.post("/api/extra", npc="owner", topic="guests")
    p.post("/api/extra", npc="kim", topic="boss")
    p.end_day1()
    p.until("d2_day")
    notes = "\n".join(t["text"] for t in p.s["testimonies"])
    assert "목요일에도 2층에서" in notes and "목요일 아침에 대표님이랑" in notes and "어제" not in notes


def test_every_scene_can_be_left_from_anywhere(p):
    """토막마다 그 자리에서 이어서 끝까지 갈 수 있다"""
    p.next()
    seen = []
    for _ in range(60):
        seen.append(p.beat)
        if p.s["beat"]["kind"] in ("final", "end"):
            break
        p.scene() if p.s["beat"]["kind"] == "scene" else (p.idle(), p.next())
    want = [b["id"] for b in REAL.days["beats"] if b["id"].startswith(("d2", "d3")) and b["id"] not in ("d3_missed", "d3_dain", "d2_sua", "d2_sua_out")]      # 놓친 증거를 메워 주는 두 장면. 꼭 할 것을 다 했으면 메울 것이 없다. 백수아의 짧은 심문은 백수아를 골랐을 때만 나온다
    assert len(want) >= 19
    assert [b for b in seen if b in want] == want


def test_scenes_carry_seats_and_desk():
    """누구와 마주 보는지, 심문실 시계와 캔커피는 데이터에 있고 화면으로 나간다. 글 자리에 대본 메모가 남아 있지 않다"""
    beats = {b["id"]: b for b in REAL.days["beats"]}
    assert beats["d3_clear"]["face"] == "sua" and beats["d2_jiho"]["face"] == "jiho"
    assert beats["final_duel"]["desk"] == {"clock": [23, 40], "cans": 2}
    assert "에 적었다\"" not in json.dumps(REAL.days, ensure_ascii=False)
    ask = next(l for l in beats["d3_door"]["lines"] if "ask" in l)
    assert [o["text"] for o in ask["ask"] if o.get("ok")] == ['"네, 네."'] and ask["ask"][2]["then"][-1]["give"] == ["K4"]


def test_the_boss_does_not_take_back_what_he_admitted(p):
    """3일차에 AI 가 받는 사실과 '이제 할 수 있는 말'에 "안 올라갔다"가 남아 있으면, 인정한 것을 다시 부인한다"""
    p.until("d3_pm")
    s = p.store.load(p.sid)
    from app import rules
    now = days.at(REAL, s)
    hidden = [k for f in rules.hidden_facts(now, s, "boss") for k in f.get("keywords", [])]
    said = [f["text"] for f in rules.allowed_facts(now, s, "boss")] + [l.get("after", "") for l in now.characters["boss"]["lies"]]
    assert not [k for k in hidden if any(k in x for x in said)]
    assert any("9시 53분에 올라갔고" in x for x in said) and not any("안 올라갔" in x for x in said)


def test_a_short_slot_is_not_called_empty(tmp_path):
    """하나만 넣은 셋째 칸은 비었다고 하지 않고 모자란다고 한다"""
    b = next(b for b in REAL.days["beats"] if b["kind"] == "final")
    s = GameState(sid="a", beat=b["id"], day=3, clues=["K10", "K12", "K13", "K5"])
    say = lambda: days.public(days.at(REAL, s), s)["beat"]["closing"]      # noqa: E731
    days.final(REAL, s, "name", name="sua")
    for slot, c in zip(b["slots"][:2], ("K10", "K12")):
        days.final(REAL, s, "put", slot=slot["id"], clue=c)
    assert say().startswith("셋째 칸이 비었다")
    days.final(REAL, s, "put", slot=b["slots"][2]["id"], clue="K13")
    assert say() == "이 칸은 하나로는 모자란다."
    days.final(REAL, s, "put", slot=b["slots"][2]["id"], clue="K5")
    assert say() == b["full"]


# ------------------------------------------------------------------ 하루 마감과 되돌아보기 (대본/상장전야_하루마감과_되돌아보기.md)
FULL = {"there": ["K10"], "did": ["K12"], "call": ["K13", "K5"]}


def looked_back(p):
    r = p.post("/api/lookback")["look"]
    text = "\n".join(l for m in r["moments"] for l in m["lines"])
    assert all(m["lines"] for m in r["moments"]) and not re.search(r"\{|\}|None|틀렸|맞았", text), text
    return r, text


def test_the_night_between_the_second_and_third_day(p):
    p.until("d2_close")
    assert p.s["beat"]["met"]["pairs"] and "위에서는 몰랐" not in p.raw[-1]
    p.until("d3_am")
    assert "".join(p.heard).count("셋째 날, 일요일") <= 1
    assert {"id": "above", "new": True}.items() <= next(t for t in p.post("/api/extra", npc="guard")["topics"] if t["id"] == "above").items()
    assert any("몰랐" in l for l in extra(p, "guard", "above"))
    assert not any(k in r for r in p.raw for k in ('"notes"', '"nights"', "lookback"))
    p.post("/api/lookback", code=409)


@pytest.mark.parametrize("name,slots,want,line", [("boss", {}, "놓침", "「강태오」라고 적었다"), (None, {}, "종결", "이름 칸을 비워 두었다"), ("sua", FULL, "진실", "녹취를 처음부터 다시 틀었다")])
def test_every_ending_looks_back(p, name, slots, want, line):
    p.until("final_pick")
    assert want in close(p, name, slots)
    r, text = looked_back(p)
    assert line in text and r["night"]["talk"] and r["last"]


@pytest.mark.parametrize("name", ["boss", None])
def test_back_to_the_envelope_and_on_to_the_truth(p, name):
    p.until("final_pick")
    close(p, name, {})
    assert p.s["beat"]["again"]
    p.post("/api/rewind")
    p.until("final_pick")
    assert "진실" in close(p, "sua", FULL)
    assert "「백수아」로 바꿨다." in looked_back(p)[1]


def test_an_old_save_without_that_night_still_ends(p):
    p.until("d3_am")
    s = p.store.load(p.sid)
    s.flags.pop("dc2_above"); s.nights.clear(); s.notes.clear()
    p.store.save(s)
    assert "above" not in [t["id"] for t in p.post("/api/extra", npc="guard")["topics"]]
    p.until("final_pick")
    assert "진실" in close(p, "sua", FULL) and looked_back(p)[0]["night"] is None


def test_the_boss_stops_saying_he_did_not_know(p):
    """자백한 뒤에는 「위에서는 몰랐다」가 그의 칸에 없다"""
    ids = lambda: {f["id"] for f in p.now.characters["boss"]["facts"]}      # noqa: E731
    p.until("d3_am")
    assert "boss_above" in ids()
    p.until("final_pick")
    assert "boss_above" not in ids()


def test_quotes_in_the_lookback_were_really_said():
    """되돌아보기의 「」 안의 말은 게임 어딘가에 그대로 있다"""
    data = {k: v for k, v in REAL.days.items() if k != "lookback"}
    said = json.dumps([data, REAL.characters, REAL.extras, REAL.scenes], ensure_ascii=False)
    quotes = [q for m in REAL.days["lookback"]["moments"] for l in m["lines"] for q in re.findall(r"「([^」{]+)」", l["text"])]
    assert quotes and not [q for q in quotes if re.sub(r"^…", "", q) not in said]


def test_server_room_opens_only_on_the_first_day(p):
    """첫날에는 들어가서 문지호와 얘기하고, 그 뒤로는 문 앞에서 막힌다"""
    assert REAL.objects["server_door"]["then"][2]["text"].startswith("어젯밤요?")
    back = [l["text"] for l in p.post("/api/investigate", object="server_door")["after"]]      # 첫날에 이미 만났다
    assert len(back) == 2 and "돌아본다" not in " ".join(back)      # 다시 말을 걸어도 첫 만남이 되풀이되지 않는다
    for beat in ("d2_day", "d3_am"):
        p.until(beat)
        door = next(s for s in p.s["stage"]["office"]["spots"] if s["id"] == "server_door")
        assert door["enter"] is None
        r = p.post("/api/investigate", object="server_door")
        assert not r["after"] and re.search("못 들어간다|들어오지는 마세요", r["text"]), r["text"]


# ------------------------------------------------------------------ 직접 걸어가 말 걸기, 누구를 부를지, 헤맬 때 한 줄
def test_walks_open_only_by_talking(p):
    """밤의 12층과 3일차에는 그 사람에게 말을 걸어야 다음 장면이 된다. 돌아가는 단추로는 못 건너뛴다"""
    for beat, who, then in (("d2_late", "jiho", "d2_jiho"), ("d3_meet", "jiho", "d3_door"), ("d3_sua", "sua", "d3_clear")):
        p.until(beat)
        assert p.s["beat"]["meet"] == [who] and p.s["leave"]
        assert "물어봐야겠다" in p.s["lead"]                      # 무엇을 하러 왔는지 바로 안다
        for met in (None, "guard"):
            assert p.http.post("/api/next", json={"sid": p.sid, "at": beat, "met": met}).status_code == 409
        assert p.beat == beat and p.post("/api/hint")["text"]
        p.next()
        assert p.beat == then


def test_nothing_is_taken_early_on_the_way_to_jiho(p):
    p.until("d3_meet")
    for o in ("cabinet", "copier"):
        p.post("/api/investigate", object=o)
    assert not {"K9", "K14"} & set(p.clues)


@pytest.mark.parametrize("pick, seen", [("boss", []), ("sunja", []), ("sua", ["d2_sua", "d2_sua_out"])])
@pytest.mark.parametrize("first", ["boss", None])
def test_whoever_is_called_the_boss_is_next(p, pick, seen, first):
    p.edit(interrogated={"1": first} if first else {})
    p.until("d2_who")
    ask = p.post("/api/beat")["ask"]
    assert [o["id"] for o in ask["options"]] == [0, 1, 2]
    p.post("/api/answer", at=ask["at"], pick=["boss", "sua", "sunja"].index(pick))
    path = []
    while p.beat != "d2_boss":
        path.append(p.beat)
        p.scene()
    assert path == ["d2_who", *seen]
    said = " ".join(p.heard)
    assert ("어제도 불렀잖아" in said) == (pick == "boss" and first == "boss")
    p.scene()
    assert any("어제 얘기는 다 끝난" in t for t in p.heard) == (first == "boss")


def test_a_lost_player_hears_each_thing_once(p):
    """같은 일로 두 번 안 보내고, 다 했으면 아무 말도 안 한다. 상태는 그대로다"""
    p.until("d2_day")
    got = [p.post("/api/nudge")["text"] for _ in range(6)]
    assert got[0].startswith("윤 이사 방 책상") and len(set(got[:5])) == 5 and got[5] == ""
    assert p.beat == "d2_day"


def test_every_must_has_a_line_from_the_senior():
    days_ = REAL.days
    for m in days_["day1"]["must"] + [m for b in days_["beats"] for m in b.get("must", [])]:
        assert m["nudge"] and m["nudge"] != m["hint"], m["id"]


def topics_of(p, npc):
    got = p.post("/api/extra", npc=npc)["topics"] if npc in REAL.extras else p.post("/api/talk", npc=npc)["choices"]
    return {t["id"]: t["label"] for t in got}


def test_what_was_asked_on_an_earlier_day_is_off_the_list(p):
    """날이 넘어가면 이미 물은 화제는 고르는 목록에서 빠진다. 같은 날에는 남고, 새로 생긴 화제도 남는다"""
    extra(p, "guard", "night")
    ask(p, "sunja", "discovery")
    assert "night" in topics_of(p, "guard") and "discovery" in topics_of(p, "sunja")
    p.until("d2_day")
    extra(p, "guard", "friday")
    left = topics_of(p, "guard")
    assert "night" not in left and {"friday", "sunja"} <= set(left)


def test_i_recall_why_before_i_ask(p):
    """앞에서 나온 일을 물을 때는, 떠올리고 → 묻고 → 대답을 듣는다. 두 번째부터는 안 떠올린다"""
    p.until("d3_pm")
    p.edit(clues=[*p.clues, "K11"], day=3)
    rows = p.post("/api/talk", npc="sunja", choice="bell")["weave"]
    assert [r["who"] for r in rows] == ["", "me", "sunja"] and "물어봐야겠다" in rows[0]["text"]
    assert p.post("/api/talk", npc="sunja", choice="bell")["weave"][0]["who"] != ""


def test_every_testimony_says_what_it_is_about():
    """수첩의 증언에는 무엇을 두고 한 말인지 형사의 메모가 붙는다"""
    from app import days, records
    memo = records.book(False)["said"]
    full = days.shelf(REAL)
    need = {f"x_{n}_{t['id']}" for n, x in full.extras.items() for t in x["topics"] if t.get("testimony") and not t["testimony"].get("off")}
    need |= {l["id"] for ch in full.characters.values() for l in ch["lies"]}
    assert not need - set(memo)
    assert all(m["ko"] and m["en"] for m in memo.values())


def test_the_lie_shows_after_i_say_what_was_different(p):
    """탁만수와 마동철: 빠뜨린 것을 듣고, 전에 한 말을 되짚은 다음에야 모순이 뜬다"""
    extra(p, "owner", "guests")
    p.until("d3_pm")
    p.edit(clues=[*p.clues, "K10"], day=3)
    rows = p.post("/api/extra", npc="owner", topic="thu")["weave"]
    at = next(i for i, r in enumerate(rows) if r.get("clash"))
    assert "손을 10분" in rows[at - 2]["text"] and "평소랑 똑같았다고" in rows[at - 1]["text"] and "준호" in rows[at]["text"]


def test_senior_says_when_the_envelope_is_full(p):
    """칸마다 증거가 몇 개 필요한지 처음부터 보이고, 다 채우면 선배가 말해 준다. 이름이 틀려도 똑같이 말한다"""
    p.until("d3_pm")
    see(p, "g_stairs")
    p.until("final_pick")
    assert [x["count"] for x in p.s["beat"]["slots"]] == [1, 1, 2]
    assert p.post("/api/final", do="name", name="boss")["done"] is None
    said = [p.post("/api/final", do="put", slot=slot, clue=c)["done"] for slot, cs in NEED.items() for c in cs]
    assert said[:-1] == [None] * 3 and "다 넣었네" in said[-1]


def test_nobody_confesses_unasked_on_the_last_evening(p):
    """3일차 저녁: 노트북, 카드 내역, 강태오의 종이를 내가 골라야 얻는다. 틀리면 믿음이 한 칸 꺼진다"""
    p.until("d3_evening")
    b = next(b for b in REAL.days["beats"] if b["id"] == "d3_evening")
    s = p.store.load(p.sid)
    full, got = s.lives, []
    for n, clue in ((0, "K13"), (1, None), (2, "K5"), (3, "X2")):
        _, l = days.play(days.at(REAL, s), s)
        assert "K13" not in s.clues or n, "고르기 전에는 못 얻는다"
        wrong = "K13" if "pick" in l else next(i for i, o in enumerate(l["ask"]) if not o.get("ok"))
        right = "K14" if "pick" in l else next(i for i, o in enumerate(l["ask"]) if o.get("ok"))
        assert not days.answer(days.at(REAL, s), s, s.at, wrong)["ok"] and s.lives == full - n - 1
        assert days.answer(days.at(REAL, s), s, s.at, right)["ok"]
        days.play(days.at(REAL, s), s)
        got.append(clue)
        assert all(c in s.clues for c in got if c), clue
    assert b["save"] and "boss_all" in days._broken(s)

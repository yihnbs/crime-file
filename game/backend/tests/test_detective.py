"""형사가 혼자 하는 수사: 새 말이 쌓이면 움직이고, 실제로 한 말로만 따지고, 답은 흘리지 않는다."""
import json
from types import SimpleNamespace as NS

import pytest

from app.detective import RUNS, STEP, TOOLS, TURNS, Desk
from app.lang import tr, using
from app.llm import ClaudeLLM, LLMError, MockLLM
from tests.test_witness import mem, play, to_ch4  # noqa: F401
from fastapi.testclient import TestClient
from app.main import create_app
from app.state import Store
from app.witness import Witness


def ch2(do):
    do("look", spot="w_hand")
    do("recall", text="비")
    do("next", n=1)


def case(r):
    return r["state"]["detective"] if "state" in r else r["detective"]


def say(do, text, npc="det"):
    return do("talk", npc=npc, text=text)


# ------------------------------------------------------------------ AI 없이
def test_waits_until_there_is_something_to_check(play):
    assert not case(say(play, "저는 옥상에 안 갔어요"))["due"]            # 1장에서는 아직 안 움직인다
    ch2(play)
    assert not case(say(play, "머리가 아파요", "sera"))["ask"]
    assert case(play("detective"))["ask"]


def test_confronts_a_lie_and_the_answer_moves_belief(play):
    ch2(play)
    assert not case(play("talk", npc="det", topic="scene"))["due"]         # 묻기만 한 것은 내 말이 아니다
    assert case(say(play, "저는 옥상에 안 갔어요"))["due"]
    d = case(play("detective"))
    assert "옥상" in d["ask"] and d["belief"] == 38 and d["stance"] == "doubt" and d["note"]
    assert [s["tool"] for s in d["steps"]] == ["search_statements", "check_evidence", "ask_person"] and d["steps"][0]["found"] == ["저는 옥상에 안 갔어요"]
    assert not d["due"]                                                    # 대답을 듣기 전에는 더 안 묻는다
    r = play("settle", how="fix")
    assert r["lines"] and case(r)["ask"] is None and case(r)["belief"] == 44
    assert play("settle", how="fix")["lines"] == []                        # 두 번은 없다
    assert not case(say(play, "옥상에 안 갔다니까요"))["due"]                # 같은 걸 또 따지지 않는다


def test_typed_words_or_evidence_answer_the_question(play):
    ch2(play)
    say(play, "저는 옥상에 안 갔어요")
    play("detective")
    r = say(play, "발견됐을 때 얘기를 다시 들었어요")
    assert case(r)["ask"] is None and r["lines"][0]["text"].startswith("적어 두겠습니다")
    assert case(r)["belief"] == 41


def test_only_uses_what_i_already_know(play):
    ch2(play)
    d = case(say(play, "우리는 안 싸웠어요"))
    assert not d["due"]                                                    # 할머니 얘기를 내가 아직 못 들었다
    play("talk", npc="sunja", topic="sound")
    assert case(say(play, "정말 안 싸웠어요"))["due"]
    assert "옆 침대" in case(play("detective"))["ask"]


def test_hears_from_grandma_what_i_hid(play):
    ch2(play)
    say(play, "사실 다인이랑 싸웠어요", "sunja")
    say(play, "아무것도 모르겠어요")
    d = case(play("detective"))
    assert "사실 다인이랑 싸웠어요" in d["ask"] and d["belief"] < 50


def test_open_words_raise_belief_and_calls_are_capped(play):
    ch2(play)
    for i in range(RUNS + 2):
        say(play, f"생각나는 걸 말할게요 {i}")
        say(play, f"빗소리가 났어요 {i}")
        d = case(play("detective"))
    assert d["runs"] == RUNS and d["belief"] >= 65 and d["stance"] == "believe" and not d["due"]
    assert play.client.get("/api/w/scene/final", params={"sid": play.sid}).json()["lines"][1]["text"].endswith("급할 것 없습니다. 하나씩 묻죠.")
    assert play.client.get("/api/w/scene/final").json()["lines"][1]["text"] == "녹음하겠습니다. 하나씩 묻죠."


def test_saved_copy_keeps_its_own_casefile(play):
    ch2(play)
    say(play, "저는 옥상에 안 갔어요")
    play("detective")
    play.client.put("/api/slots/1", json={"sid": play.sid})
    play("settle", how="stand")
    old = play.client.post("/api/slots/1/load").json()["state"]["detective"]
    assert old["ask"] and old["belief"] == 38


def test_question_follows_the_language(play):
    ch2(play)
    say(play, "저는 옥상에 안 갔어요")
    play("detective")
    en = play.client.get("/api/w/state", params={"sid": play.sid}, headers={"X-Lang": "en"}).json()["state"]["detective"]
    assert en["ask"].startswith("You said you didn't go to the roof") and en["note"] is None


# ------------------------------------------------------------------ AI 가 할 때 (진짜로 부르지 않는다)
class FakeClaude(ClaudeLLM):
    """대본대로 도구를 부르는 가짜 Claude. 부른 내용을 적어 둔다"""

    def __init__(self, *turns):
        self.model, self.turns, self.sent = "claude-test", list(turns), []
        self.client = NS(beta=NS(messages=NS(create=self.create)))

    def create(self, **kw):
        self.sent.append(json.loads(json.dumps(kw["messages"], default=lambda o: vars(o))))
        calls = self.turns.pop(0)
        return NS(stop_reason="tool_use" if calls else "end_turn", content=[NS(type="tool_use", id=f"t{i}", name=n, input=a) for i, (n, a) in enumerate(calls)])


def verdict(**kw):
    return ("decide", {"quotes": [1], "belief_change": -40, "note": "말이 다르다.", "move": "confront", "line": "옥상에 안 갔다고 하셨죠?"} | kw)


@pytest.fixture
def ai(tmp_path, mem):
    def start(*turns):
        llm = FakeClaude(*turns)
        w = Witness(Store(tmp_path / "a.db"), mem, MockLLM())
        w.det.llm, w.det.health = llm, NS(on=True, state="ready", ok=lambda: None, lost=lambda e: errors.append(str(e)))
        errors = llm.errors = []
        s = w.new()
        s.flags |= {"chapter": 2, "ch2": True}
        w.talk(s, "det", None, "저는 옥상에 안 갔어요", None)
        w.det.work(s)
        return w.det.file(s.sid), llm
    return start


def test_ai_picks_tools_then_decides(ai):
    f, llm = ai([("search_statements", {"query": "옥상"}), ("ask_person", {"who": "sunja", "question": "무슨 소리 들으셨어요?"})], [verdict()])
    assert f["belief"] == 50 - STEP and f["ask"]["quotes"] == [1] and [s["tool"] for s in f["steps"]] == ["search_statements", "ask_person"]
    results = llm.sent[1][-1]["content"]
    assert [r["tool_use_id"] for r in results] == ["t0", "t1"] and "저는 옥상에 안 갔어요" in results[0]["content"]


@pytest.mark.parametrize("bad", [{"line": "강만수 씨를 의심하십니까?"}, {"line": "케이크 때문에 다투셨죠?"}, {"line": "단추를 쥐고 계셨습니다."}, {"quotes": [99]}, {"line": ""}])
def test_ai_cannot_leak_or_make_up_quotes(ai, bad):
    f, llm = ai([verdict(**bad)], [verdict(move="wait", line="", belief_change=0)])
    assert f["ask"] is None and llm.sent[1][-1]["content"][0]["is_error"]


def test_ai_that_never_decides_falls_back_to_rules(ai):
    f, llm = ai(*[[("check_evidence", {"query": "옥상"})]] * TURNS)
    assert len(llm.sent) == TURNS and llm.errors == ["no decision"] and f["ask"]["key"] == "no_roof"
    assert llm.sent[-1][-1]["content"][-1]["text"] == tr("det.last")
    f, llm = ai([])
    assert "end_turn" in llm.errors[0] and f["ask"]


def test_detective_only_holds_evidence_i_have_seen(tmp_path, mem):
    w = Witness(Store(tmp_path / "b.db"), mem, MockLLM())
    s = w.new()
    s.flags |= {"chapter": 4, "ch4": True}
    s.clues += ["MSG", "SCREW", "M7"]
    desk = Desk(w, s, {})
    assert desk.evidence() == ["MSG"]                                      # 내가 아는 나사 봉지도 보여 주기 전에는 모른다
    assert "22:35" not in desk.check_evidence("다인이 휴대폰 복구 기록")
    w.talk(s, "det", None, None, "SCREW")
    assert set(Desk(w, s, {}).evidence()) == {"MSG", "SCREW"}
    assert "창밖" not in Desk(w, s, {}).ask_person("sunja", "소리가 어디서 났습니까")
    for t in TOOLS:
        assert t["strict"] and set(t["input_schema"]["required"]) == set(t["input_schema"]["properties"])


@pytest.mark.parametrize("lang", ["ko", "en"])
def test_scripts_do_not_leak(tmp_path, mem, lang):
    with using(lang):
        w = Witness(Store(tmp_path / "c.db"), mem, MockLLM(), lang=lang)
        s = w.new()
        for c in w.case["claims"] + w.case["untold"]:
            s.clues = list(c.get("needs", []))
            assert not Desk(w, s, {}).leaks(c["ask"] + c["note"], []), c["id"]


def test_handing_over_what_looks_bad_for_me_makes_him_doubt(play):
    """불리한 것을 곧이곧대로 내밀수록 의심이 깊어지고, 내 말을 받쳐 주는 것을 내밀면 믿는다. 같은 것은 한 번만 친다"""
    ch2(play)
    play("recall", text="싸웠다")
    play("recall", text="문자")
    before = case(play("look", spot="w_window"))["belief"]
    d = case(play("talk", npc="det", present="M2"))
    assert d["belief"] == before - 10
    assert case(play("talk", npc="det", present="M2"))["belief"] == before - 10
    d = case(play("talk", npc="det", present="M4"))
    assert d["belief"] < 40 and d["stance"] == "doubt"
    assert case(play("talk", npc="det", present="BRUISE"))["belief"] == d["belief"] + 6

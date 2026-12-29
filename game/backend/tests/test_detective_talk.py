"""형사에게 직접 말을 걸었을 때: 필요한 것만 확인하고 답한다. 가설 점수·어긋난 말·할머니·남은 질문의 규칙은 AI 가 아니라 코드가 지킨다. (진짜로 부르지 않는다)"""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.detective import ASKS, LOOKS, MOVE, ROOMS, TALK_TOOLS, THEORY, Talk
from app.lang import tr, using
from app.llm import LLMError, NpcReply
from app.slots import slot_routes
from app.main import create_app
from app.state import Store
from app.witness import Witness
from tests.test_detective import FakeClaude
from tests.test_witness import mem  # noqa: F401


class Fake(FakeClaude):
    """형사로서는 대본대로 도구를 부르고, 할머니로서는 정해 둔 말을 한다"""

    def __init__(self, *turns, grandma="난 몰러."):
        super().__init__(*turns)
        self.grandma, self.asked = grandma, []

    def reply(self, spec):
        self.asked.append(spec)
        if isinstance(self.grandma, Exception):
            raise self.grandma
        return NpcReply(action="answer", line=self.grandma, emotion="normal", trust_delta=9, suspicion_delta=9, reveals=[], thought="")


def answer(line="알겠습니다.", **kw):
    return ("reply", {"action": "answer", "line": line, "emotion": "normal", "trust_delta": 0, "suspicion_delta": 0, "reveals": [], "clash_words": [], "clash_with": [], "lie_change": 0,
                      "blank_change": 0, "other_change": 0, "other_from": [], "why": "앞뒤를 보았다.", "question": "", "question_again": False, "left_answered": False} | kw)


@pytest.fixture
def det(tmp_path, mem):
    class Game:
        def __init__(self, lang="ko"):
            self.w = Witness(Store(tmp_path / "t.db"), mem, Fake(), lang=lang)
            self.llm, self.s = self.w.det.llm, self.w.new()
            self.chapter(4)

        def chapter(self, n):
            self.s.flags |= {"chapter": n} | {f"ch{i}": True for i in range(1, n + 1)}

        def __call__(self, text, *turns, clue=None):
            self.llm.turns, self.llm.sent = [t if isinstance(t, list) else [t] for t in turns], []
            return self.w.talk(self.s, "det", None, text, clue)

        def hear(self, *texts):
            for t in texts:
                self(t, answer(f"적었습니다 {len(self.s.flags.get('said', []))}."))

        @property
        def theory(self):
            return self.w.det.theory(self.s)

        def results(self, i=-1):
            return [r["content"] for r in self.llm.sent[i][-1]["content"] if r["type"] == "tool_result"]
    return Game()


# ------------------------------------------------------------------ 멈추는 기준
def test_small_talk_is_one_call(det):
    r = det("안녕하세요", answer("앉으시죠."))
    assert len(det.llm.sent) == 1 and r["steps"] == [] and r["lines"][0]["text"] == "앉으시죠."
    assert det.s.flags["said"] == [{"n": 1, "to": "det", "ch": 4, "text": "안녕하세요"}]


def test_stops_after_three_looks(det):
    det.hear("비가 왔어요")
    look = ("search_statements", {"query": "비"})
    r = det("바람도 불었어요", [look, look], [look, look], answer("그렇군요."))
    assert len(r["steps"]) == LOOKS and tr("det.enough") in det.results()[0] and det.results()[1] == tr("det.enough")
    assert "바람도 불었어요" not in det.results(1)[0]                     # 방금 한 말은 '예전 말'이 아니다


def test_no_more_looks_when_it_takes_too_long(det, monkeypatch):
    monkeypatch.setattr("app.detective.SLOW", -1)
    r = det("비가 왔어요", ("check_evidence", {"query": "비"}), answer())
    assert r["steps"] == [] and r["lines"]


def test_text_without_a_tool_is_asked_again(det):
    det.llm.turns = []
    r = det("안녕하세요", [], answer("네."))
    assert r["lines"][0]["text"] == "네." and det.llm.sent[1][-1]["content"] == tr("det.enough")


# ------------------------------------------------------------------ 가설
def test_theory_moves_twenty_at_most_and_carries_over(det):
    det("기억이 안 나요", answer(blank_change=90, lie_change=-70, why="기억이 없다고 한다."))
    assert det.theory == {"lie": 50 - MOVE, "blank": 50 + MOVE, "other": 10, "why": "기억이 없다고 한다."}
    det("정말이에요", answer("네.", blank_change=20, why="같은 말이다."))
    first = det.llm.sent[0][0]["content"]
    assert "blank 정말 기억이 없다 70" in first and "기억이 없다고 한다." in first
    det("진짜예요", answer("그렇습니까.", blank_change=20, why="같은 말이다."))
    assert det.theory["blank"] == 100
    det("네", answer("음.", blank_change=-20, why=""))                       # 근거가 없으면 안 움직인다
    assert det.theory["blank"] == 100


def test_other_person_needs_grounds_from_me(det):
    up = dict(other_change=20, why="한 사람이 더 있었다고 한다.")
    det("머리가 아파요", answer("쉬세요.", other_from=[1], **up))
    det("누가 있었는지 모르겠어요", answer("네.", other_from=[2], **up))
    det("아무도 없었어요. 저 혼자 있었어요", answer("혼자였군요.", other_from=[3, 77], **up))
    assert det.theory["other"] == THEORY["other"]
    det("누가 제 앞에 서 있었어요", answer("언제입니까.", other_from=[4], **up))
    assert det.theory["other"] == 30
    det("그게 다예요", answer("알겠습니다.", other_from=[4], **up))          # 같은 근거로 또 올리지 못한다
    assert det.theory["other"] == 30
    det.s.clues.append("BRUISE")
    det.w.talk(det.s, "det", None, None, "BRUISE")                            # 대본으로 답한 턴. 점수는 그대로고, 다음 턴에 근거가 된다
    assert det.theory["other"] == 30
    det("보셨죠", answer("봤습니다.", other_from=[6], **up))
    assert det.theory["other"] == 50 and "손등의 멍" in det.llm.sent[0][0]["content"]


def test_reason_never_names_anyone(det):
    det("강만수 아저씨가 서 있었어요", answer("그렇습니까.", other_change=20, other_from=[1], why="강만수가 서 있었다고 한다."))
    assert det.theory["other"] == 30 and "만수" not in det.theory["why"]
    det("네", answer("음.", blank_change=20, why="케이크 얘기를 숨긴다."))      # 내가 모르는 비밀이 든 근거는 버리고, 점수도 안 움직인다
    assert det.theory["blank"] == 50


# ------------------------------------------------------------------ 말 바꾸기
def test_quotes_the_earlier_words(det):
    det.hear("저는 옥상에 안 갔어요")
    look = ("search_statements", {"query": "옥상"})
    r = det("옥상에서 다인이랑 있었어요", look, answer("아까는 「옥상에 안 갔어요」라고 하셨습니다.", clash_words=[1, 2], lie_change=50, why="말이 바뀌었다."))
    assert "옥상에 안 갔어요" in r["lines"][0]["text"] and det.theory["lie"] == 50 + MOVE
    assert det.s.flags["pointed"] == [1, 2]
    assert not det.w.det._claims(det.s, {"asked": []})                       # 뒤 수사가 같은 말로 또 찾아오지 않는다


@pytest.mark.parametrize("bad", [
    dict(line="「옥상에는 절대로 안 갔습니다」라고 하셨죠."),                 # 하지 않은 말을 인용
    dict(line="아까 말씀과 다릅니다.", clash_words=[1, 2]),                   # 원문 없이 짚음
    dict(line="「다인이랑 있었어요」라고 하셨죠.", clash_words=[2]),           # 부딪히는 게 없음
])
def test_a_clash_without_real_words_is_sent_back(det, bad):
    det.hear("저는 옥상에 안 갔어요")
    det("다인이랑 있었어요", answer(**bad, lie_change=20), answer("그렇군요."))
    assert det.llm.sent[1][-1]["content"][0]["is_error"] and det.theory["lie"] == 50


def test_forgetting_is_not_a_lie(det):
    det.hear("다인이랑 안 싸웠어요")
    look = ("search_statements", {"query": "싸움"})
    blame = answer("「안 싸웠어요」라고 하셨습니다.", clash_words=[1, 2], lie_change=20)
    det("모르겠어요. 기억이 안 나요", look, blame, blame)
    assert det.theory["lie"] == 50 and det.s.flags["pointed"] == []
    talk = Talk(det.w, det.s, "x", None, False)
    assert talk.blank({"text": "아무것도 기억이 안 나요."}) and not talk.blank({"text": "기억이 안 나요. 옥상에는 안 갔어요"})


def test_evidence_can_clash(det):
    det.s.clues += ["MSG"]
    r = det("저는 메시지 안 보냈어요", ("check_evidence", {"query": "메시지"}), answer("「메시지 안 보냈어요」라고 하셨는데 기록이 있습니다.", clash_words=[1], clash_with=["MSG"], lie_change=9))
    assert r["steps"][0]["tool"] == "check_evidence" and det.theory["lie"] == 59
    det("저는 문 안 열었어요", answer("「문 안 열었어요」라고요.", clash_words=[2], clash_with=["GATE"], lie_change=9), answer("네."))
    assert det.theory["lie"] == 59                                            # 형사가 안 가진 증거로는 못 짚는다


# ------------------------------------------------------------------ 할머니에게 묻기
def ask(question="무슨 소리 들으셨습니까?", npc="sunja"):
    return ("ask_witness", {"npc": npc, "question": question})


def test_rooms_match_the_screen():
    js = (Path(__file__).resolve().parents[2] / "frontend/js/witness/places.js").read_text(encoding="utf-8")
    rows = re.findall(r"^  (\d): \{ ward: \[(.*?)\], hall: \[(.*?)\] \},$", js, re.M)
    assert {int(n): tuple(tuple(re.findall(r"at\('(\w+)'", side)) for side in (ward, hall) if side) for n, ward, hall in rows} == ROOMS


@pytest.mark.parametrize("ch,here", [(1, ["sunja"]), (2, ["doyun"]), (3, ["doyun"]), (4, ["mansu", "sunja"])])
def test_only_people_in_the_same_room(det, ch, here):
    det.chapter(ch)
    for who in ("sunja", "doyun", "sera", "mansu"):
        r = det(f"{who} 한테 물어보세요", ask(npc=who, question="뭘 보셨습니까?"), answer(f"네 {who}."))
        assert bool(r["steps"]) == (who in here), who


def test_grandma_answers_once_and_nothing_of_mine_changes(det):
    det.w.talk(det.s, "sunja", "sound", None, None)
    before, clues, words = det.s.npc["sunja"].model_dump(), list(det.s.clues), [t.model_dump() for t in det.s.testimonies]
    kept = det.w.memory._col("mem_sunja").count()
    det.llm.grandma = "젊은 여자 목소리였어."
    r = det("할머니가 들으셨대요", [ask(), ask("또 뭘 들으셨습니까?")], answer("들었습니다."))
    assert len(det.llm.asked) == 1 and det.results()[1].startswith(tr("det.once"))
    assert r["steps"] == [{"tool": "ask_witness", "query": "무슨 소리 들으셨습니까?", "found": ["젊은 여자 목소리였어."], "count": 1, "who": "박말례"}]
    assert (det.s.npc["sunja"].model_dump(), det.s.clues, [t.model_dump() for t in det.s.testimonies]) == (before, clues, words)
    assert det.w.memory._col("mem_sunja").count() == kept


def test_grandma_only_uses_what_is_already_out(det):
    det("할머니한테 물어보세요", ask(), answer("네."))
    first = det.llm.asked[0]
    assert "쌀을 여섯 번" in first.prompt and "다투는 소리" not in first.prompt and "형사" in first.prompt      # 아직 내가 못 들은 얘기는 안 준다
    assert "공구통" not in first.prompt and "커튼 너머" not in first.prompt and "발목" not in first.system         # 속으로만 아는 기억도, 인물 설정도
    det.w.talk(det.s, "sunja", "sound", None, None)
    det("다시 물어보세요", ask(), answer("그렇군요."))
    assert "다투는 소리" in det.llm.asked[1].prompt and "창밖" not in det.llm.asked[1].prompt


@pytest.mark.parametrize("slip", ["창밖에서 났어.", "강 씨가 새벽에 올라가더라고.", "관리인이 손을 밟았다던데.", LLMError("network: x")])
def test_grandma_cannot_spill(det, slip):
    det.llm.grandma = slip
    r = det("할머니한테 물어보세요", ask(), answer("네."))
    assert r["steps"][0]["found"] == ["그건 난 몰러."] and not r.get("failed")


def test_suspects_only_repeat_what_they_said(det):
    det.chapter(2)
    det.w.talk(det.s, "doyun", "night", None, None)
    r = det("도윤이한테 물어보세요", ask("그날 어디 계셨습니까?", "doyun"), answer("네."))
    assert det.llm.asked == [] and "안 만났" in r["steps"][0]["found"][0]                       # 하던 거짓말 그대로. 새로 말하게 하지 않는다


# ------------------------------------------------------------------ 남은 질문
def test_open_question_comes_back_twice_at_most(det):
    q = "그때 문은 열려 있었습니까?"
    det("비가 왔어요", answer(f"그렇군요. {q}", question=q))
    assert det.s.flags["left"]["q"] == q
    det("배고파요", answer(f"드시죠. {q}", question=q, question_again=True))
    assert q in det.llm.sent[0][0]["content"] and det.s.flags["asks"][0]["n"] == ASKS and det.s.flags["left"] is None
    det("졸려요", answer(f"그럼 다시, {q}", question=q), answer("쉬세요."))
    assert tr("det.fix_again") in det.results() and tr("det.twice", list=f"- {q}") in det.llm.sent[0][0]["content"]


def test_answered_question_is_dropped(det):
    q = "그때 문은 열려 있었습니까?"
    det("비가 왔어요", answer(q, question=q))
    det("네 열려 있었어요", answer("적겠습니다.", left_answered=True))
    assert det.s.flags["left"] is None
    det("그리고요", answer("듣고 있습니다.", question="안 물어본 질문입니까?"))                  # 대사에 없는 질문은 안 적는다
    det("음", answer("천천히 하세요.", question='""'))
    assert det.s.flags["left"] is None


# ------------------------------------------------------------------ 새지 않는다, 막히지 않는다
@pytest.mark.parametrize("line", ["강만수 씨를 의심하십니까?", "케이크 때문에 다투셨죠?", "단추를 쥐고 계셨습니다.", "누가 손을 밟았습니까?", "점수는 보여 드릴 수 없습니다.", ""])
def test_leaks_are_replaced_by_the_script(det, line):
    r = det("무슨 일이 있었던 걸까요", *[answer(line, blank_change=5)] * 5)
    assert r["lines"][0]["text"] == "그건 아직 말씀드릴 수 없습니다." and "theory" not in det.s.flags


def test_does_not_confirm_who_did_it(det):
    det("강만수 아저씨가 범인이죠?", answer("강만수 씨가 범인이 맞습니다."), answer("저도 모릅니다. 강만수 씨는 왜 떠올렸습니까?"))
    assert det.llm.sent[1][-1]["content"][0]["is_error"]


def test_my_own_words_may_be_repeated(det):
    r = det("누가 제 손을 밟은 것 같아요", answer("누가 밟았는지는 봤습니까?"))
    assert "밟았" in r["lines"][0]["text"] and len(det.llm.sent) == 1


def test_lost_ai_gives_my_words_back(det):
    def broken(**kw):
        raise LLMError("network: x")
    det.w.det.llm.investigate = lambda *a, **k: broken()
    r = det("안녕하세요")
    assert r["failed"] and not det.s.flags.get("said") and "theory" not in det.s.flags
    assert det.w.agent.health.state == "lost"
    det.s.clues.append("MSG")
    assert det(None, clue="MSG")["lines"][0]["text"] == "…다시 말씀해 주시겠습니까."            # 증거를 내민 건 지금처럼 대본으로 받는다


def test_script_and_topics_do_not_call_ai(det):
    det.s.clues.append("BRUISE")
    det.w.talk(det.s, "det", None, None, "BRUISE")
    det.w.talk(det.s, "det", None, "발견됐을 때 얘기해 주세요", None)
    det.w.talk(det.s, "det", "scene", None, None)
    assert det.llm.sent == []


def test_evidence_with_words_keeps_both(det):
    det.s.clues.append("MSG")
    det("이거 제가 보낸 거 맞아요", answer("알겠습니다."), clue="MSG")
    assert det.s.flags["said"][0]["text"] == "이거 제가 보낸 거 맞아요" and det.s.flags["said"][0]["clue"] == "MSG"


def test_background_work_reads_but_never_saves_theory(det):
    det("저는 옥상에 안 갔어요", answer("네.", blank_change=20, why="겁먹었다."))
    before = json.dumps(det.s.flags, ensure_ascii=False)
    det.llm.turns, det.llm.sent = [[("decide", {"quotes": [], "belief_change": 0, "note": "", "move": "wait", "line": ""})]], []
    det.w.det.work(det.s)
    assert "blank 정말 기억이 없다 70" in det.llm.sent[0][0]["content"] and json.dumps(det.s.flags, ensure_ascii=False) == before


def test_saved_copy_and_old_saves(tmp_path, mem):
    """서버를 거쳐도 점수와 질문이 다음 요청과 저장 칸으로 이어지고, 가설이 없던 옛 판도 이어서 할 수 있다"""
    q = "그때 문은 열려 있었습니까?"
    llm = Fake([answer(q, question=q, blank_change=20, why="기억이 없다고 한다.")], [answer("네.", left_answered=True)])
    c = TestClient(create_app(store=Store(tmp_path / "t.db"), memory=mem, llm=llm))
    sid = c.post("/api/w/new").json()["sid"]
    st = lambda r: r.json()["state"]["detective"]["theory"]
    assert st(c.get("/api/w/state", params={"sid": sid})) == {"lie": 50, "blank": 50, "other": 10, "why": None}
    r = c.post("/api/w/talk", json={"sid": sid, "npc": "det", "text": "비가 왔어요"})
    assert st(r)["blank"] == 70 and r.json()["steps"] == []
    c.put("/api/slots/1", json={"sid": sid})
    c.post("/api/w/talk", json={"sid": sid, "npc": "det", "text": "네 열려 있었어요"})
    assert q in llm.sent[1][0]["content"] and "정말 기억이 없다 70" in llm.sent[1][0]["content"]
    assert st(c.post("/api/slots/1/load"))["blank"] == 70


def test_english(det, tmp_path, mem):
    with using("en"):
        w = Witness(Store(tmp_path / "e.db"), mem, Fake([("search_statements", {"query": "roof"})], [answer("You told me “I never went to the roof.” Which is it?", clash_words=[1, 2], lie_change=10,
                                                                                                          why="Her story changed.", question="Which is it?")]), lang="en")
        s = w.new()
        s.flags |= {"chapter": 4, "ch4": True, "said": [{"n": 1, "to": "det", "ch": 1, "text": "I never went to the roof."}]}
        r = w.talk(s, "det", None, "Dain and I were up on the roof.", None)
        assert "never went" in r["lines"][0]["text"] and s.flags["theory"]["lie"] == 60 and s.flags["left"]["q"] == "Which is it?"
        assert not re.search("[가-힣]", json.dumps(w.det.llm.sent, ensure_ascii=False))
    assert w.det.theory(s)["why"] is None                                       # 다른 언어로 적은 근거는 안 보여 준다


def test_tools_are_strict():
    for t in TALK_TOOLS:
        assert t["strict"] and set(t["input_schema"]["required"]) == set(t["input_schema"]["properties"])


def test_same_answer_twice_is_sent_back_once(det):
    det("비가 왔어요", answer("비가 그친 건 새벽이라고 들었습니다."))
    r = det("바람도요", answer("비가 그친 건 새벽이라고 들었습니다."), answer("바람까지 불었군요."))
    assert tr("det.fix_repeat") in det.results() and r["lines"][0]["text"] == "바람까지 불었군요."


def test_presented_evidence_counts_as_one_side_of_a_clash(det):
    det.hear("메시지 보낸 적 없어요")
    det.s.clues.append("MSG")
    det(None, ("search_statements", {"query": "메시지"}), answer("「메시지 보낸 적 없어요」라고 하셨습니다.", clash_words=[1], lie_change=10), clue="MSG")
    assert det.theory["lie"] == 60 and tr("det.older", n=1) in det.llm.sent[0][0]["content"]

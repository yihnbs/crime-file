"""목격자의 네 사람이 스스로 도구를 골라 답한다 (app/witness_minds.py)"""
import json

import pytest

from app.content import load_content
from app.memory import FakeEmbedder, Memory
from app.state import Store
from app.witness import Witness
from tests.test_suspect import DOWN, Fake, look, say


@pytest.fixture(scope="module")
def mem():
    return Memory(load_content(), FakeEmbedder())


@pytest.fixture
def ward(mem, tmp_path):
    def start(npc, text, *turns, lang="ko", clue=None, setup=None):
        w = Witness(Store(tmp_path / "w.db"), mem, Fake(*(t if isinstance(t, (list, Exception)) else [t] for t in turns)), lang=lang, trace=tmp_path / "t.jsonl")
        s = w.new()
        s.flags |= {"chapter": 3, "ch2": True, "ch3": True}
        if setup:
            setup(s)
        return w, s, w.talk(s, npc, None, text, clue)
    return start


def told(w, n=-1):
    return " ".join(b["content"] for b in w.agent.llm.sent[n][-1]["content"] if b["type"] == "tool_result")


def test_stories_come_only_from_the_search(ward):
    w, s, out = ward("sera", "다인이는 집에서 어떤 동생이었어?", [look(query="집에서 다인이")], say("늦게 오면 까치발로 걸었어.", reveals=["home"], sources=[{"claim": "까치발", "from": "home"}]))
    assert "까치발" not in str(w.agent.llm.sent[0]) and "까치발" in told(w)
    assert out["lines"][0]["text"] == "늦게 오면 까치발로 걸었어." and [x["tool"] for x in out["steps"]] == ["search_memory"]
    assert "home" in s.flags["heard"]["sera"]      # 들려준 화제로 적힌다


def test_the_log_has_the_right_name(ward, tmp_path):
    ward("sunja", "할머니 안녕하세요", say("그래, 좀 어뗘."))
    row = json.loads((tmp_path / "t.jsonl").read_text(encoding="utf-8"))
    assert (row["npc"], row["name"]) == ("sunja", "박말례")      # 상장 전야의 오순자가 아니다


def test_a_story_tied_to_a_clue_is_told_by_the_script(ward):
    w, s, out = ward("sunja", "그게 대체 어느 쪽이었을까요, 그 소리요", [look(query="소리")], say("글쎄다.", reveals=["where"], sources=[]), setup=lambda s: s.clues.append("FIGHT"))
    assert "창밖" not in str(w.agent.llm.sent)     # AI 는 그 내용을 못 본다
    if "where" in str(w.agent.llm.sent[0]):
        assert any("창밖" in x["text"] for x in out["lines"])


def test_a_secret_never_gets_out(ward):
    w, s, out = ward("mansu", "그날 옥상에서 무슨 일이 있었어요?", say("내가 손을 밟았어."), say("내가 손을 밟았어."))
    assert "밟" not in out["lines"][0]["text"]


def test_what_was_shown_can_be_looked_at_again(ward):
    w, s, out = ward("doyun", "아까 그거 어떻게 생각해?", [look("look_evidence", "사진")], say("모르겠어."), setup=lambda s: (s.clues.append("SLEEVE"), s.flags.update(showed={"doyun": ["SLEEVE"]})))
    assert w.clues["SLEEVE"]["name"] in told(w)


def test_lost_line_gives_the_words_back(ward):
    _, s, out = ward("sera", "잠은 좀 잤어?", DOWN)
    assert out["failed"] and out["lines"] == []


def test_english_is_ready_too(ward):
    w, s, out = ward("sera", "What was Dain like at home?", [look(query="Dain at home")], say("She walked on tiptoe.", reveals=["home"], sources=[{"claim": "tiptoe", "from": "home"}]), lang="en")
    assert "tiptoe" in told(w) and "{" not in w.agent.llm.kw["system"][0]["text"] and out["lines"][0]["text"] == "She walked on tiptoe."


def test_two_shrugs_in_a_row_are_sent_back(ward):
    """잇달아 모른다고만 하면 한 번 돌려보낸다. 그래도 모르면 그대로 둔다"""
    w, s, out = ward("sera", "그때 누가 있었어?", say("언니도 잘 모르겠어."), say("모르겠어. 도윤이한테 물어봐."),
                     setup=lambda s: s.npc["sera"].history.extend([{"who": "한여름", "text": "몇 시였어?"}, {"who": "오세라", "text": "몇 시인지는 모르겠어."}]))
    assert len(w.agent.llm.sent) == 2 and out["lines"][0]["text"] == "모르겠어. 도윤이한테 물어봐."


def test_the_first_shrug_is_fine(ward):
    w, _, out = ward("sera", "그때 누가 있었어?", say("언니도 잘 모르겠어."))
    assert len(w.agent.llm.sent) == 1 and out["lines"][0]["text"] == "언니도 잘 모르겠어."


def test_her_dialect_stays(ward):
    _, _, out = ward("sunja", "할머니 뭐 드세요?", say("귤이여."))
    assert out["lines"][0]["text"] == "귤이여."      # 상장 전야의 순자는 안 쓰는 말끝이다


def test_what_she_noted_last_time_comes_back(ward):
    w, s, _ = ward("sera", "언니 왔어?", say("응, 왔어.", goal_note="안심시켰다."))
    assert s.log[-1]["note"] == "안심시켰다." and "안심시켰다" not in str(w.agent.llm.sent)
    w.talk(s, "sera", None, "언니는 안 무서웠어?", None)
    assert "안심시켰다" in str(w.agent.llm.sent[-1])

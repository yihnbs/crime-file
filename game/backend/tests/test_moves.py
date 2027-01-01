"""대화가 끝난 뒤 인물이 스스로 하는 일 (app/moves.py)"""
import pytest

from app import moves
from app.content import load_content
from app.llm import Health, LLMError, MockLLM
from app.state import new_state

C = load_content()


class Picks:
    """정해 둔 도구를 차례로 부르는 가짜 AI. 안 받아들여지면 다음 것을 부른다"""
    name = "fake"

    def __init__(self, *calls):
        self.calls, self.briefs, self.back = list(calls), [], []

    def investigate(self, system, brief, tools, use, done, turns, last, until=None, **_):
        self.briefs.append(brief)
        for _ in range(turns):
            name, args = self.calls.pop(0)
            assert name in [t["name"] for t in tools]
            self.back.append(use(name, args))
            if done():
                return
        raise LLMError("no decision")


class Shelf:
    def __init__(self):
        self.rows = []

    def remember(self, npc, sid, text, importance=2):
        self.rows.append((npc, text))


def asked(*lines):
    s = new_state(C)
    s.phase = "day"
    for l in lines or ("모니터에 있는 사진은 뭐예요?", "이사님이랑 사이가 어땠어요?"):
        s.npc["sua"].history += [{"who": "형사", "text": l}, {"who": "백수아", "text": "…네."}]
    return s


TELL = ("tell", {"to": "boss", "line": "대표님, 형사님이 사진을 물어보셨어요.", "why": "겁이 나서"})
GO = ("go", {"line": "백 대리한테 사진을 물어보셨다면서요?", "why": "궁금해서"})


def test_one_tells_and_the_other_comes():
    s, llm, shelf = asked(), Picks(TELL, GO), Shelf()
    x = moves.decide(C, s, "sua", ["sua", "boss", "sunja"], llm, Health(llm))
    assert not s.flags.get("ai_calls") and "사진" in llm.briefs[1] and "사이가" not in llm.briefs[1]      # 들은 사람은 전한 말만 안다
    assert moves.take(C, s, x, shelf) == {"who": "boss", "line": GO[1]["line"]}
    assert [n for n, _ in shelf.rows] == ["sua", "boss"] and s.npc["boss"].history[-1]["text"] == GO[1]["line"] and s.flags["ai_calls"] == 2
    assert not moves.due(C, s, "sua", ["boss", "sunja"])      # 한 토막에 한 번만 전한다


def test_if_nobody_tells_the_one_who_saw_decides():
    s, llm, shelf = asked(), Picks(("keep", {"why": "괜히 일이 커진다"}), ("stay", {"why": "두고 보자"})), Shelf()
    x = moves.decide(C, s, "sua", ["sunja", "boss"], llm, Health(llm))
    assert x["to"] == "boss" and "사진" not in llm.briefs[1]      # 본 사람은 무슨 얘기였는지 모른다
    assert moves.take(C, s, x, shelf) is None and [n for n, _ in shelf.rows] == ["boss"]      # 안 와도 본 것은 기억한다


@pytest.mark.parametrize("line", ["범인은 백 대리입니다.", "그날 밤 8시 17분에 백 대리를 봤습니다.", "가" * 200])
def test_bad_first_words_are_sent_back(line):
    s, llm = asked(), Picks(TELL, ("go", {"line": line, "why": ""}), GO)
    x = moves.decide(C, s, "sua", ["boss"], llm, Health(llm))
    assert llm.back[1][1] and x["line"] == GO[1]["line"]


def test_secrets_never_walk_over():
    for n, c in C.characters.items():
        for f in c["facts"]:
            if f.get("secret") and f.get("keywords"):
                assert moves._bad(C, asked(), n, f"{f['keywords'][0]} 얘기 들으셨어요?", "")


def test_nothing_happens_after_hello_or_when_alone():
    s, llm = new_state(C), Picks()
    s.phase = "day"
    assert moves.decide(C, s, "sua", ["boss"], llm, Health(llm)) is None
    assert moves.decide(C, asked(), "sua", ["sua"], llm, Health(llm)) is None


def test_without_ai_the_written_ones_come():
    llm = MockLLM()
    x = moves.decide(C, asked(), "sua", ["boss"], llm, Health(llm))
    assert moves.take(C, asked(), x, Shelf())["who"] == "boss"
    assert all(not moves._bad(C, asked(), r["to"], r["line"], r["line"]) for r in moves.read("moves")["script"])

"""대화가 끝난 뒤 인물이 스스로 하는 일 (app/moves.py)"""
import pytest

from app import days, moves, village_minds
from app.content import load_content, load_village
from app.llm import Health, LLMError, MockLLM
from app.memory import FakeEmbedder, Memory
from app.state import Store, new_state
from app.witness import Witness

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
    x = moves.decide(moves.side(C, s), "sua", ["sua", "boss", "sunja"], llm, Health(llm))
    assert not s.flags.get("ai_calls") and "사진" in llm.briefs[1] and "사이가" not in llm.briefs[1]      # 들은 사람은 전한 말만 안다
    assert moves.take(moves.side(C, s), x, shelf) == {"who": "boss", "line": GO[1]["line"], "mine": None}
    assert [n for n, _ in shelf.rows] == ["sua", "boss"] and s.npc["boss"].history[-1]["text"] == GO[1]["line"] and s.flags["ai_calls"] == 2
    assert not moves.due(moves.side(C, s), "sua", ["boss", "sunja"])      # 한 토막에 한 번만 전한다


def test_each_one_may_look_first_and_then_decides():
    class Found(Shelf):
        def recall(self, npc, query, sid, bw, k=4, blocked=frozenset(), swap=None):
            return [{"text": "모니터에 사진을 붙여 두었다."}, {"text": "이사님이 한강 얘기를 했다."}]
    c = moves.Office(C, asked())
    llm = Picks(("recall", {"query": "사진", "why": "x"}), ("think_of", {"who": "boss", "why": "x"}), ("recall", {"query": "또", "why": "x"}), TELL, GO)
    x = moves.decide(c, "sua", ["boss"], llm, Health(llm), Found())
    assert x["looked"] == [["recall", "think_of"], []] and x["to"] == "boss"
    assert "모니터에 사진" in llm.back[0][0] and "강태오" in llm.back[1][0] and llm.back[2][1]      # 세 번째는 안 된다


def test_if_nobody_tells_the_one_who_saw_decides():
    s, llm, shelf = asked(), Picks(("keep", {"why": "괜히 일이 커진다"}), ("stay", {"why": "두고 보자"})), Shelf()
    x = moves.decide(moves.side(C, s), "sua", ["sunja", "boss"], llm, Health(llm))
    assert x["to"] == "boss" and "사진" not in llm.briefs[1]      # 본 사람은 무슨 얘기였는지 모른다
    assert moves.take(moves.side(C, s), x, shelf) is None and [n for n, _ in shelf.rows] == ["boss"]      # 안 와도 본 것은 기억한다


@pytest.mark.parametrize("line", ["범인은 백 대리입니다.", "그날 밤 8시 17분에 백 대리를 봤습니다.", "가" * 200])
def test_bad_first_words_are_sent_back(line):
    s, llm = asked(), Picks(TELL, ("go", {"line": line, "why": ""}), GO)
    x = moves.decide(moves.side(C, s), "sua", ["boss"], llm, Health(llm))
    assert llm.back[1][1] and x["line"] == GO[1]["line"]


def test_secrets_never_walk_over():
    for n, c in C.characters.items():
        for f in c["facts"]:
            if f.get("secret") and f.get("keywords"):
                assert moves._bad(moves.side(C, asked()), n, f"{f['keywords'][0]} 얘기 들으셨어요?", "")


def test_the_boss_does_not_bring_up_the_call_first():
    c, line = moves.side(C, asked()), "윤 이사가 형사님께 전화를 했다면서요?"
    assert moves._bad(c, "boss", line, "") and not moves._bad(c, "boss", line, "윤 이사 전화를 받았습니다")


def test_the_table_remembers_what_i_said(tmp_path, monkeypatch):
    from app import rise
    rows = [{"text": f"옛일 {i}"} for i in range(6)] + [{"text": "소담이 콩을 같이 골라 준다고 했다"}]
    monkeypatch.setattr(village_minds._Drawer, "__init__", lambda self, *a: None)
    monkeypatch.setattr(village_minds._Drawer, "recall", lambda self, *a: rows)
    c = village("v3_day", 3)
    assert rise._recall(c.s, "malsuk", "같이 가요", Shelf())[-1] == rows[-1]["text"]


def test_nothing_happens_after_hello_or_when_alone():
    s, llm = new_state(C), Picks()
    s.phase = "day"
    assert moves.decide(moves.side(C, s), "sua", ["boss"], llm, Health(llm)) is None
    assert moves.decide(moves.side(C, asked()), "sua", ["sua"], llm, Health(llm)) is None


def test_without_ai_the_written_ones_come():
    llm = MockLLM()
    x = moves.decide(moves.side(C, asked()), "sua", ["boss"], llm, Health(llm))
    assert moves.take(moves.side(C, asked()), x, Shelf())["who"] == "boss"
    assert all(not moves._bad(moves.side(C, asked()), r["to"], r["line"], r["line"]) for r in moves.read("moves")["cases"]["ipo"]["script"])


# ------------------------------------------------------------------ 수상한 마을
V = load_village()


def village(beat="v1_walk", day=1):
    s = new_state(V)
    s.flags["case"], s.day = "village", day
    days.enter(V, s, beat)
    c = moves.side(V, s)
    c.history("gapsu").extend([{"who": "손님", "text": "감자가 진짜 백 개예요?"}, {"who": "갑수", "text": "그럼!"}] * 2)
    return c


def test_a_neighbour_who_heard_feels_it():
    c, shelf = village(), Shelf()
    llm = Picks(("tell", {"to": "malsuk", "line": "손님이 내 감자를 물어보데!", "why": ""}), ("go", {"line": "아이고, 갑수 감자를 물어봤다며?", "why": "", "feel": 99}))
    x = moves.decide(c, "gapsu", ["malsuk", "eunchan"], llm, Health(llm))
    assert x["feel"] == moves.FEEL and moves.take(c, x, shelf)["who"] == "malsuk"      # 한 번에 조금만 달라진다
    assert c.s.flags["ai_talk"]["malsuk"]["trust"] == 50 + moves.FEEL and [n for n, _ in shelf.rows] == ["v_gapsu", "v_malsuk"]


def test_enough_kind_words_open_a_heart_and_i_notice():
    c = village()
    c.s.flags["ai_talk"]["malsuk"] = {"trust": 62}
    x = {"from": "gapsu", "to": "malsuk", "told": "착하더라.", "line": "이리 와.", "feel": 5, "calls": 2, "spot": "v1_walk"}
    assert moves.take(c, x, Shelf())["mine"] and village_minds.heart(c.s, "malsuk") == "open"


def test_what_was_decided_before_the_scene_changed_is_dropped():
    c = village("v2_day", 2)
    x = {"from": "gapsu", "to": "malsuk", "told": None, "line": "이리 와.", "feel": 5, "calls": 2, "spot": "v1_walk"}
    assert moves.take(c, x, Shelf()) is None and not c.s.flags.get("moves")


def test_village_secrets_stay_in():
    c = village()
    for n in c.cast:
        for w in c.secrets(n)[0]["keywords"]:
            assert moves._bad(c, n, f"{w} 얘기를 했어.", "")


def test_village_without_ai():
    llm, c = MockLLM(), village()
    x = moves.decide(c, "gapsu", ["malsuk"], llm, Health(llm))
    assert "갑수하고" in x["line"] and moves.take(c, x, Shelf())["who"] == "malsuk"
    late = village("v3_day", 3)
    assert moves.decide(late, "gapsu", ["malsuk"], llm, Health(llm)) is None      # 소문이 돈 날에는 정해 둔 인사가 안 맞는다
    for r in c.d["script"]:
        assert not moves._bad(c, r["to"], r["line"].format(name="정식"), "정식")


# ------------------------------------------------------------------ 기억을 잃은 목격자
@pytest.fixture
def ward(tmp_path):
    w = Witness(Store(tmp_path / "w.db"), Memory(days.shelf(C), FakeEmbedder()), MockLLM())
    s = w.new()
    s.flags["chapter"] = 2
    s.npc["doyun"].history = [{"who": "한여름", "text": "너 그날 거기 있었어?"}, {"who": "최도윤", "text": "없었어."}] * 2
    return moves.Ward(w, s)


def test_someone_can_go_and_tell_the_detective(ward):
    llm = Picks(("tell", {"to": "det", "line": "한여름이 저한테 그날 거기 있었냐고 물었어요.", "why": ""}), ("stay", {"why": "", "feel": -6}))
    x = moves.decide(ward, "doyun", ["sera"], llm, Health(llm))      # 형사는 다른 방에 있다: 듣기만 하고 걸어오지는 못한다
    assert x["line"] is None and moves.take(ward, x, Shelf()) is None
    assert ward.w.det.file(ward.s.sid)["belief"] == 44


def test_ward_keeps_quiet_about_what_i_have_not_found(ward):
    assert moves._bad(ward, "det", "최도윤 씨와 무슨 얘기를 했습니까?", "") and not moves._bad(ward, "det", "최도윤 씨와 무슨 얘기를 했습니까?", "최도윤 세라")
    for n in ward.cast:
        for f in ward.secrets(n):
            assert not f.get("keywords") or moves._bad(ward, n, f"{f['keywords'][0]} 얘기 들었어?", "")


def test_nobody_moves_in_the_first_chapter_or_while_the_detective_is_coming(ward):
    ward.s.flags["chapter"] = 1
    assert not moves.due(ward, "doyun", ["sera"])
    ward.s.flags["chapter"] = 2
    assert moves.due(ward, "doyun", ["sera"])
    ward.w.store.put_casefile(ward.s.sid, ward.w.det.file(ward.s.sid) | {"ask": {"text": "?", "quotes": [], "key": None}})
    assert not moves.due(ward, "doyun", ["sera"])


def test_ward_without_ai(ward):
    llm = MockLLM()
    x = moves.decide(ward, "doyun", ["sera"], llm, Health(llm))
    assert moves.take(ward, x, Shelf())["who"] == "sera" and all(not moves._bad(ward, r["to"], r["line"], "") for r in ward.d["script"])


def test_words_from_an_answer_are_asked_the_way_i_talk_to_them():
    from app import dig
    assert dig.found("witness", "mansu", "난간은 멀쩡했어.")[0]["say"].endswith("주세요.") and dig.found("witness", "sera", "난간은 몰라.")[0]["say"].endswith("줘.")
    assert not dig.found("witness", "sera", "나는 네 편이야.")

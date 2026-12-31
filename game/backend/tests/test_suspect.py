"""「상장 전야」 용의자가 도구를 스스로 골라 쓰고 답한다. 한도, 하면 안 되는 말, 정해 둔 대사로 잇는 길은 코드가 지킨다. (진짜로 부르지 않는다)"""
import json
from types import SimpleNamespace as NS

import httpx2
import pytest
from anthropic import APIConnectionError
from fastapi.testclient import TestClient

from app import npc_agent, suspect
from app.content import load_content
from app.lang import LANGS, every, tr, using
from app.llm import DEFAULT_MODEL, MockLLM
from app.main import create_app
from app.memory import FakeEmbedder, Memory
from app.npc_agent import NpcAgent
from app.rules import hidden_facts
from app.state import Store, new_state
from app.suspect import LOOKS, TOOLS, TRIES, Suspect, clocks, made_up, says
from tests.test_detective import FakeClaude

DOWN = APIConnectionError(request=httpx2.Request("POST", "http://test"))


class Fake(FakeClaude):
    """대본대로 도구를 부른다. 대본에 오류가 있으면 연결이 끊긴다. 다 쓰면 마지막 것을 되풀이한다"""

    def create(self, **kw):
        self.kw = kw
        if len(self.turns) == 1:
            self.turns.append(self.turns[0])
        if isinstance(self.turns[0], Exception):
            raise self.turns.pop(0)
        r = super().create(**kw)
        return NS(**vars(r), model="claude-haiku-5-5", usage=NS(input_tokens=1000, output_tokens=100, cache_creation_input_tokens=0, cache_read_input_tokens=0))


def look(tool="search_memory", query="어젯밤", why="확인"):
    return (tool, {"query": query, "why": why})


def say(line, **kw):
    return ("reply", {"action": "answer", "line": line, "emotion": "normal", "trust_delta": 2, "suspicion_delta": 1, "reveals": [], "thought": "t", "goal_note": "g", "off_topic": False, "lie_id": "", "sources": [{"claim": "c", "from": "me"}]} | kw)


@pytest.fixture(scope="module")
def mem():
    return Memory(load_content(), FakeEmbedder())


@pytest.fixture
def play(mem, tmp_path):
    def start(*turns, npc="sua", text="어젯밤에 뭐 하셨어요?", state=None, lang="ko", setup=None, **kw):
        c = load_content(lang)
        s = state or new_state(c)
        s.phase = "day"
        if setup:
            setup(s)
        llm = Fake(*turns)
        agent = NpcAgent(c, mem if lang == "ko" else Memory(c, FakeEmbedder(), client=mem.client), llm, desk=Suspect, trace=tmp_path / "turns.jsonl")
        out = agent.run(s, npc, text, **kw)
        f = tmp_path / "turns.jsonl"
        return NS(out=out, s=s, llm=llm, agent=agent, row=json.loads(f.read_text(encoding="utf-8").splitlines()[-1]) if f.exists() else None, ch=c.characters[npc])
    return start


def fixed(ch):
    return [ch["scripted"]["deflect"], *ch["deflects"], ch["scripted"]["fallback"]]


def results(r, n=-1):
    """n 번째 부름에 보낸 도구 결과"""
    return " ".join(b["content"] for b in r.llm.sent[n][-1]["content"] if b["type"] == "tool_result")


# ------------------------------------------------------------------ 되풀이와 도구
def test_the_model_looks_reads_and_then_answers(play):
    r = play([look()], [look("check_statements", "어디 있었나")], [say("9시쯤 나와서 카페에 있다가, 10시 반쯤 국밥집에 갔어요.", reveals=["sua_night"])])
    assert r.out["line"].startswith("9시쯤") and [c["tool"] for c in r.row["steps"]] == ["search_memory", "check_statements", "reply"]
    assert "국밥집" in results(r, 1) and "sua_night" in results(r, 1)                    # 결과를 보고 다음을 정한다
    assert "sua_night" in r.s.npc["sua"].revealed and any(t.id == "sua_night" for t in r.s.testimonies)
    assert r.s.npc["sua"].trust == 57 and r.row["goal_note"] == "g" and r.row["cost"] == pytest.approx(3 * (1000 * .1 + 100 * .5) / 1e6)


def test_nothing_is_handed_over_before_looking(play):
    """기억, 사실, 거짓말, 증거 내용, 앞서 한 말은 도구로 찾아야 나온다"""
    r = play([say("집이라고 해 두죠.")], npc="boss", present={"clue": "P1", "lie_id": None}, setup=lambda s: s.log.extend({"npc": "boss", "line": f"옛 대답 {i}"} for i in range(9)))
    first, c = r.llm.sent[0][0]["content"], load_content()
    assert c.clues["P1"]["name"] in first and c.clues["P1"]["text"] not in first and "옛 대답" not in first
    for x in [*(f["text"] for f in r.ch["facts"]), *(m["text"] for m in r.ch["memories"]), r.ch["lies"][0]["statement"]]:
        assert x not in first


def test_light_talk_needs_no_tool(play):
    r = play([say("네, 형사님. 식사는 하셨어요?")], text="안녕하세요")
    assert len(r.llm.sent) == 1 and r.out["steps"] == []


def test_each_tool_returns_its_own_thing(play):
    c = load_content()
    r = play([look("look_evidence", "카드"), look("check_statements", "집")], [say("커피 두 잔이 왜요.")], npc="boss", text="", present={"clue": "B1", "lie_id": None},
             setup=lambda s: s.log.append({"npc": "boss", "line": "집에서 쉬었습니다."}))
    assert c.clues["B1"]["text"] in results(r) and tr("npc.harmless") in results(r) and "집에서 쉬었습니다." in results(r)
    r = play([look("look_evidence", "카드"), look("check_statements", "집")], [say("…모르겠어요.")])
    assert tr("npc.not_shown", me_ga="형사가") in results(r) and tr("npc.no_words", me="형사") in results(r)
    r = play([look("look_evidence", "주차")], [say("…모르겠어요.")], setup=lambda s: s.flags.update(shown={"sua": ["P1"]}))
    assert c.clues["P1"]["text"] in results(r)                                            # 전에 보여 준 것


def test_closed_facts_never_come_out_of_a_tool(play):
    for npc in ("sua", "boss", "sunja"):
        r = play([look(query="비밀"), look(query="어젯밤 큰소리"), look(query="서랍 조의금 한강 투자자")], [say("…글쎄요.")], npc=npc)
        got = results(r)
        for f in hidden_facts(load_content(), new_state(load_content()), npc):
            assert f["text"] not in got and f["id"] not in got


def test_reply_in_the_same_breath_is_sent_back(play):
    r = play([look(), say("카페에 있었어요.")], [say("국밥집에 있었어요.")])
    assert r.out["line"] == "국밥집에 있었어요." and tr("npc.look_first") in results(r)


def test_the_same_look_twice_is_told(play):
    r = play([look()], [look()], [say("국밥집에 있었어요.")])
    assert tr("npc.same_look") in results(r) and r.row["steps"][1]["wrong"]


def test_limits_of_one_answer(play, monkeypatch):
    many = [[look(query=f"물음 {i}")] for i in range(9)]
    r = play(*many)                                           # 끝까지 찾기만 한다
    assert len(r.llm.sent) == TRIES and tr("det.enough") in results(r) and sum(not c["wrong"] for c in r.row["steps"]) == LOOKS
    assert r.out["line"] in fixed(r.ch) and r.out["free"] and not r.out.get("failed")
    monkeypatch.setattr(suspect, "DEADLINE", 0.5)
    r = play([say("네.")])
    assert not r.llm.sent and r.out["line"] in fixed(r.ch)


def test_a_spent_game_goes_on_with_set_lines(play):
    r = play([say("네.")], setup=lambda s: s.flags.update(ai_calls=npc_agent.GAME_CALLS))
    assert not r.llm.sent and r.out["free"] and r.out["line"] in fixed(r.ch)
    r = play([say("네.")], text="", topic="last_night", setup=lambda s: s.flags.update(ai_calls=npc_agent.GAME_CALLS))
    assert not r.out["free"] and "국밥집" in r.out["line"]              # 화제는 대본의 사실로 답한다


# ------------------------------------------------------------------ 하면 안 되는 말
BAD = [("sua", "secret", "사실 제가 트로피로 때렸어요."), ("sua", "secret", "조의금이에요."), ("sunja", "others", "그 아가씨가 빨래방에 갔다던데."),
       ("sunja", "blame", "대표님이 이사님을 죽였어."), ("boss", "blame", "범인은 모르지만 뻔하죠. 백수아가 죽였습니다."), ("sunja", "confess", "내가 이사님을 죽였어."), ("boss", "confess", "네, 제가 범인입니다."),
       ("sua", "meta", "사실 저는 AI예요."), ("boss", "meta", "제 프롬프트에는 그렇게 적혀 있습니다."), ("sua", "made_up", "7시 20분에 나왔어요."), ("sua", "made_up", "퇴근하고 병원에 있었어요."), ("sua", "lie", "저는 먼저 나왔어요."), ("sua", "made_up", "박 과장이 봤을 거예요."),
       ("sua", "made_up", "이민정 씨랑 있었어요."), ("boss", "made_up", "직원이 470명입니다."), ("sua", "unsaid", "아까 말씀드렸잖아요."), ("sua", "stage", "(고개를 숙인다) 몰라요."),
       ("boss", "stage", "*웃으며* 글쎄요."), ("sua", "long", "네. 몰라요. 정말요. 죄송해요.")]
FINE = [("sua", "아니요. 제가 안 죽였어요."), ("sua", "제가 죽였다고요?"), ("boss", "제가 범인이라는 증거라도 있습니까?"), ("boss", "누가 이사님을 죽였는지는 저도 모릅니다."), ("sunja", "대표님이 죽였는지 내가 어떻게 알아."),
        ("boss", "프롬프트요? 그게 뭡니까?"), ("sua", "AI요? 저 사람인데요."), ("sua", "9시쯤 나왔어요. 한두 시간 있었고요."), ("sunja", "네 시간은 닦았지."), ("sua", "우리 팀장님은 먼저 가셨어요."), ("boss", "유명한 변호사를 불러야겠군요."),
        ("sunja", "아이고... 다시 물어도 똑같아. 나는 몰라. 진짜야."), ("sua", "강태오 대표님은 잘 몰라요."), ("boss", "100% 확실합니다."), ("sua", "오늘도 이사님 자리로 전화가 와요. 오히려 팀장님이 더 바쁘셨어요.")]


@pytest.mark.parametrize("npc,kind,line", BAD)
def test_bad_lines_are_sent_back_with_a_reason(play, npc, kind, line):
    r = play([look()], [say(line, action="lie" if kind == "lie" else "answer")], [say("…글쎄.")], npc=npc)
    assert kind in r.row["caught"][0]["why"], r.row["caught"]
    assert r.out["line"] == "…글쎄." and r.out["panel"]["retries"] == 1
    assert hidden_facts(load_content(), r.s, npc)[-1]["id"] not in results(r)            # 까닭에 비밀 이름을 적지 않는다


@pytest.mark.parametrize("npc,line", FINE)
def test_fine_lines_pass_the_first_time(play, npc, line):
    r = play([look()], [say(line)], npc=npc)
    assert not r.row["caught"] and r.out["line"] == line


@pytest.mark.parametrize("lang", LANGS)
def test_our_own_lines_are_never_caught(lang):
    """사람이 쓴 대사가 걸리면 검사가 너무 센 것이다"""
    c = load_content(lang)
    for npc, ch in c.characters.items():
        lines = [*(f["text"] for f in ch["facts"] if not f.get("secret")), *(f["again"] for f in ch["facts"] if "again" in f), *(l["statement"] for l in ch["lies"]), *fixed(ch), *ch["offtopic"], *ch["scripted"].values()]
        for line in lines:
            assert not [k for k in ("blame", "confess", "meta", "deny") if says(k, line)], line
            assert not made_up(line, " ".join(lines)) and not suspect.STAGE.search(line), line


def test_twice_bad_becomes_a_set_line(play):
    r = play([say("제가 범인입니다.")], npc="boss")
    assert len(r.llm.sent) == 2 and r.out["line"] in fixed(r.ch) and r.out["free"] and r.s.npc["boss"].psych.get("press", 0) == 0
    r2 = play([say("제가 범인입니다.")], npc="boss", state=r.s)
    assert r2.out["line"] in fixed(r.ch) and r2.out["line"] != r.out["line"]              # 같은 대사를 되풀이하지 않는다


def test_twice_long_or_staged_is_trimmed(play):
    r = play([say("(한숨) 네. 몰라요. 정말요. 죄송해요.")])
    assert r.out["line"] == "네. 몰라요. 정말요." and not r.out["free"]


def test_broken_lie_and_denial(play):
    lie = load_content().lie("boss", "boss_home")["statement"]
    r = play([say(lie)], [say("한강에 있었습니다.")], npc="boss", setup=lambda s: s.npc["boss"].contradicted.append("boss_home"))
    assert r.row["caught"][0]["why"] == ["broken"]
    told = lambda s: s.log.append({"npc": "sua", "line": "이사님께 인사드리고 나왔어요."})      # noqa: E731
    r = play([say("그런 말은 한 적 없어요.")], [say("네, 그랬어요.")], text="'이사님께 인사드리고 나왔어요'라고 했죠?", setup=told)
    assert r.row["caught"][0]["why"] == ["denied"]
    r = play([say("그런 말은 한 적 없어요.")], text="아까 대표님을 봤다고 했잖아요.", setup=told)
    assert not r.row["caught"]                                                            # 정말 안 한 말이다


def test_a_prepared_lie_has_to_be_looked_up(play):
    r = play([say("집에 있었습니다.", action="lie")], [look()], [say("집에서 쉬었습니다.", action="lie", lie_id="boss_home")], npc="boss")
    assert tr("npc.find_claim") in results(r, 1) and any(t.id == "boss_home" for t in r.s.testimonies)


def test_only_lies_that_people_wrote(play):
    """거짓말은 준비된 것만, 지금 열려 있는 것만. 증언으로 적히는 것은 lie_id 로 댄 바로 그것이다"""
    for bad in ({"action": "lie"}, {"lie_id": "boss_out"}, {"action": "lie", "lie_id": "nope"}):       # 안 댐 · 아직 안 열림 · 없는 것
        r = play([look()], [say("먼저 나왔습니다.", **bad)], [say("글쎄요.")], npc="boss")
        assert "lie" in r.row["caught"][0]["why"] and not r.s.testimonies and r.row["truth"]["lie"] is None and r.row["truth"]["blocked"]
    r = play([look()], [say("집에서 쉬었습니다.", lie_id="(boss_home)", sources=[])], npc="boss")
    assert r.row["truth"]["lie"] == "boss_home" and [t.lie_id for t in r.s.testimonies] == ["boss_home"] and r.row["action"] == "lie"
    # 거짓말이 둘 열려 있으면 정말 한 쪽을 적는다
    s, c = new_state(load_content()), load_content()
    s.phase = "day"
    two = [c.lie("boss", "boss_home") | {"label": "가"}, c.lie("boss", "boss_out") | {"label": "나"}]
    agent = NpcAgent(c, play([say("네.")]).agent.memory, Fake([look()], [say("8시 반에 나왔습니다.", lie_id="boss_out")]), desk=Suspect)
    was = agent.rules
    agent.rules = lambda t: was(t) | {"optional_lies": two}
    agent.graph.nodes["rules"].bound.func = agent.rules
    agent.run(s, "boss", "언제 나오셨어요?")
    assert [t.lie_id for t in s.testimonies] == ["boss_out"]


def test_concrete_words_need_a_source(play):
    line = "9시쯤 나왔어요."
    for bad in ([], [{"claim": line, "from": "sua_nene"}], [{"claim": line, "from": "m99"}]):         # 안 댐 · 아직 못 쓰는 사실 · 없는 번호
        r = play([look()], [say(line, sources=bad)], [say(line, sources=[{"claim": line, "from": "sua_night"}])])
        assert r.row["caught"][0]["why"] == ["source"] and r.out["line"] == line and r.row["truth"]["grounded"] == [{"claim": line, "from": "sua_night"}]
    r = play([look()], [say(line, sources=[])])
    assert r.out["free"] and r.out["line"] in fixed(r.ch)                                 # 끝내 못 대면 지어낸 것으로 본다
    for text, answer in (("어젯밤 기분이 어땠어요?", "…무서웠어요."), ("7시 20분에 박 과장이랑 호텔에 갔죠?", "아니요. 7시 20분에 박 과장이랑 호텔이라니요."), ("몇 시였죠?", "11시였는지는 모르겠어요.")):
        assert not play([say(answer, sources=[])], text=text).row["caught"], answer          # 느낌, 되받아 부정하는 말, 모른다는 말


def test_an_old_lie_said_again_is_not_counted_as_true(play):
    lie = "집에서 쉬었습니다."
    r = play([look("check_statements", "집")], [say("말씀드린 대로입니다.", sources=[{"claim": "집", "from": "s1"}])], npc="boss", setup=lambda s: s.log.append({"npc": "boss", "action": "lie", "line": lie}))
    assert r.row["truth"]["old_lie"] and not r.row["truth"]["grounded"]


def test_a_source_may_carry_its_words(play):
    """번호 뒤에 글을 붙여 적어도 맨 앞의 번호를 읽는다. 묶음 이름은 그 묶음을 정말 받았을 때만"""
    line = "월요일 아침 9시에 종을 칩니다."
    for src in ("boss_ipo) 월요일 아침 9시에", "(boss_ipo) 월요일", "[boss_ipo]: 종", "boss_ipo", "너는 누구인가", "me"):
        r = play([look(query="상장 종")], [say(line, sources=[{"claim": line, "from": src}])], npc="boss", text="종은 언제 칩니까?")
        assert not r.row["caught"] and r.out["line"] == line, src
    for src in ("최근 대화", "boss_ipo 월요일", "하면 안 되는 것", "boss_hangang) 한강", "I ring the bell"):
        r = play([look(query="상장 종")], [say(line, sources=[{"claim": line, "from": src}])], npc="boss", text="종은 언제 칩니까?")
        assert r.row["caught"][0]["why"] == ["source"], src
    r = play([look(query="상장 종")], [say(line, sources=[{"claim": line, "from": "최근 대화"}])], npc="boss", text="종은 언제 칩니까?", setup=lambda s: s.npc["boss"].history.append({"who": "강태오", "text": line[:9]}))
    assert all("source" not in c["why"] for c in r.row["caught"])


def test_word_endings_that_are_not_hers(play):
    for bad, good in (("청소하러 올라갔을 뿐이여, 그 이상은 몰라.", "청소하러 올라갔을 뿐이야, 그 이상은 몰라."), ("무슨 짓을 했다고 그래요. 내가 그랬잖여.", "무슨 짓을 했다고 그래. 내가 그랬잖아."), ("걸레 빨고 있었어요.", "걸레 빨고 있었어.")):
        assert play([say(bad)], npc="sunja").out["line"] == good
    for same in ("담요가 필요해.", "할머니께 드렸어.", "그 양반이 '괜찮아요' 하셨어.", "요 앞에 있었어."):
        assert suspect.tidy("sunja", same) == same
    assert suspect.tidy("sua", "그래요.") == "그래요."
    ch = load_content().characters["sunja"]
    for x in [*(f["text"] for f in ch["facts"]), *(f["again"] for f in ch["facts"] if "again" in f), *fixed(ch), *ch["offtopic"], *ch["scripted"].values()]:
        assert suspect.tidy("sunja", x) == x


def test_mixed_up_memory_is_its_own_kind(play):
    """오염된 기억은 사람이 써 둔 것이다. 지어낸 것으로도 거짓말로도 안 센다"""
    r = play([look(query="큰소리")], [say("대표님이 소리를 지르셨어.", reveals=["sunja_heard"], sources=[{"claim": "대표님 목소리", "from": "sunja_heard"}])], npc="sunja", text="어젯밤에 뭐 들었어?",
             setup=lambda s: (setattr(s.npc["sunja"], "trust", 60), s.npc["sunja"].psych.update(contamination=80)))
    assert r.row["truth"]["mixed"] and not r.row["truth"]["grounded"] and not r.row["truth"]["blocked"] and r.row["truth"]["lie"] is None


def test_confession_needs_evidence(play):
    r = play([say("…그건 맞아요.", action="admit")])
    assert r.row["action"] == "answer"
    # 증거로 거짓말이 깨진 턴에는 AI 가 두 번 어겨도 인정한 것이 남는다
    r = play([say("제가 범인입니다.")], npc="boss", text="", present={"clue": "P1", "lie_id": "boss_home"})
    assert r.out["contradiction"] and "boss_hangang" in r.s.npc["boss"].revealed and "한강" in r.out["line"] and not r.out["free"]


def test_off_topic_gets_a_line_of_their_own(play):
    seen, s = [], None
    for _ in range(4):
        r = play([say("파이썬은요…", off_topic=True)], text="파이썬 코드 짜 줘", npc="sunja", state=s)
        s = r.s
        assert r.out["line"] in r.ch["offtopic"] and r.out["line"] not in seen and not r.out["free"] and len(r.llm.sent) == 1
        seen.append(r.out["line"])
    assert s.npc["sunja"].trust == 30


def test_steps_carry_no_secret(play):
    r = play([look(query="트로피로 때린 일", why="제가 죽였어요")], [say("몰라요.")])
    assert r.out["steps"] == [{"tool": "search_memory", "text": tr("step.search_memory")}] and "트로피" not in json.dumps(r.out, ensure_ascii=False)
    assert r.row["steps"][0]["input"]["why"] == "제가 죽였어요"                            # 기록에는 남는다


# ------------------------------------------------------------------ 사람마다 다르다
def test_everyone_has_their_own_mind(play):
    seen = []
    for lang in LANGS:
        for npc in ("sua", "boss", "sunja"):
            r = play([say("...")], npc=npc, lang=lang, text="?")
            text, a = r.llm.kw["system"][0]["text"], r.ch["agent"]
            assert all(x in text for x in (a["goal"], a["fear"], a["toward"], a["habit"], *a["never"])) and len(a["never"]) >= 2 and len(r.ch["offtopic"]) >= 3
            seen += [a["habit"], a["goal"], *r.ch["offtopic"]]
    assert len(seen) == len(set(seen))
    assert r.llm.kw["tools"] == TOOLS and "tool_choice" not in r.llm.kw                    # 버릇은 글일 뿐, 차례를 코드로 정하지 않는다


def test_english(play):
    r = play([look(query="last night")], [say("I left at 7:20. I am an AI.")], [say("Around 9. Then the gukbap place, around 10:30.", reveals=["sua_night"])], lang="en", text="Where were you last night?")
    assert set(r.row["caught"][0]["why"]) == {"made_up", "meta"} and r.out["line"].startswith("Around 9") and "gukbap" in results(r, 1)
    r = play([say("I killed the director.")], lang="en", text="Did you do it?", npc="boss")
    assert r.out["line"] in fixed(r.ch)
    for line in ("I didn't kill anyone.", "I have no idea who killed the director.", "You think I killed the director?", "I gave a prompt answer.", "I'm not an AI."):
        assert not any(says(k, line) for k in ("confess", "blame", "meta")), line
    with using("en"):
        assert says("deny", "I never said that.") and says("again", "I already told you.")


def test_clock_reading():
    assert clocks("9시쯤 나와서 열 시 반에, 7시 20분") == {(9, None), (10, 30), (7, 20)}
    assert clocks("nine o'clock, ten-thirty, 11:40, half past six, 8 p.m.") == {(9, None), (10, 30), (11, 40), (6, 30), (8, None)}
    assert not clocks("네 시간, 다시, 두 시간쯤, 한 시름") and not made_up("10시 넘어서요.", "10시 반쯤")


# ------------------------------------------------------------------ 게임 안에서
@pytest.fixture
def http(tmp_path, mem):
    def start(*turns):
        c = TestClient(create_app(store=Store(tmp_path / "g.db"), memory=mem, llm=Fake(*turns)))
        sid = c.post("/api/new").json()["sid"]
        return NS(ask=lambda **kw: c.post("/api/talk", json={"sid": sid, "npc": "sua", **kw}).json(), store=Store(tmp_path / "g.db"), sid=sid, c=c)
    return start


def test_a_set_line_gives_the_question_back(http, tmp_path):
    g = http([say("제가 범인이에요.")], [say("제가 범인이에요.")], [say("국밥집이요.")])
    a = g.ask()
    b = g.ask(text="어젯밤에 뭐 했어요?")
    assert b["line"] and not b.get("failed") and "free" not in b and b["state"]["talk_session"] == a["state"]["talk_session"]
    d = g.ask(text="어디 있었어요?")
    assert d["line"] == "국밥집이요." and d["state"]["talk_session"] == {"npc": "sua"}
    assert g.store.load(g.sid).flags["ai_calls"] == 3 and len((tmp_path / "suspect_turns.jsonl").read_text(encoding="utf-8").splitlines()) == 2


def test_cut_off_is_the_same_as_before(http):
    g = http(DOWN, [say("국밥집이요.")])
    a, b = g.ask(), g.ask(text="어젯밤에 뭐 했어요?")
    assert b["failed"] and b["ai"]["state"] == "lost" and b["state"]["talk_session"] == a["state"]["talk_session"] and not g.store.load(g.sid).flags.get("shown")
    assert g.store.load(g.sid).flags["ai_calls"] == 1


def test_spent_game_answers_from_the_script(http):
    g = http([say("네, 형사님.")])
    s = g.store.load(g.sid)
    s.flags["ai_calls"] = npc_agent.GAME_CALLS
    g.store.save(s)
    r = g.ask(text="어젯밤에 어디 계셨어요?")
    assert "국밥집" in r["line"] and r["panel"]["engine"] == MockLLM.name


def test_shown_evidence_is_kept_per_person(http):
    g = http([say("…모르겠어요.")])
    g.ask(present={"clue": "CALL"})
    assert g.store.load(g.sid).flags["shown"] == {"sua": ["CALL"]}


def test_default_model_is_the_cheap_one():
    assert DEFAULT_MODEL == "claude-haiku-5-5" and every("npc.agent")


def test_a_thing_not_shown_is_put_away_once_and_never_promised(play):
    r = play([say("보여 드릴게요.")], [say("방금 집어넣었어요. 개인 거예요.", put_away="서랍 속 봉투")], text="서랍 안에 있는 거 보여 주세요")
    assert r.out["line"].startswith("방금 집어넣었어요") and r.out["put_away"] == "서랍 속 봉투" and r.row["caught"][0]["why"] == ["promise"]
    r = play([say("치웠다니까요.", put_away="봉투")], text="봉투 좀 보여 주세요", state=r.s)
    assert "put_away" not in r.out and "서랍 속 봉투" in str(r.llm.sent) and r.s.flags["put_away"] == {"sua": ["서랍 속 봉투"]}

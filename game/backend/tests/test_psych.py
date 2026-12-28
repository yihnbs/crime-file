import pytest

from app.content import load_content
from app.llm import MockLLM, NpcReply
from app.memory import FakeEmbedder, Memory
from app.npc_agent import NpcAgent
from app.state import new_state


@pytest.fixture(scope="module")
def c():
    return load_content()


@pytest.fixture(scope="module")
def mem(c):
    return Memory(c, FakeEmbedder())


@pytest.fixture
def s(c):
    st = new_state(c)
    st.phase = "day"
    return st


class Fixed:
    """정해 둔 응답 하나를 돌려주고, 받은 프롬프트를 기억한다."""
    name = "test"

    def __init__(self, action="answer", line="네.", emotion="normal", reveals=()):
        self.r = NpcReply(action=action, line=line, emotion=emotion, trust_delta=0, suspicion_delta=0,
                          reveals=list(reveals), thought="t")
        self.prompts = []

    def reply(self, spec):
        self.prompts.append(spec.prompt)
        return self.r


def test_initial_gauges(s):
    assert s.npc["boss"].psych["face"] == 80
    assert s.npc["sunja"].psych["contamination"] == 40
    assert s.npc["sua"].psych == {}


def test_leading_question_contaminates_sunja(c, mem, s):
    agent = NpcAgent(c, mem, Fixed())
    agent.run(s, "sunja", "어젯밤 그 고함, 대표님 목소리였죠?")
    assert s.npc["sunja"].psych["contamination"] == 55
    agent.run(s, "sunja", "어젯밤에 어떤 소리를 들으셨어요?")      # 열린 질문
    assert s.npc["sunja"].psych["contamination"] == 50


def test_contaminated_sunja_gives_false_testimony(c, mem, s):
    s.npc["sunja"].trust = 50
    s.npc["sunja"].psych["contamination"] = 70
    agent = NpcAgent(c, mem, Fixed(reveals=["sunja_heard"]))
    agent.run(s, "sunja", "어젯밤 무슨 소리 들으셨어요?")
    t = next(t for t in s.testimonies if t.id == "sunja_heard")
    assert "대표님 목소리" in t.text                          # 오염된 기억이 증언으로 남는다 (함정)


def test_clean_sunja_gives_true_testimony(c, mem, s):
    s.npc["sunja"].trust = 60
    s.npc["sunja"].psych["contamination"] = 20
    NpcAgent(c, mem, Fixed(reveals=["sunja_heard"])).run(s, "sunja", "무슨 소리 들으셨어요?")
    t = next(t for t in s.testimonies if t.id == "sunja_heard")
    assert "대표님 목소리" not in t.text and t.text == c.fact("sunja", "sunja_heard")["text"]


def test_authority_restricts_sua_when_boss_nearby(c, mem, s):
    s.npc["sua"].contradicted.append("sua_drawer")            # 원래라면 sua_condolence 공개 가능
    llm = Fixed()
    NpcAgent(c, mem, llm).run(s, "sua", "서랍에 뭐 넣으셨어요?")
    assert "sua_condolence" in llm.prompts[-1]
    llm = Fixed()
    out = NpcAgent(c, mem, llm).run(s, "sua", "대표님이랑 이사님 사이 어땠어요?", nearby=["boss"])
    assert "sua_condolence" not in llm.prompts[-1]
    assert "권위에 대한 복종" in llm.prompts[-1]
    assert any(r["k"] == "권위 압박" for r in out["panel"]["mind"])
    assert out["emotion"] == "nervous"


def test_lie_tell_forces_emotion(c, mem, s):
    out = NpcAgent(c, mem, Fixed(action="lie", emotion="angry")).run(s, "boss", "", topic="last_night")
    assert out["emotion"] == "normal"                         # 대표는 거짓말할 때 반드시 여유 있는 얼굴이 된다
    assert "lie_tell" not in c.characters["sua"]["psych"]     # 수아 얼굴에는 표시가 없다


def test_boss_face_breaks_on_contradiction(c, mem, s):
    agent = NpcAgent(c, mem, MockLLM())
    agent.run(s, "boss", "", topic="last_night")
    s.clues.append("P1")
    out = agent.run(s, "boss", "", present={"clue": "P1", "lie_id": "boss_home"})
    assert s.npc["boss"].psych["face"] == 45
    face = next(r for r in out["panel"]["mind"] if r["k"] == "체면")
    assert face["d"] == -35
    out = agent.run(s, "boss", "다시 묻겠습니다.")
    assert out["emotion"] == "sweat"                          # 체면이 무너지면 여유가 사라진다


def test_share_reciprocity(c, mem, s):
    agent = NpcAgent(c, mem, Fixed())
    agent.run(s, "sunja", share={"clue": "CALL"})
    assert s.npc["sunja"].trust == 42
    agent.run(s, "sua", share={"clue": "CALL"})
    assert s.flags["sua_knows_CALL"] is True                  # 수아가 무엇을 아는지 기록만 해 둔다 (나중에 쓴다)
    agent.run(s, "boss", share={"clue": "CALL"})
    assert s.npc["boss"].psych["face"] == 85


def test_long_line_is_cut_to_three_sentences(c, mem, s):
    long = "하나예요. 둘이에요. 셋이에요. 넷이에요."
    out = NpcAgent(c, mem, Fixed(line=long)).run(s, "sunja", "안녕하세요")
    assert out["line"] == "하나예요. 둘이에요. 셋이에요."


def test_interrogation_room_effects(c, mem, s):
    from app import psych
    t0 = s.npc["sua"].trust
    m = psych.appraise(c, s, "sua", "어제 뭐 했어요?", None, None, [], room="interrogation")
    assert s.npc["sua"].trust == t0 + 4 and not m["restrict"]          # 대표 없는 방: 권위 해제
    assert any(r["k"] == "심문실" for r in m["panel"])
    f0 = s.npc["boss"].psych["face"]
    psych.appraise(c, s, "boss", "어제 뭐 했어요?", None, None, [], room="interrogation")
    assert s.npc["boss"].psych["face"] == f0 - 8
    c0 = s.npc["sunja"].psych["contamination"]
    psych.appraise(c, s, "sunja", "대표님 목소리였죠?", None, None, [], room="interrogation")
    assert s.npc["sunja"].psych["contamination"] == c0 + 25           # 유도 질문 15 + 겁먹음 10
